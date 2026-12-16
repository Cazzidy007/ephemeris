"""Chinese, Japanese, Persian and other living calendars."""
from __future__ import annotations

from datetime import date, timedelta

import astronomy as A

from .calendars import chinese, from_astro, persian, solar_step, PERSIAN_MONTHS
from .core import Item, find, ordinal, rows

DAY = timedelta(days=1)
TERMS = ["Spring Equinox", "Clear and Bright", "Grain Rain", "Start of Summer", "Small Full Grain", "Grain in Ear",
         "Summer Solstice", "Small Heat", "Great Heat", "Start of Autumn", "End of Heat", "White Dew", "Autumn Equinox",
         "Cold Dew", "Frost's Descent", "Start of Winter", "Small Snow", "Great Snow", "Winter Solstice", "Small Cold",
         "Great Cold", "Start of Spring", "Rain Water", "Awakening of Insects"]
STEMS = ["Wood", "Wood", "Fire", "Fire", "Earth", "Earth", "Metal", "Metal", "Water", "Water"]
ANIMALS = ["Rat", "Ox", "Tiger", "Rabbit", "Dragon", "Snake", "Horse", "Goat", "Monkey", "Rooster", "Dog", "Pig"]


def lunar_date(d: date) -> tuple[int, int, bool, str]:
    """(month, day, is leap month, year name)"""
    l = chinese(d)
    return abs(l.getMonth()), l.getDay(), l.getMonth() < 0, f"{STEMS[l.getYearGanIndex()]} {ANIMALS[l.getYearZhiIndex()]}"


def solar_term(d: date, offset: float = 8) -> tuple[str, int]:
    i, day, _ = solar_step(d, offset, 15)
    return TERMS[i], day


def micro_season(d: date) -> tuple[str, int]:
    i, day, _ = solar_step(d, 9, 5)
    return rows("ko72")[i][0], day


def culture(d: date) -> list[Item]:
    out: list[Item] = []
    add = lambda who, t, x, w: out.append(Item(who, t, x, w))
    m, day, leap, year = lunar_date(d)
    if not leap:
        for r in find("lunar_culture", f"{m}-{day}"):
            text = r[4] + (f" The year of the {year} begins." if r[0] == "1-1" else "")
            add(r[2], r[3], text, int(r[1]))
    m2, d2, leap2, _ = lunar_date(d + DAY)
    if (m2, d2, leap2) == (1, 1, False):
        add("Chinese", "Lunar New Year's Eve", "The reunion dinner, and no sweeping until the new year is in.", 78)
    term, n = solar_term(d)
    if n == 1:
        text, w = {"Clear and Bright": ("Qingming. Families sweep the graves of their ancestors.", 68),
                   "Winter Solstice": ("Dongzhi. Families gather for sweet rice balls in the south and dumplings in the north.", 60),
                   }.get(term, (f"One of the 24 solar terms begins.", 40))
        add("Chinese", term, text, w)
    jp_next, n_next = solar_term(d + DAY, 9)
    if jp_next == "Start of Spring" and n_next == 1:
        add("Japanese", "Setsubun", "Roasted beans are thrown: demons out, good luck in.", 55)
    ko, n = micro_season(d)
    if n == 1:
        add("Japanese", f"Micro-season: {ko}", "A new one of Japan's 72 micro-seasons begins.", 32)
    for r in find("culture_fixed", f"{d:%m-%d}"):
        add(r[2], r[3], r[4], int(r[1]))
    # Vesak, on the full moon day of May as the United Nations keeps it
    if d.month == 5:
        full = from_astro(A.SearchMoonPhase(180, A.Time.Make(d.year, 5, 1, 0, 0, 0), 32)).date()
        if d == full:
            add("Buddhist", "Vesak", "Birth, awakening and passing of the Buddha, kept on the full moon of May.", 64)
    _, pm, pd = persian(d)
    fixed = {(1, 1): ("Nowruz", "The Persian new year, at the moment of the equinox. Kept for some 3,000 years.", 88),
             (1, 13): ("Sizdah Bedar", "Thirteenth day of the new year, spent outdoors.", 45),
             (4, 13): ("Tirgan", "Feast of rain, and of the archer Arash.", 40),
             (7, 16): ("Mehregan", "Autumn feast of Mithra, once the equal of Nowruz.", 48),
             (9, 30): ("Yalda Night", "The longest night, spent with pomegranates and the poems of Hafez. The Sun is born again at dawn.", 72),
             (11, 10): ("Sadeh", "Midwinter fires, fifty days before Nowruz.", 45)}
    if (pm, pd) in fixed:
        add("Persian", *fixed[(pm, pd)])
    if d.weekday() == 1 and any(persian(d + k * DAY)[1:] == (1, 1) for k in range(1, 8)):
        add("Persian", "Chaharshanbe Suri", "Leaping over bonfires on the eve of the last Wednesday of the year.", 55)
    return sorted(out, key=lambda i: -i.weight)


def standing(d: date) -> list[tuple[str, str]]:
    """Lines that are true every day."""
    m, day, leap, year = lunar_date(d)
    term, n = solar_term(d)
    ko, k = micro_season(d)
    _, pm, pd = persian(d)
    return [("Chinese", f"{ordinal(day)} day of {'leap month' if leap else 'month'} {m}, year of the {year}. Solar term: {term}, day {n}."),
            ("Japanese", f"Micro-season, day {k}: {ko[0].lower() + ko[1:]}."),
            ("Persian", f"{pd} {PERSIAN_MONTHS[pm - 1]}.")]
