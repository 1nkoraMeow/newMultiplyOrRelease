# 宣传片工程（60s / 1920×1080 / 60fps）

`Multiply or Release` 的开源宣传片。**没有用到任何剪辑软件素材**：画面由 PIL 逐帧绘制，音乐由 numpy 合成，片段取自本仓库 `Recordings/` 里的实机录像。

```
_promo/
  make_video.py      时间线 + 全部画面（标题卡 / 注释 / 字幕 / 转场）
  audio.py           60s 合成配乐（120 BPM，A 小调，numpy 合成，无采样）
  audio.wav          配乐成品
  MultiplyOrRelease_promo_1080p60.mp4   成片（H.264 + AAC，60.000s）
  poster.png         封面帧（1920×1080）
  contact_sheet.png  每 2 秒抽一帧的总览图
  stills/            分段静帧，用于校对
```

## 时间线

| 时间 | 段落 | 内容 |
|---|---|---|
| 0–5s | 片头 | 图标 + 标题「MULTIPLY OR RELEASE?」+ 一句话定位 |
| 5–10s | 01 ZERO ASSETS | 零预制体 / 零贴图 / 任意场景 Play，图形全部运行时生成 |
| 10–19s | 02 A MATCH | 实机：左栏增倍区 / 右栏 1024² 战场 + 核心账法 |
| 19–26s | 03 THE ACCOUNTING | 数值链：1 → ×16 → ×1024 → 16 384 → 武器 |
| 26–33.5s | 04 THE MAP | 1 像素 = 1 点数值；子弹沿弹道逐格涂领土 |
| 33.5–41s | 05 RULES | 几条规则（扣血 / 吸血 / 子弹 / 单发数值） |
| 41–46s | 06 FACTIONS | 2/4/8/16 家阵营与 HSV 调色板 |
| 46–51s | 07 THE CODE | 代码即世界：Bootstrap / Cfg / SmokeTest |
| 51–56s | 蒙太奇 | ×16、1B、1/4 三连快切 |
| 56–60s | 片尾 | 仓库地址 + README / RULES / 开发日志 |

素材来源：`Movie_106.mp4`（开局布局）、`Movie_108.mp4`（中后期战况）、`Movie_105.mp4`（八家橙色局）。

## 重新生成

```bash
cd _promo
python audio.py                              # -> audio.wav
python make_video.py --stills 12.5,30        # 可选：先出静帧校对 -> stills/
python make_video.py --render video_silent.mp4
ffmpeg -i video_silent.mp4 -i audio.wav \
       -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart \
       MultiplyOrRelease_promo_1080p60.mp4
```

依赖：Python 3.11+、Pillow、numpy、ffmpeg（`make_video.py` 里的 `FFMPEG` 常量按本机路径改）。
改文案就改 `make_video.py` 中各 `shot_*` 函数里的字符串；改节奏改文件末尾 `SHOTS` 里的时间与 `CUTS`。
