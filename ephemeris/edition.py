"""Gathers one day's edition and ranks it."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from functools import lru_cache

from . import antiquity, culture, faith, history, sky
from .calendars import (COPTIC_MONTHS, MISRI_MONTHS, PERSIAN_MONTHS, attic, babylonian, coptic, hebrew,
                        hebrew_month_name, julian, misri, persian, roman_day)
from .core import Item, Place, listing, ordinal

DAY = timedelta(days=1)


def day_month(d: date) -> str:
    return f"{d.day} {d:%B}"


@dataclass
class Edition:
    day: date
    place: Place
    moon: sky.Moon
    lead: Item
    calendars: list[tuple[str, str, bool]]
    sky: list[Item]
    sky_lines: list[str]
    faith: list[Item]
    culture: list[Item]
    antiquity: list[Item]
    ruler: str
    history: list[Item]
    ahead: list[tuple[date, Item]]

    @property
    def moon_line(self) -> str:
        m = self.moon
        lit = f"{m.lit:.0%} lit"
        nxt, when = m.upcoming[0]
        away = (when.date() - self.day).days
        return f"{m.name}, {lit}, in {m.constellation}. {nxt} {'tomorrow' if away == 1 else f'in {away} days'}."

    @property
    def subject(self) -> str:
        extra = f", {self.moon.name}" if self.moon.quarter_at and self.lead.title != self.moon.name else ""
        return f"{day_month(self.day)}: {self.lead.title}{extra}"


def nine_calendars(d: date) -> list[tuple[str, str, bool]]:
    """(calendar, today's date in it, is it a reconstruction)"""
    hy, hm, hd = hebrew(d)
    my, mm, md = misri(d)
    _, jm, jd = julian(d)
    cy, cm, cd = coptic(d)
    lm, ld, leap, year = culture.lunar_date(d)
    py, pm, pd = persian(d)
    am, _, ad = attic(d)
    bm, _, bd = babylonian(d)
    return [("Jewish", f"{hd} {hebrew_month_name(hy, hm)} {hy}", False),
            ("Alavi Bohra", f"{md} {MISRI_MONTHS[mm - 1]} {my}", False),
            ("Orthodox Old Calendar", f"{jd} {date(2001, jm, 1):%B}", False),
            ("Coptic", f"{cd} {COPTIC_MONTHS[cm - 1]} {cy}", False),
            ("Chinese", f"{'Leap month' if leap else 'Month'} {lm}, day {ld}", False),
            ("Persian", f"{pd} {PERSIAN_MONTHS[pm - 1]} {py}", False),
            ("Roman", roman_day(antiquity.roman_civil(d)), False),
            ("Athenian", f"{ad} {am}", True),
            ("Babylonian", f"{bd} {bm}", True)]


def faith_rows(d: date) -> list[Item]:
    """One or two entries for each of the four traditions, every day."""
    out = []
    evening = faith.eve(d)
    for name, fn in faith.TRADITIONS.items():
        items = [i for i in evening if i.tradition == name] + fn(d)
        items.sort(key=lambda i: -i.weight)
        items = items[:2] if items and items[0].weight < 90 else items[:1]
        if items:
            out += items
            if name == "Orthodox" and not any("Old Calendar" in i.title for i in items):
                fast = faith.orthodox_fast(d)
                items[-1].text = " ".join(x for x in [items[-1].text, f"Day within the {fast}." if fast and "Fast" in fast and "Fast" not in items[0].title else "",
                                                      faith.old_calendar_line(d)] if x)
            if name == "Jewish" and all(i.weight < 60 for i in items) and faith.torah_portion(d):
                items[-1].text += f" This week's Torah portion is {faith.torah_portion(d)}."
            if name == "Catholic" and items[0].weight < 70:
                items[-1].text = f"{items[-1].text} {faith.catholic_season(d)}.".strip()
            continue
        # Nothing today: say what kind of day it is and what comes next.
        found = faith.next_up(name, d, floor=40 if name != "Orthodox" else 30)
        nxt = ""
        if found:
            i, when = found
            away = (when - d).days
            nxt = f"Next: {i.title}, {'tomorrow' if away == 1 else f'{when:%A}' if away < 7 else f'in {away} days, on {day_month(when)}'}."
        if name == "Jewish":
            p = faith.torah_portion(d)
            y, m, dd = hebrew(d)
            out.append(Item(name, f"Week of {p}" if p else f"{dd} {hebrew_month_name(y, m)}", nxt, 12))
        elif name == "Catholic":
            out.append(Item(name, faith.catholic_season(d), nxt, 12))
        elif name == "Orthodox":
            fast = faith.orthodox_fast(d)
            out.append(Item(name, fast or "An ordinary day", f"{faith.old_calendar_line(d)} {nxt}", 12))
        else:
            y, m, dd = misri(d)
            out.append(Item(name, f"{dd} {MISRI_MONTHS[m - 1]}", nxt, 12))
    return out


def culture_rows(d: date) -> list[Item]:
    items = culture.culture(d)[:4]
    have = {i.tradition for i in items}
    for who, line in culture.standing(d):
        if who == "Persian" and who not in have:
            continue  # already in the calendar table
        if who in have:
            continue
        head, _, rest = line.partition(". " if who == "Chinese" else ": ")
        if who == "Chinese":
            out = Item(who, f"Year of the {culture.lunar_date(d)[3]}", f"{ordinal(culture.lunar_date(d)[1])} day of month {culture.lunar_date(d)[0]}. {rest}", 11)
        else:
            ko, n = culture.micro_season(d)
            term = culture.solar_term(d, 9)[0]
            out = Item(who, ko, f"Day {n} of this micro-season, one of 72 in the old Japanese year, within {term}.", 10)
        items.append(out)
    return items


@lru_cache(64)
def everything(d: date, place: Place) -> list[Item]:
    """All dated items, strongest first. Used for the lead and for the look ahead."""
    items = sky.events(d, place) + faith.jewish(d) + faith.catholic(d) + faith.orthodox(d) + faith.bohra(d) + culture.culture(d)
    items += antiquity.ancient_feasts(d) + [i for i in history.history(d) if not i.note.startswith(("in ", "around", "about", "early", "late", "at "))]
    # Feasts, sky events and the curated ancient table outrank Wikipedia for the headline.
    rank = lambda i: min(i.weight - 14, 46) if i.tradition == "History" else i.weight + (4 if i.tradition == "Ancient" else 0)
    return sorted(items, key=lambda i: -rank(i))


def look_ahead(d: date, place: Place, days: int = 10, limit: int = 5) -> list[tuple[date, Item]]:
    pool, seen = [], set()
    for k in range(1, days + 1):
        n = d + k * DAY
        taken = 0
        for i in everything(n, place):
            if taken == 2:
                break
            if i.weight < 60 or i.tradition == "History":
                continue
            if i.title in seen or (i.title == "Nativity of Christ" and "Christmas" in seen):
                continue
            seen.add(i.title)
            pool.append((n, i))
            taken += 1
    best = sorted(pool, key=lambda x: -x[1].weight)[:limit]
    return sorted(best, key=lambda x: (x[0], -x[1].weight))


def build(d: date, place: Place) -> Edition:
    m = sky.moon(d, place)
    lead = everything(d, place)[0]
    r = antiquity.ruler(d)
    planet = r["planet"][0].upper() + r["planet"][1:]
    ruler = (f"{d:%A} belongs to {r['planet']}: {r['Babylon']} in Babylon, {r['Egypt']} in Egypt, "
             f"{r['Greece']} in Greece, {r['Rome']} in Rome, {r['North']} in the north.")
    return Edition(d, place, m, lead, nine_calendars(d), sky.events(d, place), sky.tonight(d, place), faith_rows(d),
                   culture_rows(d), antiquity.ancient_feasts(d), ruler, history.history(d), look_ahead(d, place))
