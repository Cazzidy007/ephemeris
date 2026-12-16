"""Build ephemeris/data/onthisday.json from Wikipedia.

An event is kept only if Wikipedia says it twice: the day page ("December 16") lists
it, AND an article linked from that entry states the same full date. Entries that
fail are dropped. Importance = number of language editions with an article on it.

Run once or twice a year:  python tools/build_onthisday.py
"""
import json, re, sys, time, urllib.parse, urllib.request
from calendar import month_name
from pathlib import Path

API = "https://en.wikipedia.org/w/api.php"
UA = {"User-Agent": "ephemeris/1.0 (https://github.com/Cazzidy007/ephemeris)"}
OUT = Path(__file__).resolve().parent.parent / "ephemeris" / "data"
PER_DAY = 40


def api(**p):
    p.update(format="json", formatversion="2", maxlag="5")
    body = urllib.parse.urlencode(p).encode()
    for attempt in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(API, body, UA), timeout=60) as r:
                data = json.load(r)
            if "error" not in data:
                return data
            print("  api:", data["error"].get("code"), flush=True)
        except Exception as e:
            print("  retry:", e, flush=True)
        time.sleep(min(60, 3 * 2 ** attempt))
    sys.exit("Wikipedia API kept failing")


def wikitext(titles):
    """Map requested title -> wikitext, following redirects and continuation."""
    out, alias, cont = {}, {t: t for t in titles}, {}
    while True:
        d = api(action="query", prop="revisions", rvprop="content", rvslots="main",
                redirects="1", titles="|".join(titles), **cont)
        for step in ("normalized", "redirects"):
            for r in d["query"].get(step, []):
                for k, v in alias.items():
                    if v == r["from"]:
                        alias[k] = r["to"]
        for p in d["query"]["pages"]:
            if p.get("revisions"):
                out[p["title"]] = p["revisions"][0]["slots"]["main"]["content"]
        if "continue" not in d:
            return {k: (v, out[v]) for k, v in alias.items() if v in out}
        cont = d["continue"]


def sitelinks(titles):
    count, cont = {}, {}
    while True:
        d = api(action="query", prop="langlinks", lllimit="500", titles="|".join(titles), **cont)
        for p in d["query"]["pages"]:
            count[p["title"]] = count.get(p["title"], 0) + len(p.get("langlinks", []))
        if "continue" not in d:
            return count
        cont = d["continue"]


def strip_templates(s):
    while True:
        n = re.sub(r"\{\{[^{}]*\}\}", "", s)
        if n == s:
            return s
        s = n


def clean(s):
    s = re.sub(r"<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r"\{\{(?:circa|c\.)\|?([^{}|]*)[^{}]*\}\}", r"about \1", s, flags=re.I)
    s = re.sub(r"\{\{(?:nowrap|lang\|[a-z-]+|ship\||HMS|USS)\|?([^{}|]*)[^{}]*\}\}", r"\1", s)
    s = strip_templates(s)
    s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"'{2,}|<[^>]+>", "", s).replace("&nbsp;", " ").replace("&ndash;", "-")
    s = re.sub(r"\s*—\s*", ", ", s)
    return re.sub(r"\s+", " ", s).strip()


def day_entries(text):
    part = re.search(r"==\s*Events\s*==(.*?)\n==[^=]", text, re.S)
    for line in (part.group(1) if part else "").splitlines():
        m = re.match(r"\*\s*(?:\{\{[^}]*\}\}\s*)?(?:\[\[)?(?:AD )?(\d{1,4})( BC)?[^–-]{0,40}?(?:\]\])?\s*(?:–|&ndash;|-|—)\s*(.+)", line)
        if not m:
            continue
        raw = re.sub(r"<ref[^>]*/>|<ref.*?</ref>", "", m.group(3))
        links = [l.split("|")[0].split("#")[0].strip() for l in re.findall(r"\[\[([^\]]+)\]\]", raw)]
        links = [l[0].upper() + l[1:] for l in links if l and ":" not in l and not l.isdigit()]
        yield {"y": -int(m.group(1)) if m.group(2) else int(m.group(1)), "t": clean(raw), "links": links[:8]}


def says_date(text, month, day, year):
    y = f"{-year} ?BCE?" if year < 0 else (rf"(?:AD |CE )?{year}")
    mon = month_name[month]
    body = text.replace("&nbsp;", " ").replace("[[", "").replace("]]", "")
    pats = [rf"\b{day} {mon},? {y}\b", rf"\b{mon} {day}(?:st|nd|rd|th)?,? {y}\b"]
    if year > 0:
        pats.append(rf"\|\s*{year}\s*\|\s*0?{month}\s*\|\s*0?{day}\b")
    else:
        pats.append(rf"\|\s*{year}\s*\|\s*0?{month}\s*\|\s*0?{day}\b")
    if any(re.search(p, body) for p in pats):
        return True
    # multi-day events such as "15-16 December 1864" or "December 15 - 16, 1864"
    for a, b in re.findall(rf"(\d{{1,2}}) ?[–-] ?(\d{{1,2}}) {mon},? {y}\b", body) + \
                re.findall(rf"{mon} (\d{{1,2}}) ?[–-] ?(\d{{1,2}}),? {y}\b", body):
        if int(a) <= day <= int(b):
            return True
    return False


def main():
    days = [(m, d) for m in range(1, 13) for d in range(1, [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1] + 1)]
    names = {f"{month_name[m]} {d}": (m, d) for m, d in days}
    pages, keys = {}, list(names)
    for i in range(0, len(keys), 20):
        pages.update({k: v[1] for k, v in wikitext(keys[i:i + 20]).items()})
    entries = {names[k]: list(day_entries(t)) for k, t in pages.items()}
    total = sum(map(len, entries.values()))
    wanted = sorted({l for es in entries.values() for e in es for l in e["links"]})
    print(f"{len(entries)} day pages, {total} events, {len(wanted)} linked articles", flush=True)

    want_dates = {}
    for (m, d), es in entries.items():
        for e in es:
            for l in e["links"]:
                want_dates.setdefault(l, set()).add((m, d, e["y"]))
    confirmed, real, opening = {}, {}, {}
    for i in range(0, len(wanted), 40):
        for k, (title, text) in wikitext(wanted[i:i + 40]).items():
            hits = {x for x in want_dates[k] if says_date(text, *x)}
            if hits:
                confirmed[k], real[k] = hits, title
                # An article about the event gives its date in the infobox or opening lines.
                top = text[:text.find("\n==")] if "\n==" in text else text
                opening[k] = {x for x in hits if says_date(top, *x)}
        if i % 2000 == 0:
            print(f"  articles {i}/{len(wanted)}", flush=True)

    titles = sorted(set(real.values()))
    langs = {}
    for i in range(0, len(titles), 50):
        langs.update(sitelinks(titles[i:i + 50]))

    out, kept = {}, 0
    for (m, d), es in entries.items():
        rows = []
        for e in es:
            ok = [l for l in e["links"] if (m, d, e["y"]) in confirmed.get(l, ())]
            if not ok or len(e["t"]) < 25:
                continue
            # Prefer the article about the event itself: few other dates of ours point at it.
            about = [l for l in ok if (m, d, e["y"]) in opening[l]]
            best = min(about or ok, key=lambda l: (len(want_dates[l]), -langs.get(real[l], 0)))
            rows.append({"y": e["y"], "t": e["t"], "a": real[best], "n": langs.get(real[best], 0), "s": len(want_dates[best]), "l": int(bool(about))})
        rows.sort(key=lambda r: -r["n"] * (1 if r["l"] else .2))
        early = [r for r in rows if r["y"] < 1500]
        late = [r for r in rows if r["y"] >= 1500][:PER_DAY - min(len(early), 15)]
        out[f"{m:02d}-{d:02d}"] = sorted(early[:15] + late, key=lambda r: r["y"])
        kept += len(out[f"{m:02d}-{d:02d}"])
    print(f"confirmed and kept {kept} events, fewest on one day {min(map(len, out.values()))}")
    (OUT / "onthisday.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # Audit the hand-written ancient table the same way.
    rows = [l.split("|") for l in (OUT / "ancient.psv").read_text(encoding="utf-8").splitlines() if l and l[0] != "#"]
    arts = {}
    uniq = sorted({r[4] for r in rows})
    for i in range(0, len(uniq), 20):
        arts.update(wikitext(uniq[i:i + 20]))
    report = []
    for r in rows:
        m, d = map(int, r[0].split("-"))
        y = int(r[1])
        page = pages[f"{month_name[m]} {d}"]
        on_day = any(e["y"] == y for e in entries[(m, d)]) or bool(re.search(rf"\b{abs(y)}\b", page))
        in_art = r[4] in arts and says_date(arts[r[4]][1], m, d, y)
        status = "both" if on_day and in_art else "article" if in_art else "day page" if on_day else "NEITHER"
        if r[4] not in arts:
            status += " (article missing)"
        report.append(f"{status:22} {r[0]} {y:>6}  {r[2]}  {r[4]}")
    season = [l.split("|") for l in (OUT / "ancient_season.psv").read_text(encoding="utf-8").splitlines() if l and l[0] != "#"]
    found = wikitext(sorted({r[4] for r in season})[:50])
    report += [f"MISSING ARTICLE        season  {r[4]}" for r in season if r[4] not in found]
    (OUT.parent.parent / "tools" / "ancient_audit.txt").write_text("\n".join(sorted(report)) + "\n", encoding="utf-8")
    print("\n".join(sorted(report)))


if __name__ == "__main__":
    main()
