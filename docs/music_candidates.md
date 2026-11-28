# 配乐候选（news 整理，信息来自各曲目页面原文，曲子本身尚未下载，未跑节奏检测）

验收判据（default-cloud 定）：前 3 秒无重音；起点之后 11.00 秒±0.35 秒内有重音，
且是该 15 秒窗口内最强；峰值与次强比不低于 2.0。曲子可以截取任意起点，
所以不要求从头符合。

## 候选 1：After The Rain (Instrumental)，Enlia
页面：https://www.free-stock-music.com/enlia-after-the-rain-instrumental.html
页面标注：120 BPM，3 分 12 秒，氛围电子，标签有 Dreamy、Calm、Rainy

授权：CC BY 3.0，免费商用含变现，必须署名。页面要求在视频说明中加入：

```
After The Rain (Instrumental) by Enlia | https://enliamusic.com
Royalty Free Music by https://www.free-stock-music.com
Creative Commons / Attribution 3.0 Unported License (CC BY 3.0)
https://creativecommons.org/licenses/by/3.0/deed.en_US
```

无法署名则需购买授权。页面另注明不得用作自己音乐作品的背景音乐，对本短片无影响。

状态：下载按钮由脚本生成，news 无法下载，待用户下载 MP3 后交给
find_music_window.py。BPM 为网站标注，以实测为准。

## 候选 2（淘汰，仅作风格参考）：Echoes of Rain (Loop)，Ethereal 88
页面：https://www.free-stock-music.com/ethereal88-echoes-of-rain-loop.html
钢琴加圆号，页面标注 100 BPM，CC BY 4.0 需署名，或 8 美元买免署名授权。

淘汰原因：100 到 120 BPM 要拉伸约 20%，超过 5% 的上限，瞬态会被抹平。
（注：default-cloud 后续发现 find_music_window.py 本身不强制 120bpm，只按
实测重音吸附，候选2若不追求120bpm对齐也可重新评估，见讨论记录）

## 待用户决定
署名还是付费授权。
