"""What happened on this day, with the ancient world first in line."""
from __future__ import annotations

import json
import re
from datetime import date
from functools import lru_cache

from .core import DATA, Item, rows

# Wikipedia day pages list many crashes and shootings. They are rarely what a day is remembered for.
_MINOR = re.compile(r"\b(crash\w*|flight \d|airlines?|shooting|gunman|hijack\w*|football|rugby|baseball|cricket|premier league|"
                    r"episode|album|box office|election of pope|foot ball|club|F\.C\.|FA Cup|stadium|championship|derail\w*)\b", re.I)


@lru_cache(None)
def _wiki() -> dict:
    f = DATA / "onthisday.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def link(article: str) -> str:
    return "https://en.wikipedia.org/wiki/" + article.replace(" ", "_").replace("?", "%3F")


def short(article: str) -> str:
    return re.sub(r"\s*\([^)]*\)$", "", article)


def ancient(d: date) -> list[Item]:
    return [Item("Ancient", r[6] if len(r) > 6 else short(r[4]), r[5], int(r[3]), year=int(r[1]), link=link(r[4]),
                 note="traditional date" if r[2] == "t" else "")
            for r in rows("ancient") if r[0] == f"{d:%m-%d}"]


def season(d: date) -> list[Item]:
    key, out = f"{d:%m-%d}", []
    for r in rows("ancient_season"):
        a, b = r[0], r[1]
        if (a <= key <= b) if a <= b else (key >= a or key <= b):
            out.append(Item("Ancient", r[7] if len(r) > 7 else short(r[4]), r[6], int(r[3]), year=int(r[2]), link=link(r[4]), note=r[5]))
    return out


def years_ago(year: int, now: int) -> int:
    return now - year - (1 if year < 0 else 0)


def year_label(year: int) -> str:
    return "Every year" if year == 0 else f"{-year} BC" if year < 0 else f"AD {year}" if year < 1000 else str(year)


def history(d: date, limit: int = 6) -> list[Item]:
    exact = sorted(ancient(d), key=lambda i: -i.weight)
    picks = exact[:3]
    # One undated ancient event keeps antiquity present. It rotates through those in season.
    around = season(d)
    if around and sum(i.year <= 500 for i in picks) < 2:
        i = around[d.toordinal() % len(around)]
        i.weight = min(i.weight, 45)
        picks.append(i)
    pool = []
    for e in _wiki().get(f"{d:%m-%d}", []):
        # A hole left by a Wikipedia template, such as a missing measurement
        if " ," in e["t"] or "( " in e["t"] or "()" in e["t"]:
            continue
        if any(abs(e["y"]) == abs(p.year) for p in exact):
            continue
        # Above 130 languages the article is a whole country or city, not an event
        reach = (e["n"] if e["n"] <= 130 else 50) * (1 if e.get("l", 1) else .2)
        w = 24 + reach * 0.38
        w += 12 if e["y"] < 500 else 8 if e["y"] < 1500 else 3 if e["y"] < 1800 else 0
        w -= 14 if _MINOR.search(e["t"]) else 0
        w -= 16 if e["y"] >= 2000 else 0
        w -= 0 if e.get("l", 1) else min(12, 2 * (e.get("s", 1) - 1))  # article is about something broader than the event
        w -= max(0, len(e["t"]) - 220) / 12
        # "World War II: Battle of X: The fleet..." keeps only the sentence
        body = re.sub(r"^(?:[^:.]{3,70}: ){1,3}(?=[A-Z])", "", e["t"])
        text = body if body.endswith((".", "!", "?")) else body + "."
        pool.append(Item("History", short(e["a"]), text[0].upper() + text[1:], round(w), year=e["y"], link=link(e["a"])))
    pool.sort(key=lambda i: -i.weight)
    early = [i for i in pool if i.year < 1500][:2]
    rest = [i for i in pool if i not in early]
    chosen = picks + early
    for i in rest:
        if len(chosen) >= limit:
            break
        if i.year >= 1500 and not any(abs(i.year - c.year) < 15 for c in chosen):
            chosen.append(i)
    return sorted(chosen, key=lambda i: i.year)
