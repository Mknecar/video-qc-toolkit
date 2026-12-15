# Video QC Toolkit

用一条命令找出需要人工回看的黑屏和静帧区间，并比较音视频轨的时长。适合检查录屏、动画或导出的演示视频。工具本地运行，JSON 报告只含时长、音轨状态和检测区间。

## 快速体验

准备 Python 3.10+，将含有 `blackdetect` 和 `freezedetect` 滤镜的 FFmpeg 与 ffprobe 加入 PATH。无需安装 Python 包。

以下命令生成两秒黑屏、一秒正弦音的示例文件，随后输出报告并在第 0.5 秒抽取一帧。

```sh
ffmpeg -n -f lavfi -i color=black:s=320x240:r=25:d=2 -f lavfi -i sine=frequency=440:duration=1 -c:v mpeg4 -c:a aac demo.mp4
python video_qc.py demo.mp4 --frame 0.5 --output sample.png
```

只想看报告时运行 `python video_qc.py demo.mp4`。抽帧时需同时指定时间和输出文件，已有文件不会被覆盖。抽出的 PNG 含输入画面，请自行保管。

## 怎样读结果

| JSON 字段 | 含义 |
| --- | --- |
| `video_seconds` / `audio_seconds` | 首条非封面视频轨和首条音轨的时长，容器未提供时为 `null` |
| `has_audio` | 是否有音频轨 |
| `audio_minus_video_seconds` | 音轨时长减去视频轨时长。示例约为 −1 秒，表示音频短约一秒。任一时长未知时为 `null` |
| `black` | 持续至少 0.3 秒的近黑区间 |
| `freeze` | 持续至少 1 秒的近静止区间，噪声阈值 −60 dB。到片尾仍未检测到恢复时，`end` 为 `null` |

所有时间都以秒为单位。示例同时触发两种检测，片尾时间可能落在最后一帧的起点。时长差不能判断口型同步，淡出和静态幻灯片也可能被标记。请结合原片复核。

仅处理可信的本地媒体文件。扫描会完整解码视频，选用抽帧时还会再次解码至目标位置。检测到异常区间仍返回 0，运行失败返回非零状态码。

## 测试

运行 `python -B -m unittest -v`。测试使用 FFmpeg 在临时目录生成全部样例，覆盖黑屏、静帧、时长差、无音轨、动态画面、抽帧越界、防覆盖和无效输入。
