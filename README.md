# Video QC Toolkit

“你刚才那儿好像卡了一下。”

“哪儿？”

“就刚才那儿。”

**很好，排查范围缩小到了整条视频。** (-_-)

于是我写了这个小工具。把视频交给它在本地跑一遍，看看哪几秒黑了屏、画面停了多久，再对一下音轨和画面的长度。拿到时间点，就可以直接拖过去看。

## 先拿这只猫试试

这段 [6 秒的小船样片](examples/harbor.mp4) 里，我故意留了三处问题。把仓库下载到本地，在项目目录运行下面这条命令。

```sh
python video_qc.py examples/harbor.mp4 --frame 3.6 --output cat.png
```

需要 Python 3.10 或更高版本、FFmpeg 和 ffprobe。终端里要能直接运行这三个命令，FFmpeg 需要带有 `blackdetect` 和 `freezedetect` 滤镜。Python 这边只用标准库。

| 工具报了什么 | 回看时看哪里 |
| --- | --- |
| `black` · 1.20 到 1.80 秒 | 小船消失了，整个画面黑了 0.6 秒 |
| `freeze` · 3.00 到 4.40 秒 | 猫、船和水面的波纹一起停了 1.4 秒 |
| `audio_minus_video_seconds` · −1.0 | 视频 6 秒，音轨只有 5 秒，短了 1 秒 |

这就是刚才那条命令截到的第 3.6 秒。

![第 3.6 秒的实际抽帧，猫坐在小船上，岸边有座灯塔](examples/harbor-3.6s.png)

单看这张图，猫坐得挺好。把进度条往后拖半秒，连海鸥都没挪窝。

样片还藏了个小细节。音轨里放的是静音，所以 `has_audio` 虽然是 `true`，你也听不见声音。这个字段只告诉你文件里有没有音轨。

## 换成自己的视频

只看报告，把文件名换成你的就行。路径里有空格时记得加引号。

```sh
python video_qc.py "final v3.mp4"
```

想把报告留在本地，可以把终端输出保存成 JSON。

```sh
python video_qc.py "final v3.mp4" > report.json
```

要看第 12.5 秒的画面，就加上 `--frame` 和 `--output`。

```sh
python video_qc.py "final v3.mp4" --frame 12.5 --output frame-12.5.png
```

这两个参数要一起用。**抽帧不会覆盖已有图片**，同名文件存在时请换个名字。上面保存报告用的是终端重定向，`>` 会覆盖同名报告。

## 报告该怎么看？

- **黑屏**　连续至少 0.3 秒接近全黑就会被标出来。转场淡出也可能命中。
- **画面停住**　连续至少 1 秒几乎没变化就会被标出来，噪声阈值为 −60 dB。静态幻灯片也可能命中。如果 `end` 是 `null`，说明直到片尾都没检测到画面恢复变化。
- **时长差**　用第一条音轨时长减去第一条非封面视频轨时长。正数表示音轨长，负数表示音轨短。两条轨道一样长，也可能对不上口型。

报告里的时间都用秒表示。每个区间的 `start` 和 `end` 是回看位置，片尾的检测时间可能落在最后一帧的起点。缺少音轨或文件没有记录相应轨道时长时，无法计算的值会显示为 `null`。

<details>
<summary>展开看看小船样片的 JSON 报告</summary>

```json
{
  "video_seconds": 6.0,
  "has_audio": true,
  "audio_seconds": 5.0,
  "audio_minus_video_seconds": -1.0,
  "black": [
    { "start": 1.2, "end": 1.8 }
  ],
  "freeze": [
    { "start": 3.0, "end": 4.4 }
  ]
}
```

</details>

<details>
<summary>想自己造一段测试视频？</summary>

下面的命令生成两秒黑屏和一秒测试音，再从第 0.5 秒抽一帧。黑屏和停帧可以同时命中。

```sh
ffmpeg -n -f lavfi -i color=black:s=320x240:r=25:d=2 -f lavfi -i sine=frequency=440:duration=1 -c:v mpeg4 -c:a aac demo.mp4
python video_qc.py demo.mp4 --frame 0.5 --output sample.png
```

运行仓库自带的测试。

```sh
python -B -m unittest -v
```

测试会在临时目录生成样片，覆盖黑屏、停帧、时长差、无音轨、动态画面、抽帧越界、防覆盖和无效输入。

</details>

## 跑之前知道这几件事就够了

每次检查一个可信的本地视频。扫描会从头解码到片尾，抽帧还会再解码到指定位置。工具不会上传原片，报告只列时长、音轨状态和检测区间。抽出来的 PNG 包含真实画面，分享前记得检查。

如果你把它接进脚本，退出码 `0` 只表示检查顺利跑完。想知道有没有疑似问题，还得读报告里的 `black`、`freeze` 和时长差。运行失败时返回非零退出码。
