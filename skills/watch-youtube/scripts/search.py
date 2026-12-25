"""Search YouTube and TikTok by keyword into one spreadsheet, printing only a short table.

search.py youtube KEYWORD N [FILE.csv] [--details]   --details adds likes, comments, exact date (slower)
search.py tiktok SAVED.json N [FILE.csv]             import what tiktok.js saved, N per keyword

Pass the FILE.csv from an earlier search to add to it: more results, or the other platform. Repeats are skipped.
"""
import csv, json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from yt import ytdlp

FIELDS = ["platform", "keyword", "rank", "title", "author", "link", "published", "duration_seconds", "views", "likes",
          "comments", "shares", "saves", "music", "hashtags", "searched_at", "method"]


def day(ts, form="%Y-%m-%d"):
    return datetime.fromtimestamp(int(ts), timezone.utc).strftime(form) if ts else None


def cell(v):
    """Missing stays empty, a real 0 stays 0, and titles can't run as spreadsheet formulas."""
    if v is None:
        return ""
    v = re.sub(r"\s+", " ", str(v)).strip()
    return "'" + v if v[:1] in tuple("=+-@") else v


def merge(old, found, platform, keyword, n, method):
    links = {r["link"] for r in old if r["keyword"] == keyword}
    rank = sum(r["platform"] == platform and r["keyword"] == keyword for r in old)
    new = []
    for f in found:
        if len(new) < n and f["link"] not in links:
            links.add(f["link"])
            row = {**f, "platform": platform, "keyword": keyword, "rank": rank + len(new) + 1, "method": method,
                   "searched_at": day(f.get("seen") or time.time(), "%Y-%m-%d %H:%M UTC")}
            new.append({k: cell(row.get(k)) for k in FIELDS})
    return new


def details(row):
    try:
        v = json.loads(ytdlp("-J", "--skip-download", row["link"]))
    except SystemExit:
        return False
    tags = re.findall(r"(?<!\S)#\w+", f"{v.get('title')} {v.get('description')}")
    music = " - ".join(x for x in (v.get("track"), v.get("artist")) if x)
    row.update({k: cell(x) for k, x in {
        "published": day(v.get("timestamp")), "views": v.get("view_count"), "likes": v.get("like_count"),
        "comments": v.get("comment_count"), "music": music, "hashtags": " ".join(dict.fromkeys(tags))}.items()})
    return True


def youtube(old, keyword, n, full):
    have = sum(r["platform"] == "YouTube" and r["keyword"] == keyword for r in old)
    entries = json.loads(ytdlp("--flat-playlist", "-J", f"ytsearch{have + n + 5}:{keyword}"))["entries"]
    new = merge(old, [{"title": e.get("title"), "author": e.get("channel"), "link": e["url"], "views": e.get("view_count"),
                       "duration_seconds": e.get("duration") and int(e["duration"])} for e in entries],
                "YouTube", keyword, n, "yt-dlp search" + (" + details" if full else ""))
    if full:
        with ThreadPoolExecutor(4) as pool:
            failed = list(pool.map(details, new)).count(False)
        if failed:
            print(f"no details for {failed} video(s); those fields are empty")
    return new


def tiktok(old, path, n):
    new = []
    for keyword, videos in json.load(open(path, encoding="utf-8")).items():
        for v in videos:
            v.update(published=day(v.get("published")), duration_seconds=v.get("duration"),
                     hashtags=" ".join("#" + t for t in v.get("hashtags") or []))
        added = merge(old, videos, "TikTok", keyword, n, "tiktok.com in logged-in browser")
        print(f"{keyword}: {len(added)} new")
        new += added
    return new


def save(path, old, new):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:  # the BOM makes Excel read accents and emoji
        out = csv.DictWriter(f, FIELDS)
        out.writeheader()
        out.writerows(old + new)
    print("| # | title | author | views | likes | date | link |\n|---|---|---|---|---|---|---|")
    for r in new[:10]:
        title = r["title"][:57] + "..." if len(r["title"]) > 60 else r["title"]
        row = [r["rank"], title, r["author"], r["views"], r["likes"], r["published"], r["link"]]
        print("|", " | ".join(c.replace("|", "/") for c in row), "|")
    print(f"{len(new)} new from {new[0]['platform']}, {len(old + new)} in total: {os.path.abspath(path)}")


def main(args):
    full = "--details" in args
    source, what, n, *rest = [a for a in args if a != "--details"]
    path = rest[0] if rest else os.path.join(".cache", "search", time.strftime("%Y%m%d-%H%M%S") + ".csv")
    old = list(csv.DictReader(open(path, encoding="utf-8-sig", newline=""))) if os.path.exists(path) else []
    new = youtube(old, what, int(n), full) if source == "youtube" else tiktok(old, what, int(n))
    if new:
        save(path, old, new)
    else:
        print("no new results")
    if source == "tiktok" and re.fullmatch(r"tiktok-search-\d+( \(\d+\))?\.json", os.path.basename(what)):
        os.remove(what)  # our own temporary download, already in the spreadsheet


def selftest():
    assert merge([{"link": "a", "keyword": "x", "platform": "TikTok"}], [{"link": "a"}], "TikTok", "k", 1, "m")[0]["rank"] == "1"
    old = merge([], [{"link": "a", "title": "=1+1", "likes": 0}, {"link": "a"}, {"link": "b", "views": None}], "TikTok", "k", 5, "m")
    assert [r["link"] for r in old] == ["a", "b"]
    assert (old[0]["title"], old[0]["likes"], old[1]["views"]) == ("'=1+1", "0", "")
    more = merge(old, [{"link": "b"}, {"link": "c"}, {"link": "d"}], "TikTok", "k", 1, "m")
    assert [(r["link"], r["rank"]) for r in more] == [("c", "3")]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["selftest"]:
        selftest()
    elif len(sys.argv) > 3 and sys.argv[1] in ("youtube", "tiktok"):
        main(sys.argv[1:])
    else:
        print(__doc__)
