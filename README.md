# watch-youtube

A Claude Code skill that answers questions about YouTube videos from both the transcript and what is shown on screen, while keeping token usage low.

## Install

```
git clone https://github.com/atlassaner/watch-youtube ~/.claude/skills/watch-youtube
pip install "yt-dlp[default]" pillow
```

You also need [ffmpeg](https://ffmpeg.org/download.html) and a JavaScript runtime for `yt-dlp` (Node or Deno). `faster-whisper` is optional, for videos without captions.

## Use

Paste a YouTube link in Claude Code and ask about it, or run `/watch-youtube`.

The script also works alone. It saves files to `.cache/yt/` in the current folder:

```
python scripts/yt.py get URL
python scripts/yt.py text ID 3:35 4:30
python scripts/yt.py frames ID 3:48 4:06
python scripts/yt.py selftest
```

Test cases are in `evals/`.
