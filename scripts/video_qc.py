#!/usr/bin/env python3
"""Hard-metric QC for video: shot table (mean luma), scene cuts, audio onsets, cut-vs-beat.
ffmpeg + stdlib only.

    python3 video_qc.py <video>

Covers: per-shot YAVG (0-255), shot durations, scene cuts, audio onsets, and the offset of
every cut to the nearest onset. Does NOT cover composition or taste - those need a human.
"""
import json
import math
import re
import subprocess
import sys


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.stdout + p.stderr


def probe(path):
    return json.loads(run(["ffprobe", "-v", "quiet", "-print_format", "json",
                           "-show_format", "-show_streams", path]))


def scene_cuts(path, thresh=0.30):
    out = run(["ffmpeg", "-hide_banner", "-i", path,
               "-vf", f"select='gt(scene,{thresh})',metadata=print",
               "-an", "-f", "null", "-"])
    return sorted(float(m) for m in re.findall(r"pts_time:([0-9.]+)", out))


def luma_stats(path):
    out = run(["ffmpeg", "-hide_banner", "-i", path,
               "-vf", "signalstats,metadata=print", "-an", "-f", "null", "-"])
    pairs = re.findall(r"pts_time:([0-9.]+).*?YAVG=([0-9.]+)", out, re.S)
    return [(float(t), float(v)) for t, v in pairs]


def audio_onsets(path, k=1.5):
    """RMS envelope + log-energy flux peaks. silencedetect cannot do this: music with a
    sustained pad never goes silent, so it reports nothing."""
    sr, win = 8000, 0.05
    p = subprocess.run(["ffmpeg", "-v", "quiet", "-i", path, "-ac", "1",
                        "-ar", str(sr), "-f", "s16le", "-"], capture_output=True)
    raw = p.stdout[: len(p.stdout) // 2 * 2]
    if not raw:
        return []
    import array
    smp = array.array("h")
    smp.frombytes(raw)
    step = int(sr * win)
    env = []
    for i in range(0, len(smp) - step, step):
        c = smp[i:i + step]
        env.append((sum(v * v for v in c) / len(c)) ** 0.5)
    if len(env) < 4:
        return []
    lg = [math.log(e + 1.0) for e in env]
    d = [lg[i] - lg[i - 1] for i in range(1, len(lg))]
    # median + MAD, never mean + std: one transient inflates the SD and kills every onset
    srt = sorted(d)
    med = srt[len(srt) // 2]
    mad = sorted(abs(x - med) for x in d)[len(d) // 2]
    thr = max(med + k * 1.4826 * mad, med + 0.20)
    out = []
    for i in range(1, len(d) - 1):
        if d[i] > thr and d[i] >= d[i - 1] and d[i] >= d[i + 1]:
            t = (i + 1) * win
            if not out or t - out[-1] > 0.12:
                out.append(round(t, 2))
    return out


def main(path):
    info = probe(path)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    dur = float(info["format"]["duration"])
    cuts, luma = scene_cuts(path), luma_stats(path)
    onsets = audio_onsets(path) if a else []

    bounds = [0.0] + cuts + [dur]
    shots = []
    for i in range(len(bounds) - 1):
        s, e = bounds[i], bounds[i + 1]
        vals = [lv for t, lv in luma if s <= t < e]
        if not vals:
            continue
        y = sum(vals) / len(vals)
        flag = "OK" if 40 <= y <= 160 else ("dark" if y < 40 else "hot")
        shots.append((i + 1, s, e, e - s, y, flag))

    print(f"file      : {path}")
    print(f"video     : {v['width']}x{v['height']} {v.get('avg_frame_rate')} {v['codec_name']}")
    print(f"audio     : {'none' if not a else a['codec_name'] + ' ' + str(a.get('sample_rate'))}")
    print(f"duration  : {dur:.2f}s")
    print(f"\nshots ({len(shots)})  luma 0-255; 40-160 is the usual safe band")
    print(f"{'#':>3} {'in':>6} {'out':>6} {'dur':>5} {'YAVG':>6}  verdict")
    for n, s, e, dd, y, flag in shots:
        print(f"{n:>3} {s:>6.2f} {e:>6.2f} {dd:>5.2f} {y:>6.1f}  {flag}")

    if onsets:
        print(f"\nonsets: {[round(x, 2) for x in onsets]}")
        print(f"{'cut':>6} {'nearest':>8} {'off':>6}  verdict (|off|<=0.25s = on beat)")
        for c in cuts:
            near = min(onsets, key=lambda x: abs(x - c))
            off = c - near
            print(f"{c:>6.2f} {near:>8.2f} {off:>6.2f}  {'on beat' if abs(off) <= 0.25 else 'off beat'}")
    else:
        print("\nno audio - skipping beat check")

    if shots:
        print(f"\nmean shot length: {sum(s[3] for s in shots) / len(shots):.2f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "input.mp4"))
