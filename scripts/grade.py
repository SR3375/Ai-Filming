#!/usr/bin/env python3
"""基础调色: 只做三件事 —— 白平衡（灰世界增益，限制 ±15%）、曝光校正（gamma）、克制锐化。
不做黑白点硬拉伸（会把平坦画面压扁），不做曲线大改，Pixel 6 没有 Log。

用法: python3 grade.py <clip> [out.mp4]
"""
import subprocess
import sys

W, H = 64, 36


def sample(path, fps=1):
    """抽若干帧缩到 64x36 rgb24，直接算通道均值，比解析 signalstats 稳。"""
    p = subprocess.run(["ffmpeg", "-v", "quiet", "-i", path, "-vf",
                        f"fps={fps},scale={W}:{H}", "-pix_fmt", "rgb24",
                        "-f", "rawvideo", "-"], capture_output=True)
    raw = p.stdout
    n = W * H * 3
    frames = len(raw) // n
    if frames == 0:
        return None
    sr = sg = sb = 0
    hi = lo = 0
    for i in range(frames):
        chunk = raw[i * n:(i + 1) * n]
        sr += sum(chunk[0::3])
        sg += sum(chunk[1::3])
        sb += sum(chunk[2::3])
        px = 0
        while px < n:
            r0, g0, b0 = chunk[px], chunk[px + 1], chunk[px + 2]
            if r0 > 240 or g0 > 240 or b0 > 240:
                hi += 1
            if r0 < 16 and g0 < 16 and b0 < 16:
                lo += 1
            px += 3
    cnt = W * H * frames
    r, g, b = sr / cnt, sg / cnt, sb / cnt
    luma = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return {"r": r, "g": g, "b": b, "luma": luma, "frames": frames,
            "hi": hi / cnt, "lo": lo / cnt}


def build_filter(s, target=105.0):
    r, g, b = s["r"], s["g"], s["b"]
    # 灰世界: 各通道增益拉到同一均值，限制 ±15%，防止偏色素材被拉成怪色
    base = (r + g + b) / 3.0
    gains = {k: max(0.85, min(1.15, base / max(v, 1.0))) for k, v in (("r", r), ("g", g), ("b", b))}
    m = max(gains.values())
    gains = {k: v / m for k, v in gains.items()}

    # 曝光: gamma 把平均亮度拉到目标带，限制在 0.80–1.80
    cur = s["luma"] / max(max(gains.values()), 1e-6)
    lum_after_wb = 0.2126 * r * gains["r"] + 0.7152 * g * gains["g"] + 0.0722 * b * gains["b"]
    import math
    if lum_after_wb <= 1 or target <= 1:
        gamma = 1.0
    else:
        gamma = math.log(max(lum_after_wb, 1) / 255.0) / math.log(target / 255.0)
        gamma = max(0.80, min(1.80, gamma))
    cc = (f"colorchannelmixer=rr={gains['r']:.3f}:gg={gains['g']:.3f}:bb={gains['b']:.3f}")
    # 保细节护栏: 已有过曝像素超过 2% 就不提亮（gamma 卡在 1.0），
    # 超过 10% 直接判素材过曝、不要靠调色救。
    if s.get("hi", 0) > 0.02:
        gamma = min(gamma, 1.0)
    return f"{cc},eq=gamma={gamma:.3f},unsharp=5:5:0.4:5:5:0.0", gains, gamma


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    src = argv[1]
    out = argv[2] if len(argv) > 2 else src.rsplit(".", 1)[0] + "_graded.mp4"
    before = sample(src)
    if not before:
        print("抽帧失败")
        return 1
    f, gains, gamma = build_filter(before)
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf", f + ",format=yuv420p",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                        "-an", out], capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-500:])
        return 1
    after = sample(out)
    print(f"{'':<8}{'前':>9}{'后':>9}{'目标':>9}")
    print(f"{'亮度':<8}{before['luma']:>9.1f}{after['luma']:>9.1f}{105.0:>9.1f}")
    for k, name in (("r", "R"), ("g", "G"), ("b", "B")):
        print(f"{name:<8}{before[k]:>9.1f}{after[k]:>9.1f}")
    print(f"{'过曝%':<8}{before['hi']*100:>9.1f}{after['hi']*100:>9.1f}")
    print(f"{'死黑%':<8}{before['lo']*100:>9.1f}{after['lo']*100:>9.1f}")
    if before["hi"] > 0.10:
        print("\n判定: 素材过曝像素超过 10%，调色救不回来 —— 判补拍。")
    elif before["lo"] > 0.10 and before["luma"] < 25:
        print("\n判定: 素材死黑过多、平均亮度极低 —— 判补拍，强行提亮只会出噪点。")
    print(f"\n增益 R={gains['r']:.3f} G={gains['g']:.3f} B={gains['b']:.3f}  gamma={gamma:.3f}")
    print(f"滤镜: {f}")
    print(f"输出: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
