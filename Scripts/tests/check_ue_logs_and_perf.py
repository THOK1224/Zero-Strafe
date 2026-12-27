"""UE 日志与性能体检脚本（纯标准库）。

用法：
    python Scripts/tests/check_ue_logs_and_perf.py [LOG_PATH] [--log-dir DIR]

不传 LOG_PATH 时扫描 --log-dir（默认 Saved/Logs）下最新修改的 *.log。
输出：
  * Automation Test 的通过 / 失败明细；
  * 引擎启动前自检错误（位于 LogEngine: Initializing Engine... 之前）与
    项目运行期 LogZeroStrafe / LogMaterial / LogKawaiiPhysics / LogRenderer
    报错、警告的分组统计；
  * 引擎初始化耗时、日志时间跨度、自动化测试窗口耗时；
  * 日志中可选的 FPS / 帧耗时采样（没有则标注未发现）。
退出码：0 通过；1 项目运行期错误 > 0 或存在非 Success 的自动化测试；
        2 日志文件缺失或无法读取。
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_LOG_DIR = ROOT / "Saved" / "Logs"

PROJECT_CATEGORIES = ("LogZeroStrafe", "LogMaterial", "LogKawaiiPhysics", "LogRenderer")
ENGINE_INIT_MARKER = "LogEngine: Initializing Engine..."

# ============================================================================
# 【第 1 层】常量与正则定义区：日志行格式、测试结果与性能指标
# ============================================================================

TIMESTAMP_RE = re.compile(r"^\[(\d{4})\.(\d{2})\.(\d{2})-(\d{2})\.(\d{2})\.(\d{2}):(\d{3})\]")
SEVERITY_RE = re.compile(
    r"^(?:\[[^\]]*\]\[\s*\d+\])?Log([A-Za-z0-9_]+):\s*(Error|Warning|Fatal|Critical):"
)
TEST_COMPLETED_RE = re.compile(
    r"Test Completed\.\s+Result=\{([^}]*)\}\s+Name=\{([^}]*)\}\s+Path=\{([^}]*)\}"
)
ENGINE_INIT_TIME_RE = re.compile(
    r"\(Engine Initialization\) Total time:\s*([\d.]+)\s*seconds"
)
TESTS_FOUND_RE = re.compile(r"Found (\d+) automation tests")
TESTS_PERFORMED_RE = re.compile(r"Automation Test Queue Empty\s+(\d+) tests performed")
FPS_PATTERNS = (
    re.compile(r"\b(?:avg|average|mean|min|max)\s*fps\s*[=:]\s*(\d+(?:\.\d+)?)", re.I),
    re.compile(r"\bfps\s*[=:]\s*(\d+(?:\.\d+)?)", re.I),
    re.compile(r"\b(\d+(?:\.\d+)?)\s*fps\b", re.I),
    re.compile(r"\b(?:avg|average|mean)?\s*frame\s*time(?:\s*ms)?\s*[=:]\s*(\d+(?:\.\d+)?)", re.I),
    re.compile(r"\b(?:avg|average|mean)frame(?:time)?(?:ms)?\s*[=:]\s*(\d+(?:\.\d+)?)", re.I),
)


@dataclass
class TestResult:
    name: str
    path: str
    result: str
    line_no: int


@dataclass
class LogReport:
    path: Path
    lines: list[str]
    engine_init_index: int | None
    timestamps: list[tuple[int, datetime]] = field(default_factory=list)
    tests: list[TestResult] = field(default_factory=list)
    found_count: int | None = None
    performed_count: int | None = None
    engine_init_seconds: float | None = None
    project_stats: Counter = field(default_factory=Counter)
    project_examples: dict[tuple[str, str], list[tuple[int, str]]] = field(default_factory=dict)
    startup_stats: Counter = field(default_factory=Counter)
    startup_examples: dict[tuple[str, str], tuple[int, str]] = field(default_factory=dict)
    fps_samples: list[tuple[int, str]] = field(default_factory=list)


# ============================================================================
# 【第 2 层】日志解析工具区：时间、测试结果、错误分组与性能采样
# ============================================================================


def _parse_timestamp(line: str) -> datetime | None:
    match = TIMESTAMP_RE.match(line)
    if not match:
        return None
    year, month, day, hour, minute, second, millis = (int(g) for g in match.groups())
    return datetime(year, month, day, hour, minute, second, millis * 1000)


def _parse_severity(line: str) -> tuple[str, str] | None:
    match = SEVERITY_RE.match(line)
    if not match:
        return None
    return f"Log{match.group(1)}", match.group(2)


def _first_timestamp_at_or_after(timestamps: list[tuple[int, datetime]], index: int) -> datetime | None:
    for line_index, value in timestamps:
        if line_index >= index:
            return value
    return None


def _marker_time(lines: list[str], timestamps: list[tuple[int, datetime]], marker: str, last: bool = False) -> datetime | None:
    ts_by_index = dict(timestamps)
    indices = [i for i, line in enumerate(lines) if marker in line and i in ts_by_index]
    if not indices:
        return None
    return ts_by_index[indices[-1] if last else indices[0]]


def _extract_tests(lines: list[str]) -> list[TestResult]:
    tests: list[TestResult] = []
    for idx, line in enumerate(lines, 1):
        match = TEST_COMPLETED_RE.search(line)
        if match:
            result, name, path = match.groups()
            tests.append(TestResult(name=name.strip(), path=path.strip(), result=result.strip(), line_no=idx))
    return tests


def _extract_fps(lines: list[str], start_line: int) -> list[tuple[int, str]]:
    samples: list[tuple[int, str]] = []
    for idx in range(start_line, len(lines)):
        line = lines[idx]
        if "fps" not in line.lower() and "frame time" not in line.lower() and "frametime" not in line.lower():
            continue
        for pattern in FPS_PATTERNS:
            match = pattern.search(line)
            if match:
                samples.append((idx + 1, line.rstrip()))
                break
    return samples


def _parse_log(path: Path) -> LogReport:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    engine_init_index = next(
        (i for i, line in enumerate(lines) if ENGINE_INIT_MARKER in line), None
    )
    runtime_start = engine_init_index if engine_init_index is not None else 0
    report = LogReport(
        path=path,
        lines=lines,
        engine_init_index=engine_init_index,
        tests=_extract_tests(lines),
    )
    report.timestamps = [
        (idx, dt) for idx, line in enumerate(lines) if (dt := _parse_timestamp(line)) is not None
    ]
    for line in lines:
        if report.found_count is None and (m := TESTS_FOUND_RE.search(line)):
            report.found_count = int(m.group(1))
        if report.performed_count is None and (m := TESTS_PERFORMED_RE.search(line)):
            report.performed_count = int(m.group(1))
        if report.engine_init_seconds is None and (m := ENGINE_INIT_TIME_RE.search(line)):
            report.engine_init_seconds = float(m.group(1))

    for idx, line in enumerate(lines):
        parsed = _parse_severity(line)
        if not parsed:
            continue
        category, severity = parsed
        if idx < runtime_start:
            report.startup_stats[(category, severity)] += 1
            report.startup_examples.setdefault((category, severity), (idx + 1, line.strip()))
        elif category in PROJECT_CATEGORIES:
            report.project_stats[(category, severity)] += 1
            report.project_examples.setdefault((category, severity), []).append((idx + 1, line.strip()))
    report.fps_samples = _extract_fps(lines, runtime_start)
    return report


def _latest_log(log_dir: Path) -> Path | None:
    candidates = sorted(
        (p for p in log_dir.glob("*.log") if p.is_file()),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return candidates[0] if candidates else None


# ============================================================================
# 【第 3 层】对外入口区：汇总输出与退出码
# ============================================================================


def _format_seconds(seconds: float) -> str:
    return f"{seconds:.3f} s"


def _print_timing(report: LogReport) -> None:
    print("\n[timing]")
    if report.engine_init_seconds is not None:
        print(f"  engine initialization (LogLoad): {report.engine_init_seconds:.2f} s")
    else:
        print("  engine initialization (LogLoad): not found")
    if report.timestamps:
        first = report.timestamps[0][1]
        last = report.timestamps[-1][1]
        print(f"  log timestamp span: {_format_seconds((last - first).total_seconds())} ({first} -> {last})")
    else:
        print("  log timestamp span: no timestamped lines")
    if report.engine_init_index is not None and report.timestamps:
        init_time = _first_timestamp_at_or_after(report.timestamps, report.engine_init_index)
        last = report.timestamps[-1][1]
        if init_time is not None:
            print(f"  runtime after engine-init marker: {_format_seconds((last - init_time).total_seconds())}")
    else:
        print("  runtime after engine-init marker: marker not found (all lines treated as runtime)")
    start = _marker_time(report.lines, report.timestamps, "automation tests based on")
    end = _marker_time(report.lines, report.timestamps, "Automation Test Queue Empty")
    if start is not None and end is not None:
        print(f"  automation test window: {_format_seconds((end - start).total_seconds())}")


def _print_tests(report: LogReport) -> None:
    print("\n[automation tests]")
    if report.found_count is not None:
        print(f"  discovered: {report.found_count}")
    if report.performed_count is not None:
        print(f"  performed: {report.performed_count}")
    if not report.tests:
        print("  completed results: none found")
        return
    counts = Counter(t.result for t in report.tests)
    print("  results: " + ", ".join(f"{key}={value}" for key, value in sorted(counts.items())))
    for test in report.tests:
        print(f"  [{test.result}] {test.path} ({test.name}) line={test.line_no}")


def _print_stats(report: LogReport) -> None:
    print("\n[project runtime: LogZeroStrafe / LogMaterial / LogKawaiiPhysics / LogRenderer]")
    for category in PROJECT_CATEGORIES:
        error = report.project_stats.get((category, "Error"), 0) + report.project_stats.get((category, "Fatal"), 0) + report.project_stats.get((category, "Critical"), 0)
        warning = report.project_stats.get((category, "Warning"), 0)
        print(f"  {category}: errors={error} warnings={warning}")
        for severity in ("Error", "Fatal", "Critical", "Warning"):
            examples = report.project_examples.get((category, severity), [])
            if examples:
                line_no, text = examples[0]
                print(f"    first {severity} at line {line_no}: {text[:200]}")
    total_errors = sum(
        count
        for (category, severity), count in report.project_stats.items()
        if severity in ("Error", "Fatal", "Critical")
    )
    total_warnings = sum(
        count for (category, severity), count in report.project_stats.items() if severity == "Warning"
    )
    print(f"  project errors total={total_errors}, warnings total={total_warnings}")

    print("\n[engine startup self-check before 'LogEngine: Initializing Engine...' (not counted as project errors)]")
    if report.engine_init_index is None:
        print("  marker not found; startup region empty")
        return
    if not report.startup_stats:
        print("  no error/warning lines before the marker")
        return
    for (category, severity), count in sorted(report.startup_stats.items(), key=lambda item: (-item[1], item[0])):
        line_no, text = report.startup_examples[(category, severity)]
        print(f"  {category}: {severity} x{count} (first at line {line_no}) e.g. {text[:160]}")


def _print_perf(report: LogReport) -> None:
    print("\n[optional frame-rate / frame-time samples]")
    if not report.fps_samples:
        print("  none found in this log")
        return
    for line_no, text in report.fps_samples[:20]:
        print(f"  line {line_no}: {text[:200]}")
    if len(report.fps_samples) > 20:
        print(f"  ... {len(report.fps_samples) - 20} more samples")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="check_ue_logs_and_perf.py",
        description="Summarize UE automation tests, project errors/warnings, timing and optional FPS metrics.",
    )
    parser.add_argument("log", nargs="?", default=None, help="UE log file path (optional)")
    parser.add_argument(
        "--log-dir",
        default=str(DEFAULT_LOG_DIR),
        help="directory scanned for the latest *.log when LOG_PATH is omitted (default: Saved/Logs)",
    )
    args = parser.parse_args(argv)

    if args.log:
        log_path = Path(args.log)
    else:
        log_path = _latest_log(Path(args.log_dir))
        if log_path is None:
            print(f"ERROR: no *.log found in {args.log_dir}", file=sys.stderr)
            return 2
    if not log_path.is_file():
        print(f"ERROR: log file not found: {log_path}", file=sys.stderr)
        return 2

    report = _parse_log(log_path)
    print("=== UE Log & Perf Check ===")
    print(f"log file: {log_path.resolve()}")
    print(f"size: {log_path.stat().st_size} bytes, lines: {len(report.lines)}")
    _print_timing(report)
    _print_tests(report)
    _print_stats(report)
    _print_perf(report)

    project_errors = sum(
        count
        for (category, severity), count in report.project_stats.items()
        if severity in ("Error", "Fatal", "Critical")
    )
    project_warnings = sum(
        count for (category, severity), count in report.project_stats.items() if severity == "Warning"
    )
    non_success = [t for t in report.tests if t.result.lower() != "success"]
    summary = (
        f"{len(report.tests)} completed tests, {len(report.tests) - len(non_success)} Success, "
        f"{len(non_success)} non-Success; project errors={project_errors}, warnings={project_warnings}"
    )
    if project_errors > 0 or non_success:
        print(f"\nRESULT: FAIL ({summary})")
        return 1
    print(f"\nRESULT: PASS ({summary})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
