# StillReel

**Turn screenshots into short videos — locally, without a video-generation API.**

A portable agent skill and command-line tool for creators who already have images and want consistent 9:16 videos. Drop in a folder, run once, get one MP4 per unique screenshot and a technical QC report. Normal screenshots stay readable; tall screenshots scroll smoothly from top to bottom.

[中文说明](#中文快速开始) · [Agent skill](SKILL.md)

![Synthetic scroll demo: start, middle, end](examples/preview.png)

## What it does

- **Batch render** PNG, JPEG and WebP files, including nested folders if requested.
- **Intelligent framing**: aspect-ratio-preserving fit or automatic long-image scrolling.
- **Local audio**: optionally loop an authorized soundtrack, adjust gain, and fade in/out.
- **Two themes** and optional custom branding, without a built-in creator watermark.
- **Technical QC**: verifies dimensions, codecs, duration and full decoding; exports first/middle/last frame previews.
- **Safe reruns**: deduplicates identical inputs and reuses validated outputs with a matching name/configuration.

No model API key, cloud upload, or generative-video subscription is needed to render. Running via an AI agent may still consume the agent's own allowance.

## Quick start

Requirements: Python 3.9+, FFmpeg/FFprobe with H.264 encoding support, and Pillow. macOS users can install FFmpeg with Homebrew (`brew install ffmpeg`) if Homebrew is already installed; on Linux or Windows, use the official FFmpeg distribution or your system package manager.

```sh
git clone https://github.com/aipmmolly/stillreel.git
cd stillreel
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/stillreel.py ./screenshots --output ./output --recursive
```

On Windows, activate the virtual environment with `.venv\Scripts\activate` in Command Prompt, and use `python` for the commands.

Add your own authorized soundtrack and brand:

```sh
python scripts/stillreel.py ./screenshots --output ./output \
  --audio ./licensed-audio.mp3 --volume 0.35 --brand "Your Brand" --theme paper
```

Use `--seconds 12` to override the normal automatic duration, or `--font /path/to/font.ttf` if your brand requires a particular writing system. For extremely long screenshots, split the image or increase the duration.

### Try it without any personal screenshots

```sh
python examples/make_demo.py ./demo-input
python scripts/stillreel.py ./demo-input --output ./output --brand "Field Notes"
```

The demonstration generates fictional content only. Output:

```text
output/
├── long-<id>.mp4
├── long-<id>.qc.png
├── short-<id>.mp4
├── short-<id>.qc.png
└── manifest.json
```

## Use as a skill

Copy the repository (or its `SKILL.md`, `scripts/`, and `requirements.txt`) to your agent's skill directory, following that agent's installation convention. The skill instructs the agent to run the local renderer, check its report, and return the videos. Exact installation and desktop-access permissions depend on the host agent.

## Boundaries

StillReel does not scrape screenshots, write posts, generate music, remove private information, or auto-publish. It does not perform semantic editorial review. Check the preview and confirm that screenshot and audio rights allow your intended publication. Silent MP4s are valid output if no licensed audio is supplied. Keep private screenshots and output outside the repository.

## 中文快速开始

StillReel（静帧成片）是一个开源化的通用截图转竖屏视频工具：把你有权使用的截图放在一个文件夹里，就能批量渲染成 1080×1920 的 MP4。普通截图自动适配画面，长截图从上到下平滑滚动；可选配乐、品牌文字以及自动技术质检。整个渲染过程不调用大模型 API。

安装 Python、FFmpeg 后，进入项目目录，执行：

```sh
python3 -m pip install -r requirements.txt
python3 scripts/stillreel.py ./screenshots --output ./output --recursive
```

也可以通过支持 Skill 的 AI 助手运行 `SKILL.md` 中的流程。

注意：音乐必须是自己拥有或取得授权的本地文件；未提供时输出无声视频。技术质检不等于内容审核，发布前仍需确认图片内容、隐私和音乐版权。使用 AI 助手进行调度时，助手本身可能产生额度消耗。

## License

MIT. See [LICENSE](LICENSE).
