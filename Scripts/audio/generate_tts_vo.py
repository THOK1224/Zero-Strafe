"""Batch-generate the Zero-Strafe V0.2 voice-over lines with edge-tts + ffmpeg.

Usage:
    python Scripts/audio/generate_tts_vo.py [--manifest PATH] [--output-dir PATH]
        [--edge-tts PATH] [--ffmpeg PATH] [--retries N]

Reads RawAssets/Data/v02_tts_manifest.json (read-only). For every voice entry,
edge-tts synthesizes MP3 into a temporary directory, ffmpeg converts it to
48 kHz / 16-bit PCM WAV, and Python's wave module verifies the result before
it is atomically published under RawAssets/Audio/VO/.

Tool detection:
  * edge-tts: --edge-tts -> edge-tts on PATH -> python -m edge_tts (module).
  * ffmpeg:   --ffmpeg -> FFMPEG_PATH -> ffmpeg on PATH -> optional imageio_ffmpeg.
Missing tools exit 2 with installation commands. edge-tts needs network access
to Microsoft's online TTS service.

Exit codes: 0 = every entry was synthesized and verified,
            1 = at least one entry failed (others continue),
            2 = missing tool / missing or invalid manifest / bad arguments.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MANIFEST = REPO_ROOT / "RawAssets" / "Data" / "v02_tts_manifest.json"
DEFAULT_OUTPUT_REL = Path("RawAssets") / "Audio" / "VO"

TARGET_RATE = 48000
TARGET_SAMPLE_WIDTH = 2  # bytes per sample: 16-bit PCM
EDGE_TIMEOUT_SEC = 90
FFMPEG_TIMEOUT_SEC = 120
RETRY_DELAY_SEC = 1.5
REQUIRED_FIELDS = ("id", "file_name", "speaker", "trigger", "edge_tts_voice", "rate", "pitch", "text")
RATE_PATTERN = re.compile(r"^[+-]\d+%$")
PITCH_PATTERN = re.compile(r"^[+-]\d+Hz$")

EDGE_INSTALL_HINT = (
    "  edge-tts: python -m pip install --user --upgrade edge-tts\n"
    "            (or install it for this interpreter: python -m pip install edge-tts)"
)
FFMPEG_INSTALL_HINT = (
    "  ffmpeg:  winget install --id Gyan.FFmpeg -e --source winget\n"
    "           or: choco install ffmpeg (or pass --ffmpeg <path>)"
)


def one_line(text: str, limit: int = 400) -> str:
    collapsed = " | ".join(part.strip() for part in text.strip().splitlines() if part.strip())
    return collapsed[-limit:]


# ---------------------------------------------------------------------------
# Tool detection
# ---------------------------------------------------------------------------
def ffmpeg_works(candidate: str) -> bool:
    try:
        result = subprocess.run(
            [candidate, "-version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0 and "ffmpeg version" in (result.stdout + result.stderr).lower()


def resolve_ffmpeg(explicit: str | None):
    """Return (executable path or None, attempt notes)."""
    candidates: list[tuple[str, str]] = []
    if explicit:
        candidates.append(("--ffmpeg", explicit))
    env_value = os.environ.get("FFMPEG_PATH", "").strip('"')
    if env_value:
        candidates.append(("FFMPEG_PATH", env_value))
    on_path = shutil.which("ffmpeg")
    if on_path:
        candidates.append(("PATH", on_path))
    try:
        import imageio_ffmpeg  # optional Python fallback

        candidates.append(("imageio_ffmpeg", imageio_ffmpeg.get_ffmpeg_exe()))
    except Exception:
        pass

    attempts: list[str] = []
    seen: set[str] = set()
    for origin, candidate in candidates:
        key = os.path.normcase(os.path.abspath(candidate))
        if key in seen:
            continue
        seen.add(key)
        attempts.append(f"{origin}: {candidate}")
        if ffmpeg_works(candidate):
            return candidate, attempts
    return None, attempts


def edge_tts_works(command: list[str]) -> bool:
    try:
        result = subprocess.run(
            [*command, "--version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0 and "edge-tts" in (result.stdout + result.stderr).lower()


def resolve_edge_tts(explicit: str | None):
    """Return (base command list or None, attempt notes)."""
    candidates: list[tuple[str, list[str]]] = []
    if explicit:
        resolved = shutil.which(explicit) or explicit
        candidates.append(("--edge-tts", [resolved]))
    on_path = shutil.which("edge-tts")
    if on_path:
        candidates.append(("PATH", [on_path]))
    try:
        if importlib.util.find_spec("edge_tts") is not None:
            candidates.append(("python module", [sys.executable, "-m", "edge_tts"]))
    except (ImportError, ValueError):
        pass

    attempts: list[str] = []
    seen: set[tuple[str, ...]] = set()
    for origin, command in candidates:
        key = tuple(os.path.normcase(part) for part in command)
        if key in seen:
            continue
        seen.add(key)
        attempts.append(f"{origin}: {' '.join(command)}")
        if edge_tts_works(command):
            return command, attempts
    return None, attempts


# ---------------------------------------------------------------------------
# Manifest
# ---------------------------------------------------------------------------
def load_manifest(path: Path):
    """Parse and validate the TTS manifest; raise ValueError when invalid."""
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ValueError(f"cannot read manifest: {exc}") from exc
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"manifest is not UTF-8: {exc}") from exc
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"manifest is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("manifest top-level value must be an object")
    voices = data.get("voices")
    if not isinstance(voices, list) or not voices:
        raise ValueError("manifest 'voices' must be a non-empty list")
    total_count = data.get("total_count")
    if not isinstance(total_count, int) or isinstance(total_count, bool) or total_count != len(voices):
        raise ValueError(f"manifest total_count={total_count!r} does not match voices length {len(voices)}")
    if data.get("sample_rate_hz") != TARGET_RATE:
        raise ValueError(f"manifest sample_rate_hz={data.get('sample_rate_hz')!r}, expected {TARGET_RATE}")

    seen_ids: set[str] = set()
    seen_files: set[str] = set()
    entries = []
    for index, item in enumerate(voices):
        where = f"voices[{index}]"
        if not isinstance(item, dict):
            raise ValueError(f"{where} must be an object")
        for field in REQUIRED_FIELDS:
            value = item.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{where}.{field} must be a non-empty string")
        entry = {field: item[field].strip() for field in REQUIRED_FIELDS}
        if entry["id"] in seen_ids:
            raise ValueError(f"{where}: duplicate id '{entry['id']}'")
        file_key = entry["file_name"].lower()
        if entry["file_name"] != os.path.basename(entry["file_name"]) or not file_key.endswith(".wav"):
            raise ValueError(f"{where}.file_name must be a plain .wav file name: {entry['file_name']!r}")
        if file_key in seen_files:
            raise ValueError(f"{where}: duplicate file_name '{entry['file_name']}'")
        if not RATE_PATTERN.fullmatch(entry["rate"]):
            raise ValueError(f"{where}.rate is not like +10% / -4%: {entry['rate']!r}")
        if not PITCH_PATTERN.fullmatch(entry["pitch"]):
            raise ValueError(f"{where}.pitch is not like +6Hz / -3Hz: {entry['pitch']!r}")
        seen_ids.add(entry["id"])
        seen_files.add(file_key)
        entries.append(entry)
    return data, entries


# ---------------------------------------------------------------------------
# Synthesis and verification
# ---------------------------------------------------------------------------
def inspect_wav(path: Path) -> dict:
    """Read and validate a PCM WAV header, then drain its frames."""
    with wave.open(str(path), "rb") as wav:
        params = wav.getparams()
        frames = wav.readframes(params.nframes)
    if params.comptype != "NONE":
        raise ValueError(f"compression type is {params.comptype!r}, expected 'NONE'")
    if params.framerate != TARGET_RATE:
        raise ValueError(f"sample rate is {params.framerate} Hz, expected {TARGET_RATE}")
    if params.sampwidth != TARGET_SAMPLE_WIDTH:
        raise ValueError(f"sample width is {params.sampwidth * 8}-bit, expected 16-bit")
    if params.nchannels < 1:
        raise ValueError("WAV has no audio channels")
    if params.nframes <= 0:
        raise ValueError("WAV contains no audio frames")
    expected_bytes = params.nframes * params.nchannels * params.sampwidth
    if len(frames) != expected_bytes:
        raise ValueError(f"decoded {len(frames)} bytes, expected {expected_bytes}")
    return {
        "channels": params.nchannels,
        "framerate": params.framerate,
        "bits": params.sampwidth * 8,
        "frames": params.nframes,
        "duration": params.nframes / params.framerate,
    }


def run_edge_tts(edge_command: list[str], entry: dict, raw_path: Path):
    # Use --option=value so values starting with "-" (for example -4% / -3Hz)
    # are not mistaken for separate argparse options by edge-tts.
    command = [
        *edge_command,
        f"--voice={entry['edge_tts_voice']}",
        f"--rate={entry['rate']}",
        f"--pitch={entry['pitch']}",
        f"--text={entry['text']}",
        f"--write-media={raw_path}",
        "--no-progress",
    ]
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=EDGE_TIMEOUT_SEC,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"edge-tts timed out after {EDGE_TIMEOUT_SEC}s") from exc
    except OSError as exc:
        raise RuntimeError(f"cannot run edge-tts: {exc}") from exc
    if result.returncode != 0 or not raw_path.is_file() or raw_path.stat().st_size == 0:
        detail = one_line((result.stderr or "") + " " + (result.stdout or ""))
        raise RuntimeError(f"edge-tts exit {result.returncode}: {detail or 'no media produced'}")


def run_ffmpeg(ffmpeg: str, raw_path: Path, wav_path: Path):
    command = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-nostdin",
        "-i", str(raw_path),
        "-map", "0:a:0", "-vn", "-sn", "-dn", "-map_metadata", "-1",
        "-ar", str(TARGET_RATE), "-c:a", "pcm_s16le", "-f", "wav",
        str(wav_path),
    ]
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=FFMPEG_TIMEOUT_SEC,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"ffmpeg timed out after {FFMPEG_TIMEOUT_SEC}s") from exc
    except OSError as exc:
        raise RuntimeError(f"cannot run ffmpeg: {exc}") from exc
    if result.returncode != 0 or not wav_path.is_file():
        detail = one_line((result.stderr or "") + " " + (result.stdout or ""))
        raise RuntimeError(f"ffmpeg exit {result.returncode}: {detail or 'no WAV produced'}")


def synthesize_entry(edge_command, ffmpeg, entry, temp_root: Path, output_dir: Path, retries: int) -> dict:
    """Synthesize one manifest entry, validate the WAV, then publish it."""
    target = output_dir / entry["file_name"]
    temp_wav = target.with_name(target.stem + ".tmp" + target.suffix)
    raw_path = temp_root / (entry["id"] + ".mp3")
    last_error = ""
    for attempt in range(1, retries + 2):
        try:
            raw_path.unlink(missing_ok=True)
            temp_wav.unlink(missing_ok=True)
            run_edge_tts(edge_command, entry, raw_path)
            run_ffmpeg(ffmpeg, raw_path, temp_wav)
            info = inspect_wav(temp_wav)
            os.replace(temp_wav, target)
            info["size_bytes"] = target.stat().st_size
            return info
        except Exception as exc:
            last_error = str(exc)
            if attempt <= retries:
                print(f"[retry] {entry['id']} attempt {attempt} failed: {one_line(last_error, 200)}", flush=True)
                time.sleep(RETRY_DELAY_SEC)
        finally:
            raw_path.unlink(missing_ok=True)
            temp_wav.unlink(missing_ok=True)
    raise RuntimeError(last_error or "unknown synthesis failure")


def parse_args(argv: list[str] | None = None):
    parser = argparse.ArgumentParser(
        description="Batch-generate the Zero-Strafe V0.2 voice-over WAV files with edge-tts + ffmpeg."
    )
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST), help="TTS manifest JSON (read-only)")
    parser.add_argument("--output-dir", default=None, help="WAV output directory (default: manifest output_dir under the repo)")
    parser.add_argument("--edge-tts", default=None, help="edge-tts executable (default: PATH or python -m edge_tts)")
    parser.add_argument("--ffmpeg", default=None, help="ffmpeg executable (default: FFMPEG_PATH, PATH, or imageio_ffmpeg)")
    parser.add_argument("--retries", type=int, default=2, help="retry count per entry after the first attempt (default: 2)")
    args = parser.parse_args(argv)
    if args.retries < 0:
        parser.error("--retries must be >= 0")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    manifest_path = Path(args.manifest)

    try:
        meta, entries = load_manifest(manifest_path)
    except ValueError as exc:
        print(f"[generate_tts_vo] ERROR: invalid manifest: {exc}", file=sys.stderr)
        return 2

    if args.output_dir:
        output_dir = Path(args.output_dir)
    else:
        output_dir = REPO_ROOT / meta.get("output_dir", str(DEFAULT_OUTPUT_REL))

    edge_command, edge_attempts = resolve_edge_tts(args.edge_tts)
    ffmpeg, _ = resolve_ffmpeg(args.ffmpeg)
    missing = []
    if edge_command is None:
        missing.append(("edge-tts", edge_attempts))
    if ffmpeg is None:
        missing.append(("ffmpeg", []))
    if missing:
        for name, attempts in missing:
            print(f"[generate_tts_vo] ERROR: {name} is not available.", file=sys.stderr)
            if attempts:
                print("  tried: " + "; ".join(attempts), file=sys.stderr)
        print("Install the missing tools and reopen the terminal:", file=sys.stderr)
        if edge_command is None:
            print(EDGE_INSTALL_HINT, file=sys.stderr)
        if ffmpeg is None:
            print(FFMPEG_INSTALL_HINT, file=sys.stderr)
        return 2

    try:
        output_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        print(f"[generate_tts_vo] ERROR: cannot create output directory {output_dir}: {exc}", file=sys.stderr)
        return 2

    print(f"[generate_tts_vo] manifest: {manifest_path} ({len(entries)} entries)")
    print(f"[generate_tts_vo] edge-tts: {' '.join(edge_command)}")
    print(f"[generate_tts_vo] ffmpeg: {ffmpeg}")
    print(f"[generate_tts_vo] output: {output_dir}")

    succeeded = 0
    failed = 0
    with tempfile.TemporaryDirectory(prefix="zero_strafe_tts_") as temp_dir:
        temp_root = Path(temp_dir)
        for index, entry in enumerate(entries, start=1):
            try:
                info = synthesize_entry(edge_command, ffmpeg, entry, temp_root, output_dir, args.retries)
            except Exception as exc:
                failed += 1
                print(f"[{index}/{len(entries)}] [FAIL] {entry['id']} {entry['speaker']}/{entry['trigger']} -> {entry['file_name']}: {one_line(str(exc))}", flush=True)
                continue
            succeeded += 1
            print(
                f"[{index}/{len(entries)}] [ok] {entry['id']} {entry['speaker']}/{entry['trigger']} -> {entry['file_name']} "
                f"({info['framerate']} Hz, {info['bits']}-bit PCM, {info['channels']} ch, "
                f"{info['duration']:.3f}s, {info['size_bytes'] / 1024:.1f} KiB)",
                flush=True,
            )

    if failed:
        print(f"RESULT: FAIL ({succeeded}/{len(entries)} WAV files verified, {failed} failed)")
        return 1
    print(f"RESULT: PASS ({succeeded}/{len(entries)} WAV files at 48000 Hz, 16-bit PCM in {output_dir})")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n[generate_tts_vo] interrupted", file=sys.stderr)
        sys.exit(130)
