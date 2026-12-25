"""Fetch a YouTube video's text and frames while printing as little as possible.

yt.py get URL                 metadata, chapters, transcript path (prints short transcripts)
yt.py text ID START END       transcript between two times
yt.py frames ID T [T ...]     labelled contact sheet(s) at the given times
yt.py frames ID --even N      the same, at N evenly spaced times
"""
import glob, json, os, re, shutil, subprocess, sys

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


def ytdlp(*args):
    cmd = [sys.executable, "-m", "yt_dlp", "--no-playlist", "-q", "--no-warnings"]
    if shutil.which("node"):
        cmd += ["--js-runtimes", "node"]
    r = subprocess.run(cmd + list(args), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit("yt-dlp failed: " + r.stderr.strip()[-600:])
    return r.stdout


def get(url):
    info = json.loads(ytdlp("-J", "--skip-download", url))
    d = os.path.join(ROOT, info["id"])
    os.makedirs(d, exist_ok=True)
    subs, auto = info.get("subtitles") or {}, info.get("automatic_captions") or {}
    lang = info.get("language") or "en"
    match = lambda tracks: next((k for k in tracks if k.split("-")[0] == lang.split("-")[0]), None)
    key, kind = (match(subs), "manual") if match(subs) else (match(auto), "auto")
    print(f"{info['title']} | {info.get('channel')} | {fmt(info['duration'] or 0)} | id {info['id']}")
    print("; ".join(f"{fmt(c['start_time'])} {c['title']}" for c in info.get("chapters") or []) or "no chapters")
    if not key:
        print("NO CAPTIONS in", lang)
        return
    if not glob.glob(d + "/v.*.vtt"):
        ytdlp("--skip-download", "--write-subs", "--write-auto-subs", "--sub-langs", key,
              "--sub-format", "vtt", "-o", d + "/v.%(ext)s", url)
    cs = cues(open(glob.glob(d + "/v.*.vtt")[0], encoding="utf-8").read())
    json.dump(cs, open(d + "/cues.json", "w"))
    text = compact(cs)
    if len(text) <= SHORT:
        text = compact(cs, 0)  # short enough to time every line
    open(d + "/transcript.txt", "w", encoding="utf-8").write(text)
    print(f"{kind} captions ({key}), {len(text)} chars: {d}/transcript.txt")
    if len(text) <= SHORT:
        print(text)


def text(vid, a, b):
    cs = json.load(open(os.path.join(ROOT, vid, "cues.json")))
    print(compact([c for c in cs if sec(a) <= c[0] <= sec(b)], 0))


def ffmpeg():
    found = shutil.which("ffmpeg") or next(iter(glob.glob(os.path.expandvars(
        r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\*FFmpeg*\*\bin\ffmpeg.exe"))), None)
    return found or sys.exit("ffmpeg not found")


def frames(vid, times):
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


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cmd, *args = sys.argv[1:] or ["help"]
    if cmd == "get" and args: get(args[0])
    elif cmd == "text" and len(args) == 3: text(*args)
    elif cmd == "frames" and len(args) > 1: frames(args[0], args[1:])
    elif cmd == "selftest": selftest()
    else: print(__doc__)
