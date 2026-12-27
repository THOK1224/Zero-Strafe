"""Synthesize basic zombie combat SFX as 48 kHz / 16-bit PCM WAV (stdlib only).

Usage:
    python Scripts/audio/synth_zombie_sfx.py [--output-dir DIR]

Generates three deterministic mono WAV files under RawAssets/Audio/Export/:
  * sfx_zombie_growl_01.wav   low guttural growl
  * sfx_zombie_melee_hit.wav  blunt pounce / hit
  * sfx_zombie_death_01.wav   collapse and dissipating tail
Each file is written with the standard-library wave module, then read back to
verify sample rate, sample width, PCM format, duration and non-silent peak/RMS.
Exit code 0 = all 3 verified, 1 = synthesis or verification failure,
2 = usage / output directory error.
"""
from __future__ import annotations

import argparse
import math
import os
import random
import struct
import sys
import wave
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT_DIR = REPO_ROOT / "RawAssets" / "Audio" / "Export"

SAMPLE_RATE = 48000
SAMPLE_WIDTH = 2  # bytes -> 16-bit PCM
CHANNELS = 1
FULL_SCALE = 32767.0
MIN_PEAK = 0.05
MAX_PEAK = 0.999
MIN_RMS = 0.01


@dataclass(frozen=True)
class SoundSpec:
    filename: str
    label: str
    duration_s: float
    min_duration_s: float
    max_duration_s: float
    peak_target: float


SOUND_SPECS = (
    SoundSpec("sfx_zombie_growl_01.wav", "低沉嘶吼", 1.40, 0.90, 2.00, 0.82),
    SoundSpec("sfx_zombie_melee_hit.wav", "钝击扑击", 0.55, 0.25, 1.00, 0.86),
    SoundSpec("sfx_zombie_death_01.wav", "倒地消散", 1.60, 0.90, 2.50, 0.80),
)


# ============================================================================
# 【第 1 层】内部工具区：滤波器、包络与归一化
# ============================================================================


def _biquad(samples, b0, b1, b2, a1, a2):
    out = [0.0] * len(samples)
    z1 = z2 = 0.0
    for index, value in enumerate(samples):
        result = b0 * value + z1
        z1 = b1 * value - a1 * result + z2
        z2 = b2 * value - a2 * result
        out[index] = result
    return out


def _lowpass(samples, cutoff_hz, q=0.7071):
    w0 = 2.0 * math.pi * cutoff_hz / SAMPLE_RATE
    alpha = math.sin(w0) / (2.0 * q)
    cos_w0 = math.cos(w0)
    a0 = 1.0 + alpha
    return _biquad(samples, (1.0 - cos_w0) / 2.0 / a0, (1.0 - cos_w0) / a0,
                   (1.0 - cos_w0) / 2.0 / a0, -2.0 * cos_w0 / a0, (1.0 - alpha) / a0)


def _highpass(samples, cutoff_hz, q=0.7071):
    w0 = 2.0 * math.pi * cutoff_hz / SAMPLE_RATE
    alpha = math.sin(w0) / (2.0 * q)
    cos_w0 = math.cos(w0)
    a0 = 1.0 + alpha
    return _biquad(samples, (1.0 + cos_w0) / 2.0 / a0, -(1.0 + cos_w0) / a0,
                   (1.0 + cos_w0) / 2.0 / a0, -2.0 * cos_w0 / a0, (1.0 - alpha) / a0)


def _bandpass(samples, center_hz, q):
    w0 = 2.0 * math.pi * center_hz / SAMPLE_RATE
    alpha = math.sin(w0) / (2.0 * q)
    cos_w0 = math.cos(w0)
    a0 = 1.0 + alpha
    return _biquad(samples, alpha / a0, 0.0, -alpha / a0,
                   -2.0 * cos_w0 / a0, (1.0 - alpha) / a0)


def _fade_env(t, duration, attack, release):
    if t < attack:
        return 0.5 - 0.5 * math.cos(math.pi * t / attack)
    remaining = duration - t
    if remaining < release:
        return 0.5 - 0.5 * math.cos(math.pi * max(remaining, 0.0) / release)
    return 1.0


def _normalize_peak(samples, target_peak):
    peak = max((abs(value) for value in samples), default=0.0)
    if peak <= 1e-9:
        raise ValueError("synthesized a silent signal")
    scale = target_peak / peak
    return [value * scale for value in samples]


# ============================================================================
# 【第 2 层】音效合成区：嘶吼、钝击与倒地消散
# ============================================================================


def _synth_growl(duration_s):
    count = int(round(SAMPLE_RATE * duration_s))
    rng = random.Random(0x6A0A1)
    noise = [rng.uniform(-1.0, 1.0) for _ in range(count)]
    slow_noise = _normalize_peak(_lowpass(noise, 28.0), 1.0)

    source = []
    phase = 0.0
    for index in range(count):
        t = index / SAMPLE_RATE
        f0 = 74.0 - 18.0 * (t / duration_s)
        f0 += 4.5 * math.sin(2.0 * math.pi * 1.7 * t) + 1.8 * math.sin(2.0 * math.pi * 6.3 * t)
        phase += f0 / SAMPLE_RATE
        source.append(2.0 * (phase - math.floor(phase + 0.5)))

    chest = _lowpass(source, 900.0)
    formant1 = _bandpass(source, 340.0, 2.8)
    formant2 = _bandpass(source, 780.0, 3.2)
    formant3 = _bandpass(source, 1450.0, 4.0)
    breath1 = _bandpass(noise, 520.0, 1.1)
    breath2 = _bandpass(noise, 1700.0, 1.4)

    out = []
    for index in range(count):
        t = index / SAMPLE_RATE
        env = _fade_env(t, duration_s, 0.09, 0.28)
        env *= 0.78 + 0.22 * math.sin(math.pi * min(t / duration_s, 1.0))
        rough = 0.80 + 0.20 * slow_noise[index] + 0.14 * math.sin(2.0 * math.pi * 24.0 * t)
        body = (
            0.60 * chest[index]
            + 0.90 * formant1[index]
            + 0.55 * formant2[index]
            + 0.28 * formant3[index]
            + 0.22 * breath1[index]
            + 0.10 * breath2[index]
        )
        out.append(body * env * rough)
    return out


def _synth_melee_hit(duration_s):
    count = int(round(SAMPLE_RATE * duration_s))
    rng = random.Random(0x2B17)
    noise = [rng.uniform(-1.0, 1.0) for _ in range(count)]
    low_noise = _lowpass(noise, 1400.0)
    click = _highpass(noise, 2800.0)

    out = []
    phase = 0.0
    for index in range(count):
        t = index / SAMPLE_RATE
        freq = 46.0 + 125.0 * math.exp(-t / 0.038)
        phase += freq / SAMPLE_RATE
        thump = math.sin(phase) + 0.35 * math.sin(2.0 * phase)
        sample = (
            0.95 * thump * math.exp(-t / 0.085)
            + 0.55 * low_noise[index] * math.exp(-t / 0.05)
            + 0.30 * click[index] * math.exp(-t / 0.012)
        )
        slap_t = t - 0.10
        if slap_t >= 0.0:
            sample += 0.35 * math.sin(2.0 * math.pi * 150.0 * slap_t) * math.exp(-slap_t / 0.035)
        sample = math.tanh(sample * 1.35) / 1.35
        out.append(sample * _fade_env(t, duration_s, 0.003, 0.06))
    return out


def _synth_death(duration_s):
    count = int(round(SAMPLE_RATE * duration_s))
    rng = random.Random(0xDEAD5)
    noise = [rng.uniform(-1.0, 1.0) for _ in range(count)]
    low_hit_noise = _lowpass(noise, 700.0)
    hiss_low = _bandpass(noise, 2200.0, 1.3)
    hiss_air = _bandpass(noise, 900.0, 1.0)

    growl_raw = []
    phase = 0.0
    for index in range(count):
        t = index / SAMPLE_RATE
        f0 = 34.0 + 72.0 * math.exp(-t / 0.55)
        f0 += 3.0 * math.sin(2.0 * math.pi * 5.7 * t) * math.exp(-t / 0.7)
        phase += f0 / SAMPLE_RATE
        growl_raw.append(2.0 * (phase - math.floor(phase + 0.5)))

    chest = _lowpass(growl_raw, 900.0)
    formant1 = _bandpass(growl_raw, 320.0, 2.6)
    formant2 = _bandpass(growl_raw, 760.0, 3.2)

    thud_start = 0.72
    hiss_start = 0.85
    thud_phase = 0.0
    out = []
    for index in range(count):
        t = index / SAMPLE_RATE
        growl_env = _fade_env(t, duration_s, 0.04, 0.30) * math.exp(-t / 0.65)
        sample = (0.55 * chest[index] + 0.90 * formant1[index] + 0.45 * formant2[index]) * growl_env

        if t >= thud_start:
            thud_t = t - thud_start
            thud_freq = 38.0 + 80.0 * math.exp(-thud_t / 0.05)
            thud_phase += thud_freq / SAMPLE_RATE
            sample += 0.85 * math.sin(thud_phase) * math.exp(-thud_t / 0.11)
            sample += 0.35 * low_hit_noise[index] * math.exp(-thud_t / 0.06)

        if t >= hiss_start:
            hiss_t = t - hiss_start
            swell = min(1.0, hiss_t / 0.12)
            sample += (0.22 * hiss_low[index] + 0.14 * hiss_air[index]) * swell * math.exp(-hiss_t / 0.26)

        out.append(sample * _fade_env(t, duration_s, 0.01, 0.26))
    return out


SYNTHESIZERS = {
    "sfx_zombie_growl_01.wav": _synth_growl,
    "sfx_zombie_melee_hit.wav": _synth_melee_hit,
    "sfx_zombie_death_01.wav": _synth_death,
}


# ============================================================================
# 【第 3 层】对外入口区：WAV 写盘、wave 回读校验与退出码
# ============================================================================


def _write_wav(path: Path, samples) -> None:
    pcm = [max(-32768, min(32767, int(round(value * FULL_SCALE)))) for value in samples]
    data = struct.pack(f"<{len(pcm)}h", *pcm)
    temp = path.with_name(path.name + ".tmp")
    try:
        with wave.open(str(temp), "wb") as handle:
            handle.setnchannels(CHANNELS)
            handle.setsampwidth(SAMPLE_WIDTH)
            handle.setframerate(SAMPLE_RATE)
            handle.writeframes(data)
        os.replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()


def _verify_wav(path: Path, spec: SoundSpec) -> tuple[bool, str]:
    problems = []
    try:
        with wave.open(str(path), "rb") as handle:
            channels = handle.getnchannels()
            sampwidth = handle.getsampwidth()
            framerate = handle.getframerate()
            compression = handle.getcomptype()
            frames = handle.getnframes()
            raw = handle.readframes(frames)
    except (OSError, wave.Error, EOFError) as exc:
        return False, f"cannot read back: {exc}"

    if framerate != SAMPLE_RATE:
        problems.append(f"framerate={framerate} (expected {SAMPLE_RATE})")
    if sampwidth != SAMPLE_WIDTH:
        problems.append(f"sampwidth={sampwidth} (expected {SAMPLE_WIDTH})")
    if channels != CHANNELS:
        problems.append(f"channels={channels} (expected {CHANNELS})")
    if compression != "NONE":
        problems.append(f"compression={compression} (expected PCM NONE)")
    expected_bytes = frames * SAMPLE_WIDTH * CHANNELS
    if len(raw) != expected_bytes:
        problems.append(f"data bytes={len(raw)} (expected {expected_bytes})")

    duration = frames / framerate if framerate else 0.0
    if not spec.min_duration_s <= duration <= spec.max_duration_s:
        problems.append(
            f"duration={duration:.3f} s not in [{spec.min_duration_s:.2f}, {spec.max_duration_s:.2f}]"
        )
    if abs(duration - spec.duration_s) > 0.02:
        problems.append(f"duration={duration:.3f} s differs from target {spec.duration_s:.2f} s")

    if len(raw) == expected_bytes and expected_bytes > 0:
        values = struct.unpack(f"<{frames * channels}h", raw)
        peak_abs = max(abs(value) for value in values)
        peak = peak_abs / FULL_SCALE
        rms = math.sqrt(sum((value / FULL_SCALE) ** 2 for value in values) / len(values))
        if peak < MIN_PEAK:
            problems.append(f"signal too quiet: peak={peak:.4f} < {MIN_PEAK}")
        if peak > MAX_PEAK:
            problems.append(f"signal clips: peak={peak:.4f} > {MAX_PEAK}")
        if rms < MIN_RMS:
            problems.append(f"non-silent RMS check failed: rms={rms:.4f} < {MIN_RMS}")
        detail = (
            f"{framerate} Hz / {sampwidth * 8}-bit PCM / {channels} ch, "
            f"{duration:.3f} s, peak={peak:.3f} ({peak_abs}), rms={rms:.3f}"
        )
    else:
        detail = f"{framerate} Hz / {sampwidth * 8}-bit PCM / {channels} ch, no samples"

    if problems:
        return False, "; ".join(problems)
    return True, detail


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="synth_zombie_sfx.py",
        description="Synthesize 3 zombie combat SFX WAV files (48 kHz / 16-bit PCM).",
    )
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="output folder (default: RawAssets/Audio/Export)",
    )
    args = parser.parse_args(argv)
    output_dir = Path(args.output_dir)
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        print(f"[synth_zombie_sfx] ERROR: cannot create {output_dir}: {exc}", file=sys.stderr)
        return 2

    print(f"[synth_zombie_sfx] output dir: {output_dir.resolve()}")
    passed = 0
    for spec in SOUND_SPECS:
        path = output_dir / spec.filename
        try:
            samples = SYNTHESIZERS[spec.filename](spec.duration_s)
            if not samples:
                raise ValueError("empty sample list")
            _write_wav(path, _normalize_peak(samples, spec.peak_target))
            ok, detail = _verify_wav(path, spec)
        except (OSError, ValueError, wave.Error) as exc:
            ok, detail = False, f"error: {exc}"
        if ok:
            passed += 1
            print(f"[ok] {spec.filename} ({spec.label}): {detail}")
        else:
            print(f"[FAIL] {spec.filename} ({spec.label}): {detail}")

    status = "PASS" if passed == len(SOUND_SPECS) else "FAIL"
    print(
        f"\nRESULT: {status} ({passed}/{len(SOUND_SPECS)} WAV verified at "
        f"{SAMPLE_RATE} Hz, {SAMPLE_WIDTH * 8}-bit PCM)"
    )
    return 0 if passed == len(SOUND_SPECS) else 1


if __name__ == "__main__":
    sys.exit(main())
