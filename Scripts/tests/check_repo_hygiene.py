"""Repository hygiene gate for Zero-Strafe (Python standard library only).

Usage:
    python Scripts/tests/check_repo_hygiene.py [--repo-root PATH] [--max-file-mb 25]

Scans every Git tracked/staged file plus every untracked non-ignored file
(``git ls-files -z --cached --others --exclude-standard``) and asserts:
  * no .pmx / .vrm / .wav / .mp3 files;
  * no files leaked from the copyright / Git-ignored directories;
  * no single file larger than --max-file-mb (default 25 MB);
  * RawAssets/Environments/Textures_CC0/manifest_attribution.json is
    complete with no errors, every listed file exists locally with matching
    bytes / md5 / sha256 and JPEG/PNG magic, and no local texture file is
    missing from the manifest.

Exit code 0 = pass, 1 = at least one check failed, 2 = usage / Git IO error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
TEXTURE_DIR_REL = Path("RawAssets") / "Environments" / "Textures_CC0"
MANIFEST_NAME = "manifest_attribution.json"
MANIFEST_REL = TEXTURE_DIR_REL / MANIFEST_NAME

FORBIDDEN_EXTENSIONS = (".pmx", ".vrm", ".wav", ".mp3")
FORBIDDEN_DIR_PREFIXES = (
    "rawassets/characters/",
    "rawassets/audio/",
    "rawassets/references/",
    "content/scene_unfinishedbuilding/",
    "content/characters/uefn_mannequin/",
    "content/zerostrafe/gasp/",
    "content/zerostrafe/characters/",
    "content/zerostrafe/audio/",
    "content/zerostrafe/props/",
)
TEXTURE_DIR_PREFIX = "rawassets/environments/textures_cc0/"
ALLOWED_TEXTURE_TOP_FILE = f"{TEXTURE_DIR_PREFIX}{MANIFEST_NAME}"

REQUIRED_MAPS = frozenset({"Diffuse", "nor_gl", "arm"})
JPG_MAGIC = b"\xff\xd8\xff"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


class HygieneError(RuntimeError):
    """Git or filesystem access that prevents the hygiene scan."""


class Report:
    def __init__(self):
        self.passed = 0
        self.failed = 0

    def check(self, ok: bool, label: str, detail: str = "") -> bool:
        suffix = f": {detail}" if detail else ""
        if ok:
            self.passed += 1
            print(f"[ok] {label}{suffix}")
        else:
            self.failed += 1
            print(f"[FAIL] {label}{suffix}")
        return bool(ok)


def _git(repo_root: Path, *args: str) -> bytes:
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_root), *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except OSError as exc:
        raise HygieneError(f"cannot run git: {exc}") from exc
    if proc.returncode != 0:
        message = proc.stderr.decode("utf-8", "replace").strip()
        raise HygieneError(f"git {' '.join(args)} failed ({proc.returncode}): {message}")
    return proc.stdout


def list_candidate_files(repo_root: Path) -> list[str]:
    """Tracked/staged files plus untracked non-ignored files, POSIX paths."""
    raw = _git(repo_root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    return sorted({part.decode("utf-8") for part in raw.split(b"\0") if part})


def _hash_file(path: Path, algorithm: str) -> str:
    digest = hashlib.new(algorithm)
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _check_candidates(files: list[str], repo_root: Path, max_file_mb: float, report: Report) -> None:
    report.check(
        len(files) > 0,
        "Git candidate file list",
        f"{len(files)} tracked/staged or untracked non-ignored files",
    )

    extension_hits = [
        path for path in files
        if Path(path).suffix.lower() in FORBIDDEN_EXTENSIONS
    ]
    report.check(
        not extension_hits,
        f"no forbidden tracked/candidate extensions ({', '.join(FORBIDDEN_EXTENSIONS)})",
        "none" if not extension_hits else ", ".join(extension_hits[:8])
        + (f" (+{len(extension_hits) - 8} more)" if len(extension_hits) > 8 else ""),
    )

    leaked = [
        path for path in files
        if path.replace("\\", "/").lower().startswith(FORBIDDEN_DIR_PREFIXES)
    ]
    report.check(
        not leaked,
        "no copyright / Git-ignored directory leakage",
        "none" if not leaked else ", ".join(leaked[:8])
        + (f" (+{len(leaked) - 8} more)" if len(leaked) > 8 else ""),
    )
    texture_leaks = [
        path for path in files
        if path.replace("\\", "/").lower().startswith(TEXTURE_DIR_PREFIX)
        and path.replace("\\", "/").lower() != ALLOWED_TEXTURE_TOP_FILE
    ]
    report.check(
        not texture_leaks,
        "no Git-isolated texture files tracked (only manifest_attribution.json allowed)",
        "none" if not texture_leaks else ", ".join(texture_leaks[:8])
        + (f" (+{len(texture_leaks) - 8} more)" if len(texture_leaks) > 8 else ""),
    )

    max_bytes = int(max_file_mb * 1024 * 1024)
    large = []
    missing = []
    for relative in files:
        path = repo_root / relative
        if not path.is_file():
            missing.append(relative)
            continue
        size = path.stat().st_size
        if size > max_bytes:
            large.append((relative, size))
    report.check(
        not large,
        f"no single tracked/candidate file > {max_file_mb:g} MB ({max_bytes} bytes)",
        "none" if not large else ", ".join(f"{name} ({size} bytes)" for name, size in large[:8])
        + (f" (+{len(large) - 8} more)" if len(large) > 8 else ""),
    )
    if missing:
        print(f"[info] {len(missing)} tracked entries not present in the working tree were size-skipped")


def _safe_component(value) -> bool:
    return (
        isinstance(value, str)
        and value not in ("", ".", "..")
        and "/" not in value
        and "\\" not in value
    )


def _check_manifest(repo_root: Path, report: Report) -> None:
    manifest_path = repo_root / MANIFEST_REL
    if not manifest_path.is_file():
        report.check(False, "texture manifest exists", str(manifest_path))
        return
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        report.check(False, "texture manifest is valid UTF-8 JSON", str(exc))
        return
    if not isinstance(data, dict):
        report.check(False, "texture manifest is a JSON object")
        return
    report.check(True, "texture manifest is valid UTF-8 JSON", str(MANIFEST_REL))

    complete = data.get("complete") is True and data.get("errors") == []
    report.check(
        complete,
        "texture manifest complete and errors empty",
        f"complete={data.get('complete')!r}, errors={data.get('errors')!r}",
    )

    assets = data.get("assets")
    if not isinstance(assets, list) or not assets:
        report.check(False, "texture manifest has a non-empty assets list")
        return

    structure_errors = []
    listed_paths = set()
    file_entries = []
    seen_assets = set()
    for index, asset in enumerate(assets):
        if not isinstance(asset, dict):
            structure_errors.append(f"assets[{index}] is not an object")
            continue
        asset_id = asset.get("asset_id")
        if not _safe_component(asset_id):
            structure_errors.append(f"assets[{index}].asset_id invalid: {asset_id!r}")
            continue
        if asset_id in seen_assets:
            structure_errors.append(f"duplicate asset_id: {asset_id}")
        seen_assets.add(asset_id)
        license_text = str(asset.get("license", ""))
        if "CC0" not in license_text.upper():
            structure_errors.append(f"{asset_id}: license is not CC0 ({license_text!r})")
        files = asset.get("files")
        if not isinstance(files, list) or not files:
            structure_errors.append(f"{asset_id}: files must be a non-empty list")
            continue
        maps = set()
        for file_index, entry in enumerate(files):
            if not isinstance(entry, dict):
                structure_errors.append(f"{asset_id}: files[{file_index}] is not an object")
                continue
            name = entry.get("file")
            if not _safe_component(name):
                structure_errors.append(f"{asset_id}: files[{file_index}].file invalid: {name!r}")
                continue
            maps.add(entry.get("map"))
            relative = f"{asset_id}/{name}"
            if relative in listed_paths:
                structure_errors.append(f"duplicate listed file: {relative}")
            listed_paths.add(relative)
            file_entries.append((relative, entry))
        if maps != REQUIRED_MAPS:
            structure_errors.append(
                f"{asset_id}: maps {sorted(str(m) for m in maps)} != required {sorted(REQUIRED_MAPS)}"
            )
    report.check(
        not structure_errors,
        f"texture manifest structure and CC0 license ({len(assets)} assets, {len(file_entries)} files)",
        "ok" if not structure_errors else "; ".join(structure_errors[:8]),
    )

    integrity_errors = []
    for relative, entry in file_entries:
        path = repo_root / TEXTURE_DIR_REL / relative
        if not path.is_file():
            integrity_errors.append(f"{relative}: missing")
            continue
        size = path.stat().st_size
        if entry.get("bytes") != size:
            integrity_errors.append(f"{relative}: bytes {size} != manifest {entry.get('bytes')!r}")
        try:
            with path.open("rb") as handle:
                head = handle.read(8)
        except OSError as exc:
            integrity_errors.append(f"{relative}: unreadable ({exc})")
            continue
        if not (head.startswith(JPG_MAGIC) or head.startswith(PNG_MAGIC)):
            integrity_errors.append(f"{relative}: bad JPG/PNG header")
        try:
            md5 = _hash_file(path, "md5")
            sha256 = _hash_file(path, "sha256")
        except OSError as exc:
            integrity_errors.append(f"{relative}: unreadable ({exc})")
            continue
        if str(entry.get("md5", "")).lower() != md5:
            integrity_errors.append(f"{relative}: md5 mismatch")
        if str(entry.get("sha256", "")).lower() != sha256:
            integrity_errors.append(f"{relative}: sha256 mismatch")
    report.check(
        not integrity_errors,
        f"texture manifest files exist with matching bytes/md5/sha256/header ({len(file_entries)} files)",
        "ok" if not integrity_errors else "; ".join(integrity_errors[:8])
        + (f" (+{len(integrity_errors) - 8} more)" if len(integrity_errors) > 8 else ""),
    )

    texture_dir = repo_root / TEXTURE_DIR_REL
    local_paths = set()
    if texture_dir.is_dir():
        for path in texture_dir.rglob("*"):
            if path.is_file():
                local_paths.add(path.relative_to(texture_dir).as_posix())
    allowed_local = listed_paths | {MANIFEST_NAME}
    unlisted = sorted(local_paths - allowed_local)
    report.check(
        not unlisted,
        "no unlisted local files in Textures_CC0",
        "none" if not unlisted else ", ".join(unlisted[:8])
        + (f" (+{len(unlisted) - 8} more)" if len(unlisted) > 8 else ""),
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="check_repo_hygiene.py",
        description="Scan Git tracked/candidate files and verify the CC0 texture manifest.",
    )
    parser.add_argument(
        "--repo-root",
        default=str(REPO_ROOT),
        help="repository root (default: this checkout)",
    )
    parser.add_argument(
        "--max-file-mb",
        type=float,
        default=25.0,
        help="maximum allowed candidate file size in MB (default: 25)",
    )
    args = parser.parse_args()
    if args.max_file_mb <= 0:
        print("[check_repo_hygiene] ERROR: --max-file-mb must be > 0", file=sys.stderr)
        return 2
    repo_root = Path(args.repo_root)
    if not repo_root.is_dir():
        print(f"[check_repo_hygiene] ERROR: repo root not found: {repo_root}", file=sys.stderr)
        return 2
    print(f"[check_repo_hygiene] repo root: {repo_root.resolve()}")

    report = Report()
    try:
        files = list_candidate_files(repo_root)
    except HygieneError as exc:
        print(f"[check_repo_hygiene] ERROR: {exc}", file=sys.stderr)
        return 2
    _check_candidates(files, repo_root, args.max_file_mb, report)
    _check_manifest(repo_root, report)

    status = "PASS" if report.failed == 0 else "FAIL"
    print(f"\nRESULT: {status} ({report.passed} checks passed, {report.failed} failed)")
    return 0 if report.failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
