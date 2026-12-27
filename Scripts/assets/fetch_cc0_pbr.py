"""Fetch CC0 2K PBR texture sets from the public Poly Haven API (stdlib only).

用法：
    python Scripts/assets/fetch_cc0_pbr.py [--output-dir DIR] [--res 2k]
                                           [--retries 3]

说明：
  * 只访问公开 API（https://api.polyhaven.com）与公开 CDN，不需要登录，
    不绕过任何鉴权或验证。
  * urllib.request 默认遵循 HTTPS_PROXY / HTTP_PROXY / https_proxy / http_proxy
    环境变量。
  * 每套贴图下载 Diffuse（BaseColor）、nor_gl（Normal OpenGL）与 arm
    （AO/Roughness/Metallic 打包）三张 JPG。
  * 已存在且与 API md5 一致的文件会跳过（幂等）；校验本地文件头与大小。
  * 生成 manifest_attribution.json，记录资产名、URL、CC0 协议与 SHA-256/md5。
退出码：0 全部成功；1 有下载或校验失败；2 参数错误。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT_DIR = ROOT / "RawAssets" / "Environments" / "Textures_CC0"
API_BASE = "https://api.polyhaven.com"
POLYHAVEN_PAGE = "https://polyhaven.com/a/"
USER_AGENT = "ZeroStrafe-CC0-Fetch/1.0 (personal learning project)"

# ============================================================================
# 【第 1 层】常量与资产定义区：8 套 CC0 贴图与通道映射
# ============================================================================


@dataclass(frozen=True)
class TextureSet:
    asset_id: str
    name: str
    coverage: str
    maps: tuple[tuple[str, str], ...] = (
        ("Diffuse", "jpg"),
        ("nor_gl", "jpg"),
        ("arm", "jpg"),
    )


TEXTURE_SETS = (
    TextureSet(
        "asphalt_03",
        "Asphalt 03",
        "深色城市沥青路面（湿润高光由材质 Roughness/ARM 调节）",
    ),
    TextureSet(
        "blue_metal_plate",
        "Blue Metal Plate",
        "工业深色金属（工业蓝漆钢板，磨损划痕与半光泽）",
    ),
    TextureSet(
        "concrete_panels",
        "Concrete Panels",
        "墙面混凝土面板（沟槽、接缝、污渍与崩边）",
    ),
    TextureSet(
        "red_sand",
        "Red Sand",
        "荒漠沙地（红色压实沙地、足迹与轮胎印）",
    ),
    TextureSet(
        "rock_face",
        "Rock Face",
        "荒漠岩石（Namaqualand 红褐色岩壁、裂隙与风化面）",
    ),
    TextureSet(
        "road_damaged",
        "Road Damaged",
        "破损/风化公路沥青（坑洼、裂缝、起砂与剥落）",
    ),
    TextureSet(
        "dry_ground_01",
        "Dry Ground 01",
        "干裂荒漠地表（板结龟裂土与干沙）",
    ),
    TextureSet(
        "rusty_metal_03",
        "Rusty Metal 03",
        "锈蚀废旧金属板（氧化锈斑、腐蚀与磨损）",
    ),
)

ALLOWED_RESOLUTIONS = ("1k", "2k", "4k", "8k", "16k")
JPG_MAGIC = b"\xff\xd8\xff"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
MIN_FILE_BYTES = 1024


class FetchError(RuntimeError):
    """Download error with URL and reason for reporting."""


# ============================================================================
# 【第 2 层】内部工具区：网络请求、文件校验与清单生成
# ============================================================================


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _md5_file(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _check_magic(path: Path) -> bool:
    if not path.is_file() or path.stat().st_size < MIN_FILE_BYTES:
        return False
    with path.open("rb") as handle:
        head = handle.read(8)
    return head.startswith(JPG_MAGIC) or head.startswith(PNG_MAGIC)


def _local_valid(path: Path, expected_md5: str | None) -> bool:
    if not _check_magic(path):
        return False
    if expected_md5 and _md5_file(path).lower() != expected_md5.lower():
        return False
    return True


def _request(url: str, timeout: float) -> urllib.request.urlopen:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "*/*"},
    )
    return urllib.request.urlopen(request, timeout=timeout)


def _fetch_json(url: str, retries: int, timeout: float = 60.0) -> dict:
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            with _request(url, timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            last_error = exc
            print(f"[retry] {attempt}/{retries} GET {url} failed: {exc}", file=sys.stderr)
            if attempt < retries:
                time.sleep(min(2.0 * attempt, 10.0))
    raise FetchError(f"GET {url} failed after {retries} attempts: {last_error}")


def _download(url: str, dest: Path, retries: int, timeout: float = 120.0) -> None:
    last_error: Exception | None = None
    temp = dest.with_name(dest.name + ".part")
    for attempt in range(1, retries + 1):
        try:
            if temp.exists():
                temp.unlink()
            with _request(url, timeout) as response, temp.open("wb") as handle:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    handle.write(chunk)
            if not _check_magic(temp):
                raise FetchError(f"downloaded file failed magic/size check: {url}")
            os.replace(temp, dest)
            return
        except (urllib.error.URLError, TimeoutError, OSError, FetchError) as exc:
            last_error = exc
            if temp.exists():
                temp.unlink()
            print(f"[retry] {attempt}/{retries} GET {url} failed: {exc}", file=sys.stderr)
            if attempt < retries:
                time.sleep(min(2.0 * attempt, 10.0))
    raise FetchError(f"download {url} failed after {retries} attempts: {last_error}")


def _entry_for(files: dict, map_name: str, resolution: str, fmt: str) -> dict:
    try:
        entry = files[map_name][resolution][fmt]
    except KeyError as exc:
        raise FetchError(
            f"map '{map_name}' / res '{resolution}' / format '{fmt}' missing from API response"
        ) from exc
    if not entry.get("url"):
        raise FetchError(f"map '{map_name}' has no url in API response")
    return entry


# ============================================================================
# 【第 3 层】对外入口区：拉取、幂等跳过、manifest 与退出码
# ============================================================================


def fetch_all(output_dir: Path, resolution: str, retries: int) -> tuple[dict, list[str]]:
    output_dir.mkdir(parents=True, exist_ok=True)
    assets_manifest = []
    errors: list[str] = []
    downloaded = 0
    skipped = 0

    for texture in TEXTURE_SETS:
        print(f"\n=== {texture.asset_id} ({texture.name}) ===")
        files_url = f"{API_BASE}/files/{texture.asset_id}"
        try:
            files = _fetch_json(files_url, retries)
        except FetchError as exc:
            message = f"{texture.asset_id}: {exc}"
            print(f"[FAIL] {message}", file=sys.stderr)
            errors.append(message)
            continue

        asset_dir = output_dir / texture.asset_id
        asset_dir.mkdir(parents=True, exist_ok=True)
        file_entries = []
        for map_name, fmt in texture.maps:
            try:
                entry = _entry_for(files, map_name, resolution, fmt)
            except FetchError as exc:
                message = f"{texture.asset_id}/{map_name}: {exc}"
                print(f"[FAIL] {message}", file=sys.stderr)
                errors.append(message)
                continue

            url = entry["url"]
            expected_md5 = entry.get("md5")
            filename = url.rsplit("/", 1)[-1]
            dest = asset_dir / filename
            try:
                if dest.is_file() and _local_valid(dest, expected_md5):
                    skipped += 1
                    print(f"[skip] {dest.name} (already valid, md5 matches API)")
                else:
                    _download(url, dest, retries)
                    if expected_md5 and _md5_file(dest).lower() != expected_md5.lower():
                        raise FetchError(f"md5 mismatch after download: {url}")
                    downloaded += 1
                    print(f"[ok]   {dest.name} ({dest.stat().st_size} bytes)")
            except (FetchError, OSError) as exc:
                message = f"{texture.asset_id}/{map_name}: {url} -> {exc}"
                print(f"[FAIL] {message}", file=sys.stderr)
                errors.append(message)
                continue

            file_entries.append(
                {
                    "map": map_name,
                    "file": dest.name,
                    "url": url,
                    "bytes": dest.stat().st_size,
                    "api_md5": expected_md5,
                    "md5": _md5_file(dest),
                    "sha256": _sha256_file(dest),
                }
            )

        assets_manifest.append(
            {
                "asset_id": texture.asset_id,
                "name": texture.name,
                "coverage": texture.coverage,
                "url": POLYHAVEN_PAGE + texture.asset_id,
                "api_url": files_url,
                "license": "CC0 1.0 Universal (Public Domain Dedication)",
                "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
                "resolution": resolution,
                "format": "jpg",
                "map_channels": {
                    "Diffuse": "BaseColor (sRGB)",
                    "nor_gl": "Normal, OpenGL (+Y)",
                    "arm": "AO (R) / Roughness (G) / Metallic (B), linear",
                },
                "files": file_entries,
            }
        )

    manifest = {
        "complete": not errors,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "generated_by": "Scripts/assets/fetch_cc0_pbr.py",
        "source": "Poly Haven public API (https://api.polyhaven.com)",
        "license": "CC0 1.0 Universal (Public Domain Dedication)",
        "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
        "resolution": resolution,
        "format": "jpg",
        "assets": assets_manifest,
        "errors": errors,
    }
    manifest_path = output_dir / "manifest_attribution.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"\n[summary] downloaded={downloaded} skipped={skipped} errors={len(errors)}")
    print(f"[manifest] {manifest_path}")
    return manifest, errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="fetch_cc0_pbr.py",
        description=(
            f"Fetch {len(TEXTURE_SETS)} Poly Haven CC0 2K PBR texture sets "
            "and write manifest_attribution.json."
        ),
    )
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="root output folder (default: RawAssets/Environments/Textures_CC0)",
    )
    parser.add_argument(
        "--res",
        default="2k",
        choices=ALLOWED_RESOLUTIONS,
        help="texture resolution (default: 2k)",
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=3,
        help="attempts per HTTP request (default: 3)",
    )
    args = parser.parse_args(argv)
    if args.retries < 1:
        print("ERROR: --retries must be >= 1", file=sys.stderr)
        return 2

    proxies = urllib.request.getproxies()
    print(
        "[env] proxy keys: "
        + (", ".join(sorted(proxies.keys())) if proxies else "none")
        + f" | HTTPS_PROXY={'set' if proxies.get('https') else 'unset'}"
        + f" | HTTP_PROXY={'set' if proxies.get('http') else 'unset'}"
    )
    output_dir = Path(args.output_dir)
    manifest, errors = fetch_all(output_dir, args.res, args.retries)
    verified_files = sum(len(asset["files"]) for asset in manifest["assets"])
    if errors:
        print(f"\nRESULT: FAIL ({verified_files} files verified, {len(errors)} errors)")
        return 1
    print(
        f"\nRESULT: PASS ({verified_files} files verified, 0 errors, "
        f"{len(TEXTURE_SETS)} texture sets)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
