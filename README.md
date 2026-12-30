# StillReel

**把截图批量做成竖屏短视频。** StillReel 的名字来自 Still（静态图片）和 Reel（短视频）。给它一张图或一个文件夹，就能在本机生成 1080 × 1920 的 MP4。渲染使用 FFmpeg 和 Pillow，无需视频生成 API。

![长截图滚动示例，依次展示视频的开头、中间和结尾](stillreel/examples/preview.png)

## 它能做什么

- 普通截图等比适配竖屏画面，长截图从顶部向下滚动。
- 批量处理 PNG、JPG、JPEG 和 WebP，跳过内容相同的图片。
- 支持深色或纸面主题、可选的品牌文字，以及自备的本地配乐。
- 为每条视频生成三帧预览和批次质检报告，方便检查画面和排查渲染失败。

## 快速开始

需要 Python 3.9+，以及 PATH 上的 `ffmpeg` 和 `ffprobe`。FFmpeg 需支持 `libx264` 编码，添加音频时还需支持 AAC。macOS 可以用 Homebrew 安装 FFmpeg（`brew install ffmpeg`）。

克隆后进入内层 `stillreel` 目录，安装依赖并运行内置示例。

```sh
git clone https://github.com/aipmmolly/stillreel.git
cd stillreel/stillreel
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python examples/make_demo.py ./demo-input
python scripts/stillreel.py ./demo-input --output ./demo-output
```

Windows 的命令提示符可用 `.venv\Scripts\activate.bat` 激活环境，创建环境时可用 `python -m venv .venv`。

## 使用自己的素材

把下面的路径换成你自己的图片和输出位置。输入也可以是单张图片。加上 `--recursive` 会扫描子文件夹。

```sh
python scripts/stillreel.py "/path/to/screenshots" --output "/path/to/videos" --recursive
```

如果希望使用纸面主题、品牌名和已获授权的本地配乐，可以这样运行。

```sh
python scripts/stillreel.py "/path/to/screenshots" --output "/path/to/videos" \
  --theme paper --brand "My Studio" --audio "/path/to/my-audio.mp3" --volume 0.35
```

默认自动计算时长，也可用 `--seconds 12` 指定。品牌名需要特定字体时，可用 `--font` 指向支持相应字符的字体文件。未传入 `--audio` 时，视频为静音。

## 查看输出

| 文件 | 用途 |
| --- | --- |
| `*.mp4` | 1080 × 1920、24 fps 的 H.264 竖屏视频 |
| `*.qc.png` | 开头、中间和结尾的三帧预览 |
| `manifest.json` | 每张图的处理状态、输出信息或失败原因 |

技术质检会检查视频规格和解码。发布前可用三帧预览检查文字是否清楚、截图是否需要脱敏。

## Agent Skill 与许可

支持 Skill 的助手可以按宿主的安装方式载入项目的 [SKILL.md](stillreel/SKILL.md) 和同目录脚本，调用本地渲染器。更多用法见 [内层项目文档](stillreel/README.md)。

项目采用 [MIT 许可证](stillreel/LICENSE)。
