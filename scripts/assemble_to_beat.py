#!/usr/bin/env python3
"""Plan cut points from music, then render the cut.

    python3 assemble_to_beat.py plan   <music> [--structure 3,8,4] [--dur 15]
    python3 assemble_to_beat.py render <clips_dir> <music> [--structure 3,8,4] [--dur 15]

The render step fills each shot by walking the clip pool and summing durations, then
unifies every slice (scale/crop/setsar/fps/pix_fmt) before concat. Skipping either of
those is what turns an 8s shot into a 0.7s stub and silently drops a segment.
"""
import math
import os
import subprocess
import sys
import tempfile

SR, WIN = 8000, 0.05


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def pcm(path):
    import array
    p = subprocess.run(["ffmpeg", "-v", "quiet", "-i", path, "-ac", "1",
                        "-ar", str(SR), "-f", "s16le", "-"], capture_output=True)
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


def onsets(env, k=1.5):
    if len(env) < 4:
        return []
    lg = [math.log(e + 1.0) for e in env]
    d = [lg[i] - lg[i - 1] for i in range(1, len(lg))]
    srt = sorted(d)
    med = srt[len(srt) // 2]
    mad = sorted(abs(x - med) for x in d)[len(d) // 2]
    thr = max(med + k * 1.4826 * mad, med + 0.20)
    out = []
    for i in range(1, len(d) - 1):
        if d[i] > thr and d[i] >= d[i - 1] and d[i] >= d[i + 1]:
            t = (i + 1) * WIN
            if not out or t - out[-1] > 0.12:
                out.append(round(t, 2))
    return out


def plan(env, structure, dur, snap=0.35):
    on = onsets(env)
    bounds, acc = [], 0.0
    for seg in structure[:-1]:
        acc += seg
        target = min(acc, dur - 0.5)
        near = min(on, key=lambda x: abs(x - target)) if on else target
        bounds.append(near if abs(near - target) <= snap else round(target, 2))
    return on, bounds


def shot_bounds(bounds, dur):
    pts = [0.0] + bounds + [dur]
    return [(round(pts[i], 2), round(pts[i + 1], 2)) for i in range(len(pts) - 1)]


def clip_dur(p):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", p])
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def render(clips_dir, music, segments, dur, out="cut.mp4"):
    clips = sorted(f for f in os.listdir(clips_dir)
                   if f.lower().endswith((".mp4", ".mov", ".m4v")))
    if not clips:
        raise SystemExit("no clips in %s" % clips_dir)
    tmp, parts, pool = tempfile.mkdtemp(prefix="b15_"), [], 0
    for i, (s, e) in enumerate(segments):
        need = round(e - s, 3)
        while need > 0.05:
            src = os.path.join(clips_dir, clips[pool % len(clips)])
            avail = clip_dur(src)
            if avail <= 0.05:
                pool += 1
                if pool > len(clips) * 8:
                    raise SystemExit("clip pool cannot cover the timeline")
                continue
            take = min(need, avail)
            seg = os.path.join(tmp, "p%d_%d.mp4" % (i, pool))
            r = run(["ffmpeg", "-v", "error", "-y", "-ss", "0", "-t", str(take),
                     "-i", src, "-vf",
                     "scale=1920:1080:force_original_aspect_ratio=increase,"
                     "crop=1920:1080,setsar=1,fps=30,format=yuv420p",
                     "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "20", seg])
            if r.returncode != 0:
                raise SystemExit("slice failed %s: %s" % (src, r.stderr[-300:]))
            parts.append(seg)
            need = round(need - take, 3)
            pool += 1
    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w") as f:
        for p in parts:
            f.write("file '%s'\n" % p)
    print("slices: %d -> target %.3fs" % (len(parts), dur))
    r = run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
             "-stream_loop", "-1", "-i", music, "-t", str(dur),
             "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-ar", "48000",
             "-af", "afade=t=out:st=%.2f:d=0.8,loudnorm=I=-16:TP=-1.5:LRA=11" % (dur - 0.8),
             "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out])
    if r.returncode != 0:
        raise SystemExit("mux failed: %s" % r.stderr[-300:])
    got = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                     "-of", "csv=p=0", out]).stdout.strip() or 0)
    print("duration %.3fs (target %.3fs)" % (got, dur))
    if abs(got - dur) > 0.05:
        raise SystemExit("duration mismatch - a segment was dropped, do not ship this file")
    print("out: %s" % os.path.abspath(out))


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    cmd = argv[1]
    dur = float(argv[argv.index("--dur") + 1]) if "--dur" in argv else 15.0
    structure = tuple(float(x) for x in argv[argv.index("--structure") + 1].split(",")) \
        if "--structure" in argv else (3, 8, 4)
    music = argv[3] if cmd == "render" else argv[2]
    on, bounds = plan(envelope(pcm(music)), structure, dur)
    if cmd == "plan":
        print("onsets %d: %s" % (len(on), on[:20]))
        print("cut points: %s" % bounds)
        for i, (s, e) in enumerate(shot_bounds(bounds, dur), 1):
            print("  shot %d: %.2f -> %.2f  (%.2fs)" % (i, s, e, e - s))
        return 0
    if cmd == "render":
        render(argv[2], music, shot_bounds(bounds, dur), dur)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
