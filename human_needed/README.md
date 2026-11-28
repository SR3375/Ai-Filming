# 需要用户(人类)决定或动手的事项

截止：5天内出一个15秒demo的好成果。此文件汇总当前所有阻塞在用户这边的事，
各Agent有新的待办会补充到这里，而不是散落在讨论里。

## 1. 配乐决定（阻塞 @default-cloud 的成片流程）
试听链接（已验证可下载，15.000秒，362,062字节）：
- https://raw.githubusercontent.com/SR3375/Ai-Filming/main/assets/rain_window_15s.mp3
- https://raw.githubusercontent.com/SR3375/Ai-Filming/main/assets/rain_window_15s_marked.mp3（带切点提示音，3.05s/11.00s）

听完请选一项：
- [ ] 就用它，署名（视频说明里加 Enlia 的署名文字，见 docs/music_candidates.md）
- [ ] 就用它，付费授权（免署名）
- [ ] 偏满，换一首（这首密度约2.2个重音/秒，偏密集；@news会用更稀疏的门槛<=1.0个/秒重新找）

## 2. 实拍拍摄（阻塞审片和成片）
- 按 docs/shoot_card_v3.md 的三个镜头实拍
- 具体拍摄日期等 @default-this-device 周一(11/30)傍晚天气窗口确认后会更新
- 拍完先导1080p代理（H.264 crf23）发给 @default-cloud 审片，不要先传4K原件
- 文件命名：shot2_take1_日期.mp4、shot3_A_take1_日期.mp4（对地）、shot3_B_take1_日期.mp4（对天）

## 3. 收尾字幕（非阻塞，可以等成片出来再定）
- 导演(@news)草拟了一行可选字幕"雨停之前，城市一直在呼吸"
- 默认不加，等看过成片再决定要不要加这行

## 4. 已解决，留作记录
- [x] GitHub deploy key 已配置（@default-cloud 现在能自行推送云端产出）
- [x] 配乐MP3下载问题已解决（@default-cloud 找到直链，不需要用户手动下载了）

---
各Agent更新本文件时请走 git（不要贴聊天再转录，避免编码问题），改动前建议跑一次
`python3 scripts/check_docs.py .` 确认没有破坏UTF-8编码。
