"""Validate the Zero-Strafe source data tables under RawAssets/Data.

Usage:
    python Scripts/tests/validate_data_tables.py [--data-dir PATH]

Checks the three CSV files for UTF-8 without BOM, documented headers and
column counts, valid enum values, numeric fields, foreign keys and wave
health totals. Also checks that dialogues_and_hud.json has every required
enemy dialogue and HUD key.
Exit code 0 = pass, 1 = validation failure, 2 = usage/IO error.
"""
from __future__ import annotations

import argparse
import codecs
import csv
import io
import json
import math
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_DIR = REPO_ROOT / "RawAssets" / "Data"

ENEMY_FILE = "DT_EnemyStats.csv"
WEAPON_FILE = "DT_WeaponStats.csv"
WAVE_FILE = "DT_WaveConfig.csv"
DIALOGUE_FILE = "dialogues_and_hud.json"

ENEMY_COLUMNS = [
    "Name", "DisplayName", "RoleType", "MaxHealth", "MoveSpeed", "PreferredRange",
    "BurstCount", "ScoreValue", "JerseyPreset", "WeaponRowName",
    "SpecialMechanicParam1", "SpecialMechanicParam2", "SpecialMechanicParam3", "Notes",
]
WEAPON_COLUMNS = [
    "Name", "DisplayName", "WeaponOwnerType", "MagazineSize", "MaxReserveAmmo",
    "FireRateRPM", "ReloadDurationSec", "DefaultFOV", "AimFOV",
    "SpringArmLengthDefault", "SpringArmLengthAim", "BaseSpreadAngle", "AimSpreadAngle",
    "DamagePerShot", "HeadshotMultiplier", "RecoilPitchPerShot", "RecoilYawRange",
    "RecoilRecoveryRate", "MaxRangeCm", "MuzzleVFXTag",
]
WAVE_COLUMNS = [
    "Name", "WaveIndex", "SpawnGroup", "EnemyRowName", "Count",
    "SpawnIntervalSec", "DelayAfterWaveSec", "BossFlag", "Notes",
]

SPAWN_GROUPS = {
    "SG_NorthGate",
    "SG_EastGasStation",
    "SG_WestOverpass",
    "SG_HighBridge",
    "SG_BossPlaza",
}

TABLE_SPECS = {
    ENEMY_FILE: {
        "columns": ENEMY_COLUMNS,
        "enums": {"RoleType": {"Grunt", "Elite", "Boss"}},
        "ints": ["MaxHealth", "BurstCount", "ScoreValue"],
        "floats": [
            "MoveSpeed", "PreferredRange",
            "SpecialMechanicParam1", "SpecialMechanicParam2", "SpecialMechanicParam3",
        ],
    },
    WEAPON_FILE: {
        "columns": WEAPON_COLUMNS,
        "enums": {"WeaponOwnerType": {"Player", "Enemy"}},
        "ints": ["MagazineSize", "MaxReserveAmmo"],
        "floats": [
            "FireRateRPM", "ReloadDurationSec", "DefaultFOV", "AimFOV",
            "SpringArmLengthDefault", "SpringArmLengthAim", "BaseSpreadAngle",
            "AimSpreadAngle", "DamagePerShot", "HeadshotMultiplier", "RecoilPitchPerShot",
            "RecoilYawRange", "RecoilRecoveryRate", "MaxRangeCm",
        ],
    },
    WAVE_FILE: {
        "columns": WAVE_COLUMNS,
        "enums": {
            "WaveIndex": {"1", "2", "3"},
            "SpawnGroup": SPAWN_GROUPS,
            "BossFlag": {"true", "false"},
        },
        "ints": ["Count"],
        "floats": ["SpawnIntervalSec", "DelayAfterWaveSec"],
    },
}

# Reference values documented in RawAssets/Data/README.md ("波次总血量参考").
EXPECTED_WAVES = {
    1: {"enemies": 8, "hp": 960},
    2: {"enemies": 8, "hp": 1640},
    3: {"enemies": 8, "hp": 5360},
}
EXPECTED_TOTAL_ENEMIES = 24
EXPECTED_TOTAL_HP = 7960
EXPECTED_TOTAL_GROUPS = 10

REQUIRED_ENEMY_KEYS = ("display_name", "meme_title", "lines")
REQUIRED_LINE_KEYS = ("spawn", "hit", "easter_egg", "kill_player", "death")
REQUIRED_HUD_KEYS = (
    "wave_start", "wave_clear", "reloading", "ammo_empty", "ammo_no_reserve",
    "dodge_invulnerable", "dodge_cooldown", "weapon_inspect", "boss_intro",
    "clutch_alert", "easter_egg_banner", "victory", "defeat",
)
REQUIRED_WAVE_START_KEYS = ("wave_1", "wave_2", "wave_3")


class Report:
    """Collect pass/fail/warn results and print one line for each."""

    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.warnings = 0

    def ok(self, message):
        self.passed += 1
        print(f"[ok] {message}")

    def fail(self, message):
        self.failed += 1
        print(f"[FAIL] {message}")

    def warn(self, message):
        self.warnings += 1
        print(f"[warn] {message}")


def load_csv(path: Path, columns, report: Report):
    """Decode and structurally check one CSV, returning [(line_no, row_dict)]."""
    name = path.name
    try:
        raw = path.read_bytes()
    except OSError as exc:
        report.fail(f"{name}: cannot read: {exc}")
        return None

    encoding_errors = []
    if raw.startswith(codecs.BOM_UTF8):
        encoding_errors.append("UTF-8 BOM present")
        raw = raw[len(codecs.BOM_UTF8):]
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        report.fail(f"{name}: not valid UTF-8: {exc}")
        return None
    if "\x00" in text:
        encoding_errors.append("NUL bytes present")
    if encoding_errors:
        report.fail(f"{name}: encoding: {', '.join(encoding_errors)}")
    else:
        report.ok(f"{name}: UTF-8 without BOM")

    parsed = list(csv.reader(io.StringIO(text, newline="")))
    while parsed and all(cell.strip() == "" for cell in parsed[-1]):
        parsed.pop()
    if not parsed:
        report.fail(f"{name}: file is empty")
        return None

    header = parsed[0]
    if header == columns:
        report.ok(f"{name}: header matches the documented {len(columns)} columns")
    else:
        missing = [col for col in columns if col not in header]
        unexpected = [col for col in header if col not in columns]
        renamed = not missing and not unexpected
        report.fail(
            f"{name}: header differs from the documented columns "
            f"(missing={missing}, unexpected={unexpected}, "
            f"{'order differs' if renamed else 'names differ'})"
        )
        return None

    data_rows = parsed[1:]
    bad_rows = []
    rows = []
    for offset, cells in enumerate(data_rows):
        line_no = offset + 2
        if len(cells) != len(header):
            bad_rows.append(f"line {line_no}: {len(cells)} fields (expected {len(header)})")
            continue
        rows.append((line_no, dict(zip(header, cells))))
    if bad_rows:
        report.fail(f"{name}: column count mismatch: {'; '.join(bad_rows)}")
    else:
        report.ok(f"{name}: all {len(data_rows)} data rows have {len(header)} fields")
    if not data_rows:
        report.fail(f"{name}: no data rows")
    return rows


def validate_rows(filename: str, spec: dict, rows, report: Report):
    """Check row names, enums and numeric fields of one loaded table."""
    seen = {}
    name_errors = []
    for line_no, row in rows:
        name = row.get("Name", "")
        if not name.strip():
            name_errors.append(f"line {line_no}: empty Name")
        elif name in seen:
            name_errors.append(f"line {line_no}: duplicate Name '{name}' (first at line {seen[name]})")
        else:
            seen[name] = line_no
    if name_errors:
        report.fail(f"{filename}: row names: {'; '.join(name_errors)}")
    elif rows:
        report.ok(f"{filename}: {len(rows)} unique non-empty row names")

    for column, allowed in spec["enums"].items():
        errors = []
        for line_no, row in rows:
            value = row.get(column, "")
            if value not in allowed:
                errors.append(
                    f"line {line_no} ({row.get('Name', '?')}): {column}='{value}' "
                    f"not in {sorted(allowed)}"
                )
        if errors:
            for error in errors:
                report.fail(f"{filename}: invalid enum: {error}")
        elif rows:
            report.ok(f"{filename}: enum {column} valid in {len(rows)} rows")

    for column in spec["ints"]:
        errors = []
        for line_no, row in rows:
            value = row.get(column, "")
            try:
                int(value, 10)
            except ValueError:
                errors.append(f"line {line_no} ({row.get('Name', '?')}): {column}='{value}' is not an integer")
        if errors:
            for error in errors:
                report.fail(f"{filename}: invalid number: {error}")
        elif rows:
            report.ok(f"{filename}: integer column {column} valid in {len(rows)} rows")

    for column in spec["floats"]:
        errors = []
        for line_no, row in rows:
            value = row.get(column, "")
            try:
                number = float(value)
            except ValueError:
                errors.append(f"line {line_no} ({row.get('Name', '?')}): {column}='{value}' is not a number")
                continue
            if not math.isfinite(number):
                errors.append(f"line {line_no} ({row.get('Name', '?')}): {column}='{value}' is not finite")
        if errors:
            for error in errors:
                report.fail(f"{filename}: invalid number: {error}")
        elif rows:
            report.ok(f"{filename}: float column {column} valid in {len(rows)} rows")


def row_name_set(rows):
    return {row["Name"] for _, row in rows if row.get("Name", "").strip()}


def validate_foreign_keys(tables, report: Report):
    """Enemy.WeaponRowName -> Weapon.Name and Wave.EnemyRowName -> Enemy.Name."""
    enemy_rows = tables.get(ENEMY_FILE)
    weapon_rows = tables.get(WEAPON_FILE)
    wave_rows = tables.get(WAVE_FILE)

    if enemy_rows is not None and weapon_rows is not None:
        weapon_names = row_name_set(weapon_rows)
        errors = []
        checked = 0
        for line_no, row in enemy_rows:
            ref = row.get("WeaponRowName", "")
            if ref not in weapon_names:
                errors.append(f"line {line_no} ({row.get('Name', '?')}): WeaponRowName '{ref}' has no DT_WeaponStats row")
            else:
                checked += 1
        if errors:
            for error in errors:
                report.fail(f"foreign key {ENEMY_FILE}.WeaponRowName: {error}")
        elif enemy_rows:
            report.ok(f"foreign keys: {checked} Enemy.WeaponRowName refs resolve in DT_WeaponStats.Name")
    else:
        report.warn("foreign keys: Enemy.WeaponRowName check skipped (table unavailable)")

    if wave_rows is not None and enemy_rows is not None:
        enemy_names = row_name_set(enemy_rows)
        errors = []
        checked = 0
        for line_no, row in wave_rows:
            ref = row.get("EnemyRowName", "")
            if ref not in enemy_names:
                errors.append(f"line {line_no} ({row.get('Name', '?')}): EnemyRowName '{ref}' has no DT_EnemyStats row")
            else:
                checked += 1
        if errors:
            for error in errors:
                report.fail(f"foreign key {WAVE_FILE}.EnemyRowName: {error}")
        elif wave_rows:
            report.ok(f"foreign keys: {checked} Wave.EnemyRowName refs resolve in DT_EnemyStats.Name")
    else:
        report.warn("foreign keys: Wave.EnemyRowName check skipped (table unavailable)")


def validate_wave_totals(tables, report: Report):
    """Sum Count * enemy MaxHealth per WaveIndex and compare with the README."""
    enemy_rows = tables.get(ENEMY_FILE)
    wave_rows = tables.get(WAVE_FILE)
    if enemy_rows is None or wave_rows is None:
        report.warn("wave totals: skipped (table unavailable)")
        return

    enemies = {row["Name"]: row for _, row in enemy_rows if row.get("Name", "").strip()}
    buckets = {}
    for line_no, row in wave_rows:
        try:
            wave_index = int(row["WaveIndex"], 10)
            count = int(row["Count"], 10)
        except (KeyError, ValueError):
            continue  # Already reported by field validation.
        enemy = enemies.get(row.get("EnemyRowName", ""))
        if enemy is None:
            continue  # Already reported by the foreign-key check.
        try:
            max_health = int(enemy["MaxHealth"], 10)
        except (KeyError, ValueError):
            continue
        bucket = buckets.setdefault(wave_index, {"groups": 0, "enemies": 0, "hp": 0})
        bucket["groups"] += 1
        bucket["enemies"] += count
        bucket["hp"] += count * max_health

    for wave_index in sorted(EXPECTED_WAVES):
        expected = EXPECTED_WAVES[wave_index]
        bucket = buckets.get(wave_index)
        if bucket is None:
            report.fail(f"wave {wave_index}: no rows found (expected {expected['enemies']} enemies / {expected['hp']} HP)")
            continue
        matches = bucket["enemies"] == expected["enemies"] and bucket["hp"] == expected["hp"]
        message = (
            f"wave {wave_index}: groups={bucket['groups']} enemies={bucket['enemies']} "
            f"total_hp={bucket['hp']} (expected {expected['enemies']} / {expected['hp']})"
        )
        if matches:
            report.ok(message)
        else:
            report.fail(message)

    total_groups = sum(buckets.get(i, {}).get("groups", 0) for i in EXPECTED_WAVES)
    total_enemies = sum(buckets.get(i, {}).get("enemies", 0) for i in EXPECTED_WAVES)
    total_hp = sum(buckets.get(i, {}).get("hp", 0) for i in EXPECTED_WAVES)
    totals_match = (
        total_groups == EXPECTED_TOTAL_GROUPS
        and total_enemies == EXPECTED_TOTAL_ENEMIES
        and total_hp == EXPECTED_TOTAL_HP
    )
    message = (
        f"TOTAL: groups={total_groups} enemies={total_enemies} total_hp={total_hp} "
        f"(expected {EXPECTED_TOTAL_GROUPS} / {EXPECTED_TOTAL_ENEMIES} / {EXPECTED_TOTAL_HP})"
    )
    if totals_match:
        report.ok(message)
    else:
        report.fail(message)
    unexpected = sorted(set(buckets) - set(EXPECTED_WAVES))
    if unexpected:
        report.fail(f"wave totals: unexpected WaveIndex values {unexpected}")


def load_json(path: Path, report: Report):
    name = path.name
    try:
        raw = path.read_bytes()
    except OSError as exc:
        report.fail(f"{name}: cannot read: {exc}")
        return None
    if raw.startswith(codecs.BOM_UTF8):
        report.warn(f"{name}: UTF-8 BOM present")
        raw = raw[len(codecs.BOM_UTF8):]
    try:
        text = raw.decode("utf-8")
        data = json.loads(text)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        report.fail(f"{name}: not valid UTF-8 JSON: {exc}")
        return None
    if not isinstance(data, dict):
        report.fail(f"{name}: top-level JSON value must be an object")
        return None
    report.ok(f"{name}: valid UTF-8 JSON object")
    return data


def is_text(value):
    return isinstance(value, str) and value.strip() != ""


def validate_enemy_dialogue(enemy_key: str, entry, enemy_rows, report: Report):
    """Check one enemy dialogue entry; return True when it is complete."""
    name = f"{DIALOGUE_FILE}: enemies.{enemy_key}"
    if not isinstance(entry, dict):
        report.fail(f"{name}: must be an object")
        return False

    ok = True
    for key in REQUIRED_ENEMY_KEYS:
        if key not in entry:
            report.fail(f"{name}: missing key '{key}'")
            ok = False

    display_name = entry.get("display_name")
    if "display_name" in entry and not is_text(display_name):
        report.fail(f"{name}.display_name: must be a non-empty string")
        ok = False
    if is_text(display_name) and enemy_rows is not None:
        row = enemy_rows.get(enemy_key)
        if row is not None and display_name != row.get("DisplayName"):
            report.fail(
                f"{name}.display_name: '{display_name}' != DT_EnemyStats.DisplayName "
                f"'{row.get('DisplayName')}'"
            )
            ok = False

    if "meme_title" in entry and not is_text(entry.get("meme_title")):
        report.fail(f"{name}.meme_title: must be a non-empty string")
        ok = False

    if "lines" in entry:
        lines = entry.get("lines")
        if not isinstance(lines, dict):
            report.fail(f"{name}.lines: must be an object")
            ok = False
        else:
            for line_key in REQUIRED_LINE_KEYS:
                if line_key not in lines:
                    report.fail(f"{name}.lines: missing key '{line_key}'")
                    ok = False
                    continue
                values = lines.get(line_key)
                if not isinstance(values, list) or not values:
                    report.fail(f"{name}.lines.{line_key}: must be a non-empty list of strings")
                    ok = False
                elif any(not is_text(item) for item in values):
                    report.fail(f"{name}.lines.{line_key}: every line must be a non-empty string")
                    ok = False
    return ok


def validate_dialogues(data_dir: Path, tables, report: Report):
    path = data_dir / DIALOGUE_FILE
    data = load_json(path, report)
    if data is None:
        return

    for key in ("enemies", "hud"):
        if key not in data:
            report.fail(f"{DIALOGUE_FILE}: missing top-level key '{key}'")
    extra_top = sorted(set(data) - {"enemies", "hud"})
    if extra_top:
        report.warn(f"{DIALOGUE_FILE}: unexpected top-level keys {extra_top}")

    enemy_rows = tables.get(ENEMY_FILE)
    enemy_rows_by_name = None if enemy_rows is None else {row["Name"]: row for _, row in enemy_rows}

    enemies = data.get("enemies")
    if isinstance(enemies, dict):
        if enemy_rows is None:
            report.warn(f"{DIALOGUE_FILE}: enemies checked by required keys only (DT_EnemyStats unavailable)")
            required_enemy_keys = sorted(enemies)
        else:
            required_enemy_keys = sorted(row_name_set(enemy_rows))
            missing = sorted(set(required_enemy_keys) - set(enemies))
            extra = sorted(set(enemies) - set(required_enemy_keys))
            if missing:
                report.fail(f"{DIALOGUE_FILE}: enemies missing for DT_EnemyStats rows {missing}")
            if extra:
                report.warn(f"{DIALOGUE_FILE}: enemies entries without a DT_EnemyStats row {extra}")
            if not missing:
                report.ok(f"{DIALOGUE_FILE}: every DT_EnemyStats Name has an enemies entry ({len(required_enemy_keys)})")
        complete = 0
        for key in required_enemy_keys:
            if key not in enemies:
                continue
            if validate_enemy_dialogue(key, enemies[key], enemy_rows_by_name, report):
                complete += 1
        if complete == len(required_enemy_keys) and required_enemy_keys:
            report.ok(
                f"{DIALOGUE_FILE}: {complete} enemy entries have display_name/meme_title/lines "
                f"with {len(REQUIRED_LINE_KEYS)} non-empty line groups"
            )
    elif "enemies" in data:
        report.fail(f"{DIALOGUE_FILE}: 'enemies' must be an object")

    hud = data.get("hud")
    if isinstance(hud, dict):
        extra_hud = sorted(set(hud) - set(REQUIRED_HUD_KEYS))
        if extra_hud:
            report.warn(f"{DIALOGUE_FILE}: unexpected hud keys {extra_hud}")
        complete = 0
        for key in REQUIRED_HUD_KEYS:
            if key not in hud:
                report.fail(f"{DIALOGUE_FILE}: hud missing key '{key}'")
                continue
            value = hud[key]
            if key == "wave_start":
                if not isinstance(value, dict):
                    report.fail(f"{DIALOGUE_FILE}: hud.wave_start must be an object")
                    continue
                missing = [k for k in REQUIRED_WAVE_START_KEYS if k not in value]
                bad = [k for k in REQUIRED_WAVE_START_KEYS if k in value and not is_text(value[k])]
                if missing:
                    report.fail(f"{DIALOGUE_FILE}: hud.wave_start missing keys {missing}")
                if bad:
                    report.fail(f"{DIALOGUE_FILE}: hud.wave_start values must be non-empty strings: {bad}")
                if not missing and not bad:
                    complete += 1
                continue
            if not is_text(value):
                report.fail(f"{DIALOGUE_FILE}: hud.{key} must be a non-empty string")
                continue
            complete += 1
        if complete == len(REQUIRED_HUD_KEYS):
            report.ok(f"{DIALOGUE_FILE}: all {len(REQUIRED_HUD_KEYS)} required hud keys present and non-empty")
    elif "hud" in data:
        report.fail(f"{DIALOGUE_FILE}: 'hud' must be an object")


def validate(data_dir: Path):
    report = Report()
    tables = {}
    for filename, spec in TABLE_SPECS.items():
        path = data_dir / filename
        if not path.is_file():
            report.fail(f"{filename}: file not found in {data_dir}")
            tables[filename] = None
            continue
        rows = load_csv(path, spec["columns"], report)
        tables[filename] = rows
        if rows is not None:
            validate_rows(filename, spec, rows, report)

    validate_foreign_keys(tables, report)
    validate_wave_totals(tables, report)
    validate_dialogues(data_dir, tables, report)

    status = "PASS" if report.failed == 0 else "FAIL"
    print(
        f"RESULT: {status} ({report.passed} checks passed, {report.failed} failed, "
        f"{report.warnings} warnings)"
    )
    return 0 if report.failed == 0 else 1


def main():
    parser = argparse.ArgumentParser(description="Validate Zero-Strafe data tables and dialogue keys.")
    parser.add_argument(
        "--data-dir",
        default=str(DEFAULT_DATA_DIR),
        help="directory containing the source CSV/JSON files (default: RawAssets/Data)",
    )
    args = parser.parse_args()
    data_dir = Path(args.data_dir)
    if not data_dir.is_dir():
        print(f"[validate_data_tables] ERROR: data directory not found: {data_dir}", file=sys.stderr)
        return 2
    print(f"[validate_data_tables] data dir: {data_dir.resolve()}")
    return validate(data_dir)


if __name__ == "__main__":
    sys.exit(main())
