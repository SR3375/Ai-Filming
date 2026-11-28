#!/usr/bin/env python3
"""Find the 15s window inside a track that fits a quiet-intro + peak structure.

    python3 find_music_window.py <music> [--dur 15] [--lead 3] [--peak 11] [--tol 0.35]

Accepts a window at start s only if: (1) no onset in [s, s+lead];
(2) an onset within s+peak +/- tol; (3) that onset is the strongest in the window.
Ranks by peak/second-strongest. Exit code 1 when no window qualifies.
"""
import math
import subprocess
import sys

SR, WIN = 8000, 0.05


def pcm(path):
    p = subprocess.run(["ffmpeg", "-v", "quiet", "-i", path, "-ac", "1",
                        "-ar", str(SR), "-f", "s16le", "-"], capture_output=True)
    import array
    a = array.array("h")
    a.frombytes(p.stdout[: len(p.stdout) // 2 * 2])
    return a


def envelope(smp):
    step = int(SR * WIN)
    env = []
    for i in range(0, len(smp) - step, step):
        c = smp[i:i + step]
        env.append((sum(v * v for v in c) / len(c)) ** 0.5)
    return env


def onsets_and_strength(env):
    if len(env) < 4:
        return []
    lg = [math.log(e + 1.0) for e in env]
    d = [lg[i] - lg[i - 1] for i in range(1, len(lg))]
    srt = sorted(d)
    med = srt[len(srt) // 2]
    mad = sorted(abs(x - med) for x in d)[len(d) // 2]
    thr = max(med + 1.5 * 1.4826 * mad, med + 0.20)
    out = []
    for i in range(1, len(d) - 1):
        if d[i] > thr and d[i] >= d[i - 1] and d[i] >= d[i + 1]:
            t = (i + 1) * WIN
            if not out or t - out[-1][0] > 0.12:
                out.append((round(t, 2), round(d[i], 3)))
    return out


def estimate_bpm(ons):
    ts = [t for t, _ in ons]
    if len(ts) < 4:
        return None, 0
    gaps = sorted(b - a for a, b in zip(ts, ts[1:]) if b - a > 0.08)
    if not gaps:
        return None, 0
    bpm = 60.0 / gaps[len(gaps) // 2]
    while bpm < 70:
        bpm *= 2
    while bpm > 190:
        bpm /= 2
    return round(bpm, 1), len(gaps)


def find(ons, total, dur=15.0, lead=3.0, peak=11.0, tol=0.35):
    best, s = None, 0.0
    while s + dur <= total + 0.001:
        w = [(t, v) for t, v in ons if s <= t < s + dur]
        ok = w and not any(t < s + lead for t, _ in w)
        if ok:
            tmax, vmax = max(w, key=lambda x: x[1])
            if abs(tmax - (s + peak)) <= tol:
                second = max((v for t, v in w if t != tmax), default=0.0)
                score = vmax / max(second, 1e-6)
                if best is None or score > best["score"]:
                    best = {"start": round(s, 2), "peak_t": tmax, "peak_v": vmax,
                            "second": round(second, 3), "score": round(score, 2), "onsets": w}
        s = round(s + WIN, 2)
    return best


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    path = argv[1]
    arg = lambda flag, d: float(argv[argv.index(flag) + 1]) if flag in argv else d
    dur, lead, peak, tol = arg("--dur", 15.0), arg("--lead", 3.0), arg("--peak", 11.0), arg("--tol", 0.35)
    smp = pcm(path)
    if not smp:
        print("decode failed")
        return 1
    env = envelope(smp)
    total = len(env) * WIN
    ons = onsets_and_strength(env)
    bpm, gaps = estimate_bpm(ons)
    print(f"file {path}\nduration {total:.2f}s  onsets {len(ons)}  bpm ~{bpm} (gaps {gaps})")
    best = find(ons, total, dur, lead, peak, tol)
    if not best:
        print("\nno window satisfies: quiet first %.1fs + strongest onset at %.2fs" % (lead, peak))
        return 1
    print(f"\nbest start {best['start']:.2f}s -> cut {dur:.0f}s from there")
    print(f"  peak at {best['peak_t']:.2f}s = {best['peak_t'] - best['start']:.2f}s into window, strength {best['peak_v']}")
    print(f"  second strongest {best['second']}  ratio {best['score']} (reject below ~2.0)")
    print(f"  onsets in window: {[round(t - best['start'], 2) for t, _ in best['onsets']]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
