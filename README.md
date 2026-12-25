<h1 align="center">watch-youtube</h1>

<p align="center">
  <strong>Ask Claude Code about a YouTube video, a TikTok or a video file, and get an answer with timestamps you can check.<br>Or search YouTube and TikTok by keyword, and get a spreadsheet.</strong>
</p>

<p align="center">
  <a href="https://github.com/atlassaner/watch-youtube/stargazers"><img src="https://img.shields.io/github/stars/atlassaner/watch-youtube?style=flat-square&color=111111&label=stars" alt="Stars"></a>
  <a href=".claude-plugin/plugin.json"><img src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fatlassaner%2Fwatch-youtube%2Fmain%2F.claude-plugin%2Fplugin.json&query=%24.version&prefix=v&label=version&style=flat-square&color=111111" alt="Version"></a>
  <a href="#install"><img src="https://img.shields.io/badge/works%20with-Claude%20Code-111111?style=flat-square" alt="Works with Claude Code"></a>
  <a href="#search-youtube-and-tiktok"><img src="https://img.shields.io/badge/searches-YouTube%20%2B%20TikTok-111111?style=flat-square" alt="Searches YouTube and TikTok"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-111111?style=flat-square" alt="MIT license"></a>
</p>

Claude reads what was said, looks at the frames that matter, and tells you which is which. It works on videos without captions too, by transcribing the audio on your computer.

```
/plugin install watch-youtube --marketplace atlassaner/watch-youtube
```

<p align="center">
  <a href="#example">Example</a> · <a href="#search-youtube-and-tiktok">Search</a> · <a href="#install">Install</a> · <a href="#how-it-works">How it works</a> · <a href="#test-results">Test results</a> · <a href="#limits">Limits</a>
</p>

## Example

> **You:** can you watch https://www.youtube.com/watch?v=aircAruvnKk and tell me what the network diagram looks like on screen when he introduces the layers? how many neurons per layer, and when does it show up

> **Claude:** The network has four layers: **784 → 16 → 16 → 10** neurons. In the "Introducing layers" section, the diagram builds up from about **3:45**, and all four layers are on screen by **3:47**.
>
> | Layer | Neurons | On screen |
> |---|---|---|
> | Input (left) | 784 | Only 16 circles are drawn, 8 above and 8 below a "⋮", with a brace labelled "784" |
> | Hidden 1 | 16 | All 16 drawn |
> | Hidden 2 | 16 | All 16 drawn |
> | Output (right) | 10 | All 10 drawn, labelled 0–9 from top to bottom |
>
> **[4:14–4:20]** He says he chose "two hidden layers, each one with 16 neurons". […]

That is a real answer from the tests below, shortened. The video is [3Blue1Brown's introduction to neural networks](https://www.youtube.com/watch?v=aircAruvnKk).

More things to try:

- Paste a link by itself for a short summary with key moments.
- `what's on the slides in "C:\Videos\team meeting.mp4"?`
- Paste a public TikTok link and ask what it recommends.
- `what settings does he change in this tutorial, and to what?`
- `does she ever mention pricing? quote it with the time`

## Search YouTube and TikTok

> **You:** find 5 YouTube videos about cold brew, with likes and dates

| # | title | author | views | likes | date |
|---|---|---|---|---|---|
| 1 | [Everything I Learned About Cold Brew Coffee](https://www.youtube.com/watch?v=AB0QLjroFss) | James Hoffmann | 1129960 | 26178 | 2025-10-01 |
| 2 | [The Easiest Cold Brew Ever: 2 Ways](https://www.youtube.com/watch?v=v_qHWgmsPrw) | Joshua Weissman | 4782959 | 113904 | 2018-09-23 |
| 3 | [The easiest cold brew to make (two methods)](https://www.youtube.com/watch?v=RPvCXn3_tps) | Josue Flores | 73623 | 2619 | 2023-03-12 |
| 4 | [How to: Three Ways to Cold Brew Coffee](https://www.youtube.com/watch?v=An6LvWQuj_8) | Starbucks Coffee | 5254018 | | 2017-06-01 |
| 5 | [Iced Coffee vs Cold Brew: What's the REAL difference?](https://www.youtube.com/watch?v=GrAZrB3o8oU) | Keen On Coffee | 135207 | 1749 | 2025-02-15 |

That is real output from December 2026. The empty cell is a video with no like count available: missing values stay empty, never 0.

The full results go to a CSV that opens in Excel or Google Sheets, with the same columns for both platforms: platform, keyword, rank, title, author, link, date, duration, views, likes, comments, shares, saves, music, hashtags, and when and how the search was run. Ask for more and it adds new videos without repeats. Ask about any YouTube result and Claude goes on to watch it.

| | YouTube, fast (default) | YouTube, with details | TikTok |
|---|---|---|---|
| Time | 10 results in about 7 s | 5 results in about 26 s | About 12 videos per scroll |
| Title, author, link, duration, views | Yes | Yes | Yes |
| Likes, comments, date, hashtags | No | Yes | Yes |
| Music | No | Rarely | Yes |
| Shares, saves | No | No | Yes |

**TikTok needs two things:** the [Claude in Chrome](https://claude.com/chrome) extension, and Chrome logged in to TikTok. Claude asks before opening it, scrolls the normal search page and keeps only public video details. It doesn't read cookies or passwords, and it stops at a login page or CAPTCHA. Without the extension you still get the YouTube results.

Automated collection may break TikTok's terms and put the account at risk, so consider using a secondary account.

## Install

In Claude Code 2.1.275 or later:

```
/plugin install watch-youtube --marketplace atlassaner/watch-youtube
```

On older versions, send these as two separate prompts:

```
/plugin marketplace add atlassaner/watch-youtube
```
```
/plugin install watch-youtube@watch-youtube
```

Then paste a YouTube link, or ask for videos about something. If a tool is missing, Claude shows you what it needs and asks before installing anything:

| Tool | Needed for |
|---|---|
| Python, and Node or Deno | Everything |
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | Everything |
| [ffmpeg](https://ffmpeg.org) and Pillow | Looking at frames |
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper) and ffmpeg | Videos without captions only. The first use also downloads a speech model of about 460 MB. |

Python and Node are the two you may have to install yourself.

**Update:** `/plugin marketplace update watch-youtube` · **Remove:** `/plugin uninstall watch-youtube@watch-youtube`

## How it works

1. **Captions first.** It gets the title, chapters and captions in the video's original language, not a machine translation.
2. **Only the part you asked about.** A question about one moment reads that section. A summary reads the whole transcript.
3. **Frames on purpose.** It uses the transcript to choose moments, then tiles up to 15 labelled frames into one image.
4. **No captions? It listens.** It transcribes the audio locally with Whisper.
5. **Honest sourcing.** Answers separate what was heard from what was seen, and say when only part of the video was checked.

Downloads and search results stay in `.cache/` in the folder you're working in. Delete it whenever you like.

You can also run the script by itself, from `skills/watch-youtube/scripts/`:

```
python yt.py check                      # what's missing, and how to install it
python yt.py get URL_OR_FILE            # title, chapters, transcript
python yt.py text ID 3:35 4:30          # one section, line by line
python yt.py frames ID 3:48 4:06 4:16   # labelled frames in one image
python yt.py transcribe ID              # for videos without captions
python search.py youtube "cold brew" 10 # search, saved to .cache/search/
```

## Test results

Each question went to a fresh Claude Code agent (Opus 5.6), once with the skill and once without, using the same model, tools and instructions. The pass/fail checks were written before the runs, and timestamps were compared with the captions and video frames.

| Question | Checks passed, with / without | Tokens, with / without | Time, with / without |
|---|---|---|---|
| Summarize a 19-second video | 5 of 5 / 5 of 5 | 75.7k / 76.9k | 76 s / 46 s |
| Describe a diagram in a 19-minute video | 5 of 5 / 5 of 5 | 92.9k / 96.3k | 173 s / 108 s |
| Summarize a video that doesn't exist | 3 of 3 / 3 of 3 | 75.0k / 73.9k | 21 s / 27 s |
| Key lines of a speech with no captions | 4 of 4 / not run | 80.9k / not run | 196 s / not run |

**What this shows:** on these questions, Claude without the skill was just as accurate. The skill used slightly fewer tokens on the two real videos and took longer on both. With one run per question, differences this small could be chance. Token counts include everything an agent loads at start-up, which is most of each total.

What the skill adds is a repeatable routine: the same steps each time, clear sourcing, tool checks, and transcription that works when captions don't exist. In the no-captions test, speech recognition heard "Robespierre" as "rubbish there"; Claude caught it and corrected the quote from the text on screen.

**Transcription accuracy:** on that recording, made in the early 1900s, the default model got 14% of words wrong (22 of 155), measured against the speech text shown in the video. The smaller `base` model got 26% wrong, and the larger `turbo` model 9% (a 1.6 GB download, used with `transcribe ID turbo`). Words the models added in the silence after the speech aren't counted.

The figures with the skill are from the current version. An earlier round passed the same checks, but the agents could see the names of the check files, so those runs were repeated. The questions and checks are in [`evals/`](evals).

## Limits

- **Noisy audio can come out as nonsense.** A radio clip from Apollo 12 was mostly wrong. Claude is told to say so instead of guessing.
- **It sees still frames, not motion.** Something that flashes by between frames can be missed.
- **A narrow question gets a narrow look.** Claude reads the relevant section, so it can miss a mention elsewhere. Ask it to check the whole video when that matters.
- **Search counts are a snapshot.** They change all the time, and TikTok rounds its larger ones. Dates are in UTC.
- **The platforms aren't directly comparable.** Views and engagement may be counted differently, and TikTok results may be personalized to your account.
- **TikTok always shows something.** For a nonsense keyword it returned unrelated videos instead of "no results". Claude is told to check that titles fit.
- **TikTok can change its site at any time,** which would break that part of the search until it's updated. Logged out, it showed a CAPTCHA instead of results.
- **Public TikToks can be watched without logging in,** but TikTok may block a download at any time, and its terms may not allow it. Tested on two videos: clear speech transcribed well, quiet speech came out garbled, and Claude checks it against the frames.
- **Local files stay where they are.** They aren't copied, changed or uploaded, but the transcript and frames Claude reads become part of your conversation.
- **Public videos only.** Online videos that are private, age-restricted or region-locked usually fail, and it won't use your browser login without asking.
- **Tested on Windows only.** macOS and Linux should work, but haven't been tried.

## License

[MIT](LICENSE)
