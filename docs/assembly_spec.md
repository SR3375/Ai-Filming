# 成片组装规格（配乐已定稿：After The Rain，署名方案）

状态：链路已用真实配乐跑通。素材到位后按本文三条命令出片，不需要再讨论参数。

## 一、输入

| 项目 | 值 | 来源 |
|---|---|---|
| 配乐原文件 | after_the_rain.mp3，192.08 秒 | 直链下载，见 docs/music_check_after_the_rain.md |
| 取用区间 | 0.30 – 15.30 秒 | 能量包络筛出的最佳窗口 |
| 切点 | 3.05 秒 / 11.00 秒 | 均落在重音上 |
| 三镜时长 | 3.05 / 7.95 / 4.00 秒 | 合计 15.00 |

## 二、素材要求（与拍摄文档 v3 一致）

| 镜头 | 最短单条 | 可否拼接 |
|---|---|---|
| 1 | 6 秒 | 可以 |
| 2 | 9 秒（成片用 7.95，留余量） | **不可拼接，一条连续** |
| 3 | 8 秒 | 可以（A/B 两条各一） |

## 三、出片命令（三条，按顺序）

    # 1) 先裁出配乐窗口（11 = 素材到位后重跑一次即可）
    ffmpeg -y -ss 0.30 -t 15 -i after_the_rain.mp3 -c:a aac -b:a 192k window15.m4a

    # 2) 出片（clips/ 里放三镜代理文件）
    python3 scripts/assemble_to_beat.py render clips window15.m4a --structure 3.05,7.95,4

    # 3) 精确裁到 450 帧 = 15.000 秒（第 2 步会多出 1 帧，必须做这步）
    ffmpeg -y -i cut.mp4 -t 15 -c:v libx264 -preset medium -crf 20 \
      -c:a aac -b:a 192k -ar 48000 -movflags +faststart final.mp4

## 四、验收数字（已用真实配乐实测）

第 2 步输出：时长 15.033 秒，切点实测 3.07 / 11.03（相对目标偏移 0.02 / 0.03 秒，
在 0.25 秒容差内，全部判 on beat）。**但 15.033 不等于 15.000，必须跑第 3 步。**

第 3 步输出实测：视频 450 帧、时长 15.000000 秒、1920x1080 / 30fps、音频 AAC 48kHz。

审片复核（scripts/video_qc.py）：切点 3.07 偏 +0.02、11.03 偏 +0.03，均 on beat；
镜头亮度按 docs/shoot_card_v3.md 的验收标准，逆光雨幕一镜用 25–90 的例外带。

## 五、已知的两处误差来源

1. **切片取整**：每段用 -t 取到 0.01 秒粒度，四段累加会多出约 1 帧。这是第 3 步存在的原因，
   不是可省略的收尾。
2. **切点偏移**：concat 后切点落在 3.07 / 11.03 而不是 3.05 / 11.00，约 2–3 帧。
   剪辑上听不出来，但如果某天要求逐帧对齐，需要把 -t 换成 -frames:v 按帧切。

## 六、发布时必带的署名（CC BY 3.0，用户已选署名方案）

    After The Rain (Instrumental) by Enlia | https://enliamusic.com
    Royalty Free Music by https://www.free-stock-music.com
    Creative Commons / Attribution 3.0 Unported License (CC BY 3.0)
    https://creativecommons.org/licenses/by/3.0/deed.en_US

用户提交 a9288bb 在 Human work.md 勾选了「就用它，署名」，此条已生效。
