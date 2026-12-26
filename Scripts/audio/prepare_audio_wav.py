"""Convert the four Zero-Strafe sound effects to 48 kHz / 16-bit PCM WAV.

Usage:
    python Scripts/audio/prepare_audio_wav.py [--ffmpeg PATH] [--source-dir PATH] [--output-dir PATH]

Reads the original Pixabay MP3 files under RawAssets/Audio/ (never modifies
them) and writes the named WAV files to RawAssets/Audio/Export/.
Decoder detection order: --ffmpeg, FFMPEG_PATH, ffmpeg on PATH, then the
imageio-ffmpeg Python package. Without a usable decoder the script exits 2
and prints installation hints.

Exit codes: 0 = all four WAV files converted and verified,
            1 = conversion or verification failed,
            2 = no decoder / missing source directory / invalid arguments.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import wave
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE_DIR = REPO_ROOT / "RawAssets" / "Audio"
DEFAULT_OUTPUT_DIR = DEFAULT_SOURCE_DIR / "Export"

TARGET_RATE = 48000
TARGET_SAMPLE_WIDTH = 2  # bytes per sample: 16-bit PCM
FFMPEG_TIMEOUT_SEC = 120

# (source MP3 under RawAssets/Audio, target WAV under Export, role)
TRACKS = (
    ("dragon-studio-gunshot-372470.mp3", "sfx_wpn_dania_fire_01.wav", "player rifle fire"),
    ("freesound_community-086230_headshotwav-40654.mp3", "sfx_hit_headshot_ding.wav", "headshot ding"),
    ("freesound_community-sniper-rifle-5989.mp3", "sfx_enemy_awp_fire.wav", "enemy AWP fire"),
    ("soundreality-explosion-fx-343683.mp3", "sfx_env_barrel_explode.wav", "barrel explosion"),
)

INSTALL_HINT = (
    "Install an ffmpeg build and reopen the terminal, for example:\n"
    "  winget install --id Gyan.FFmpeg -e --source winget\n"
    "  choco install ffmpeg\n"
    "Or download it from https://ffmpeg.org/download.html and pass --ffmpeg <path>."
)


def ffmpeg_works(candidate: str) -> bool:
    """Return True when the candidate runs and reports an ffmpeg version."""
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


def resolve_ffmpeg(explicit: str | None) -> tuple[str | None, list[str]]:
    """Find a usable ffmpeg executable; return (path or None, attempt notes)."""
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


def convert_track(ffmpeg: str, source: Path, target: Path) -> dict:
    """Decode one MP3 to a temp WAV with ffmpeg, verify it, then publish it."""
    temp = target.with_name(target.stem + ".tmp" + target.suffix)
    try:
        temp.unlink(missing_ok=True)
    except OSError:
        pass

    command = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-nostdin",
        "-i", str(source),
        "-map", "0:a:0", "-vn", "-sn", "-dn", "-map_metadata", "-1",
        "-ar", str(TARGET_RATE), "-c:a", "pcm_s16le", "-f", "wav",
        str(temp),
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
    except subprocess.TimeoutExpired:
        temp.unlink(missing_ok=True)
        raise RuntimeError(f"ffmpeg timed out after {FFMPEG_TIMEOUT_SEC}s")
    except OSError as exc:
        temp.unlink(missing_ok=True)
        raise RuntimeError(f"cannot run ffmpeg: {exc}") from exc

    if result.returncode != 0 or not temp.is_file():
        temp.unlink(missing_ok=True)
        detail = (result.stderr or result.stdout or "").strip()
        raise RuntimeError(f"ffmpeg exit {result.returncode}: {detail[-500:]}")

    try:
        info = inspect_wav(temp)
        os.replace(temp, target)
    except Exception:
        temp.unlink(missing_ok=True)
        raise
    info["size_bytes"] = target.stat().st_size
    return info


def parse_args(argv: list[str] | None = None):
    parser = argparse.ArgumentParser(
        description="Convert the 4 Zero-Strafe MP3 sound effects to 48 kHz / 16-bit PCM WAV."
    )
    parser.add_argument(
        "--ffmpeg",
        default=None,
        help="path to ffmpeg executable (default: FFMPEG_PATH, PATH, or imageio_ffmpeg)",
    )
    parser.add_argument(
        "--source-dir",
        default=str(DEFAULT_SOURCE_DIR),
        help="directory holding the original MP3 files (default: RawAssets/Audio)",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="directory for the WAV files (default: <source-dir>/Export)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    source_dir = Path(args.source_dir)
    output_dir = Path(args.output_dir) if args.output_dir else source_dir / "Export"

    if not source_dir.is_dir():
        print(f"[prepare_audio_wav] ERROR: source directory not found: {source_dir}", file=sys.stderr)
        return 2

    missing_sources = [src for src, _, _ in TRACKS if not (source_dir / src).is_file()]
    if missing_sources:
        print(
            "[prepare_audio_wav] ERROR: missing source MP3 file(s): " + ", ".join(missing_sources),
            file=sys.stderr,
        )
        return 2

    ffmpeg, attempts = resolve_ffmpeg(args.ffmpeg)
    if ffmpeg is None:
        print("[prepare_audio_wav] ERROR: no usable ffmpeg decoder found.", file=sys.stderr)
        if attempts:
            print("Tried: " + "; ".join(attempts), file=sys.stderr)
        print(INSTALL_HINT, file=sys.stderr)
        return 2

    try:
        output_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        print(f"[prepare_audio_wav] ERROR: cannot create output directory {output_dir}: {exc}", file=sys.stderr)
        return 2

    print(f"[prepare_audio_wav] decoder: {ffmpeg}")
    print(f"[prepare_audio_wav] output: {output_dir}")
    failures = 0
    for src_name, dst_name, role in TRACKS:
        source = source_dir / src_name
        target = output_dir / dst_name
        try:
            info = convert_track(ffmpeg, source, target)
        except Exception as exc:
            failures += 1
            print(f"[FAIL] {src_name} -> {dst_name}: {exc}")
            continue
        print(
            f"[ok] {src_name} -> {dst_name} "
            f"({role}; {info['framerate']} Hz, {info['bits']}-bit PCM, "
            f"{info['channels']} ch, {info['duration']:.3f}s, {info['size_bytes'] / 1024:.1f} KiB)"
        )

    converted = len(TRACKS) - failures
    if failures:
        print(f"RESULT: FAIL ({converted}/{len(TRACKS)} converted, {failures} failed)")
        return 1
    print(f"RESULT: PASS ({converted}/{len(TRACKS)} WAV files at 48000 Hz, 16-bit PCM in {output_dir})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
