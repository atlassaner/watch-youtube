"""Fetch a YouTube video's text and frames while printing as little as possible.

yt.py check                   list missing tools and how to install them
yt.py get URL                 metadata, chapters, transcript path (prints short transcripts)
yt.py text ID START END       transcript between two times
yt.py transcribe ID [MODEL]   make a transcript from the audio (default model: small)
yt.py frames ID T [T ...]     labelled contact sheet(s) at the given times
yt.py frames ID --even N      the same, at N evenly spaced times
"""
import glob, importlib.util, json, os, re, shutil, subprocess, sys

ROOT = os.path.join(".cache", "yt")
SHORT = 4000  # characters; below this, printing costs less than another step
PER_SHEET, COLS, TILE = 15, 3, 480


def sec(s):
    n = 0.0
    for part in str(s).split(":"):
        n = n * 60 + float(part)
    return n


def fmt(t):
    t = int(t)
    return f"{t//3600}:{t%3600//60:02}:{t%60:02}" if t >= 3600 else f"{t//60}:{t%60:02}"


def cues(vtt):
    out, last = [], None
    for block in re.split(r"\n\n+", vtt):
        m = re.search(r"([\d:.]+) --> [\d:.]+[^\n]*\n?([\s\S]*)", block)
        for line in m[2].split("\n") if m else []:
            line = re.sub(r"<[^>]+>", "", line).strip()
            if line and line != last:
                out.append((sec(m[1]), line))
                last = line
    return out


def compact(cs, step=10):
    out, start = [], None
    for t, line in cs:
        if start is None or t - start >= step:
            out.append(f"[{fmt(t)}] {line}")
            start = t
        else:
            out[-1] += " " + line
    return "\n".join(out)


def check():
    pip = f'"{sys.executable}" -m pip install '
    system = {"win32": "winget install -e --id Gyan.FFmpeg", "darwin": "brew install ffmpeg"}.get(
        sys.platform, "sudo apt install ffmpeg (or your distro's package manager)")
    has = lambda m: importlib.util.find_spec(m) is not None
    rows = [("yt-dlp", has("yt_dlp"), pip + '"yt-dlp[default]"', "always"),
            ("Node or Deno", shutil.which("node") or shutil.which("deno"), "https://nodejs.org", "always"),
            ("Pillow", has("PIL"), pip + "pillow", "for frames"),
            ("ffmpeg", ffmpeg(), system, "for frames and transcribing"),
            ("faster-whisper", has("faster_whisper"), pip + "faster-whisper", "only for videos without captions")]
    missing = [f"MISSING {name} ({why}): {how}" for name, ok, how, why in rows if not ok]
    print("\n".join(missing) or "all tools found")


def ytdlp(*args):
    if importlib.util.find_spec("yt_dlp") is None:
        sys.exit("yt-dlp is missing; run: yt.py check")
    cmd = [sys.executable, "-m", "yt_dlp", "--no-playlist", "-q", "--no-warnings"]
    if shutil.which("node"):
        cmd += ["--js-runtimes", "node"]
    r = subprocess.run(cmd + list(args), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit("yt-dlp failed: " + r.stderr.strip()[-600:])
    return r.stdout


def pick(subs, auto, lang):
    """Original language first. Auto tracks without -orig may be machine translations."""
    same = lambda tracks: next((k for k in tracks if lang and k.split("-")[0] == lang.split("-")[0]), None)
    origs = [k for k in auto if k.endswith("-orig")]  # dubbed videos have one per dub
    orig = same(origs) or next(iter(origs), None)
    if same(subs): return same(subs), "manual"
    if orig or same(auto): return orig or same(auto), "auto"
    return next(iter(subs), None), "manual"


def save(d, cs, label):
    text = compact(cs)
    if len(text) <= SHORT:
        text = compact(cs, 0)  # short enough to time every line
    json.dump(cs, open(d + "/cues.json", "w"))
    open(d + "/transcript.txt", "w", encoding="utf-8").write(text)
    print(f"{label}, {len(text)} chars: {d}/transcript.txt")
    if len(text) <= SHORT:
        print(text)


def get(url):
    info = json.loads(ytdlp("-J", "--skip-download", url))
    d = os.path.join(ROOT, info["id"])
    os.makedirs(d, exist_ok=True)
    subs, auto = {k: v for k, v in (info.get("subtitles") or {}).items() if k != "live_chat"}, info.get("automatic_captions") or {}
    key, kind = pick(subs, auto, info.get("language"))
    print(f"{info['title']} | {info.get('channel')} | {fmt(info['duration'] or 0)} | id {info['id']}")
    print("; ".join(f"{fmt(c['start_time'])} {c['title']}" for c in info.get("chapters") or []) or "no chapters")
    if not key:
        print("NO CAPTIONS. To transcribe the audio: yt.py transcribe", info["id"])
        return
    if not glob.glob(d + "/v.*.vtt"):
        ytdlp("--skip-download", "--write-subs", "--write-auto-subs", "--sub-langs", key,
              "--sub-format", "vtt", "-o", d + "/v.%(ext)s", url)
    cs = cues(open(glob.glob(d + "/v.*.vtt")[0], encoding="utf-8").read())
    save(d, cs, f"{kind} captions ({key})")


def text(vid, a, b):
    cs = json.load(open(os.path.join(ROOT, vid, "cues.json")))
    print(compact([c for c in cs if sec(a) <= c[0] <= sec(b)], 0))


def ffmpeg():
    found = shutil.which("ffmpeg") or next(iter(glob.glob(os.path.expandvars(
        r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\*FFmpeg*\*\bin\ffmpeg.exe"))), None)
    return found


def transcribe(vid, model="small"):
    if not ffmpeg() or importlib.util.find_spec("faster_whisper") is None:
        sys.exit("ffmpeg or faster-whisper is missing; run: yt.py check")
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
    import numpy as np
    from faster_whisper import WhisperModel
    d = os.path.join(ROOT, vid)
    if not glob.glob(d + "/audio.*"):
        ytdlp("-f", "ba/b", "-o", d + "/audio.%(ext)s", "https://www.youtube.com/watch?v=" + vid)
    # ffmpeg decodes, because faster-whisper's own decoder breaks with some PyAV versions
    r = subprocess.run([ffmpeg(), "-v", "error", "-i", glob.glob(d + "/audio.*")[0],
                        "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True)
    if r.returncode:
        sys.exit("ffmpeg failed: " + r.stderr.decode(errors="replace")[-400:])
    audio = np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768
    segments, info = WhisperModel(model, device="cpu", compute_type="int8").transcribe(audio)
    cs = [(s.start, s.text.strip()) for s in segments]
    if not cs:
        sys.exit("no speech found")
    save(d, cs, f"whisper {model} transcript ({info.language}, {info.language_probability:.0%} sure)")


def frames(vid, times):
    if not ffmpeg() or importlib.util.find_spec("PIL") is None:
        sys.exit("ffmpeg or Pillow is missing; run: yt.py check")
    from PIL import Image, ImageDraw, ImageFont
    d = os.path.join(ROOT, vid)
    if not glob.glob(d + "/video.*"):
        ytdlp("-f", "bv*[height<=720]", "-o", d + "/video.%(ext)s", "https://www.youtube.com/watch?v=" + vid)
    video = glob.glob(d + "/video.*")[0]
    if times[0] == "--even":
        r = subprocess.run([ffmpeg(), "-i", video], capture_output=True, text=True, errors="replace")
        dur = sec(re.search(r"Duration: ([\d:.]+)", r.stderr)[1])
        n = int(times[1])
        times = [(i + 0.5) * dur / n for i in range(n)]
    else:
        times = [sec(t) for t in times]
    tiles = []
    for t in times:
        png = f"{d}/{t:.1f}.png"
        subprocess.run([ffmpeg(), "-v", "error", "-ss", str(t), "-i", video, "-frames:v", "1", "-y", png])
        if not os.path.exists(png):
            print("no frame at", fmt(t))
            continue
        im = Image.open(png).convert("RGB")
        im = im.resize((TILE, im.height * TILE // im.width), Image.LANCZOS)
        draw = ImageDraw.Draw(im)
        draw.rectangle((0, 0, 70, 22), fill="black")
        draw.text((4, 1), fmt(t), fill="yellow", font=ImageFont.load_default(16))
        tiles.append(im)
    for n in range(0, len(tiles), PER_SHEET):
        part = tiles[n:n + PER_SHEET]
        h, cols = part[0].height, min(COLS, len(part))
        sheet = Image.new("RGB", (cols * TILE, -(-len(part) // cols) * h))
        for i, im in enumerate(part):
            sheet.paste(im, (i % cols * TILE, i // cols * h))
        path = f"{d}/sheet_{int(times[n])}_{len(part)}.jpg"
        sheet.save(path, quality=85)
        print(os.path.abspath(path))


def selftest():
    v = "WEBVTT\n\n00:00:01.000 --> 00:00:02.000\nhi\n\n00:00:02.000 --> 00:00:03.000\n \nhi\n<c>there</c>\n\n01:00:05.000 --> 01:00:06.000\nend"
    assert cues(v) == [(1.0, "hi"), (2.0, "there"), (3605.0, "end")]
    assert compact(cues(v)) == "[0:01] hi there\n[1:00:05] end"
    assert compact(cues(v), 0).startswith("[0:01] hi\n[0:02] there")
    assert pick({"en": 1}, {"es-orig": 1, "en": 1}, "es") == ("es-orig", "auto")  # not the translation
    assert pick({}, {"ar-orig": 1, "en-orig": 1}, "en-US") == ("en-orig", "auto")  # not a dub
    assert pick({"fr": 1}, {}, None) == ("fr", "manual")
    assert pick({}, {}, None)[0] is None


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cmd, *args = sys.argv[1:] or ["help"]
    if cmd == "get" and args: get(args[0])
    elif cmd == "check": check()
    elif cmd == "transcribe" and args: transcribe(*args[:2])
    elif cmd == "text" and len(args) == 3: text(*args)
    elif cmd == "frames" and len(args) > 1: frames(args[0], args[1:])
    elif cmd == "selftest": selftest()
    else: print(__doc__)
