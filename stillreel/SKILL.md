---
name: stillreel
description: Turn authorized screenshots or other still images into vertical MP4 short videos locally. Batch folders of PNG, JPG, JPEG and WebP; fit regular images, scroll tall screenshots, optionally add a licensed local audio track and brand, and produce automated technical QC previews. Use when a user asks to convert screenshots to shorts, reels, or vertical social videos without generative-video APIs.
---

# StillReel

Use the deterministic renderer in `scripts/stillreel.py`. Do not generate a new visual from a screenshot, change its text, or call paid model APIs for rendering.

## Inputs

- One authorized image or a directory containing authorized images.
- Explicit output directory. Do not modify the input directory.
- Optional: local audio file that the user owns or has rights to use, theme (`ink` or `paper`), brand text, brand font, seconds.
- Do not invent a brand, download commercial music, or expose private information. If no authorized audio is supplied, produce silent video and state that fact.

## Run

1. Check Python 3.9+, Pillow 10.1+, FFmpeg and FFprobe (including libx264 and AAC). If missing, explain the dependency and obtain permission before installing anything.
2. Set the script path relative to this skill directory. For example, from the repository root:

   ```sh
   python3 -m pip install -r requirements.txt
   python3 scripts/stillreel.py "/path/to/screenshots" --output "/path/to/videos" --recursive
   ```

   With explicitly authorized local audio and branding:

   ```sh
   python3 scripts/stillreel.py "/path/to/screenshots" --output "/path/to/videos" --audio "/path/to/licensed-audio.mp3" --brand "Your Brand"
   ```

   Keep the default automatic duration unless a user requests a duration. Very long images may need splitting or longer duration for readability. Do not silently cut content.

3. Read `manifest.json` from the output directory. Check every entry has status rendered, skipped, or duplicate. A nonzero exit code or failed entry means the batch is incomplete: report the issue and retry only if safe.
4. Return the generated MP4s and their three-frame QC PNGs. Explain that technical QC is not a guarantee of editorial accuracy, privacy, or readability. Do not publish or mark as published automatically.

## Output

- One 1080×1920, 24fps H.264 MP4 per unique screenshot.
- Automatic scrolling for long images; fit-to-frame for regular images.
- Optional AAC soundtrack with gain and fades.
- A three-frame QC contact sheet and a batch manifest. Successful clips undergo full decode validation.
- Local-only processing, no AI API keys. The host agent may independently incur its own usage charges.
