"""Gods and feasts of Rome, Athens, Babylon and Egypt on this day.

Roman feasts sit on fixed dates of the Julian calendar, now 13 days behind ours. Athens and Babylon used the Moon: the day
is rebuilt from the computed first crescent and can be off by a day or so. Egypt is
placed by the fixed Alexandrian year, which the Coptic church still uses."""
from __future__ import annotations

from datetime import date, timedelta

from .calendars import attic, babylonian, coptic, julian, roman_day
from .core import Item, find, rows

REBUILT = "reconstructed date"
EGYPT_SEASONS = ["Akhet, the flood", "Peret, the growing", "Shemu, the harvest"]
EGYPT_NAMES = ["Thoth", "Paophi", "Hathyr", "Khoiak", "Tybi", "Mecheir", "Phamenoth", "Pharmuthi",
               "Pachons", "Payni", "Epiphi", "Mesore"]


def roman_civil(d: date) -> date:
    """Today's date in the calendar Rome used, the Julian."""
    return date(*julian(d))


def rome(d: date) -> Item:
    d = roman_civil(d)
    found = find("roman", f"{d:%m-%d}")
    if found:
        r = found[0]
        return Item("Rome", r[2], r[4] or f"Sacred to {r[3]}.", int(r[1]), r[3])
    ides = 15 if d.month in (3, 5, 7, 10) else 13
    if d.day in (1, ides - 8, ides):
        name, god = {1: ("Kalends", "Juno"), ides - 8: ("Nones", "the household gods"), ides: ("Ides", "Jupiter")}[d.day]
        text = {"Kalends": "First of the month, sacred to Juno. Debts fell due.", "Nones": "The priest-king announced the month's festivals.",
                "Ides": "The old full moon day. A white sheep was led up the Capitol to Jupiter."}[name]
        return Item("Rome", f"{name} of {d:%B}", text, 32, god)
    for k in range(1, 40):
        n = d + timedelta(days=k)
        nxt = find("roman", f"{n:%m-%d}")
        if nxt:
            when = "tomorrow" if k == 1 else f"in {k} days"
            return Item("Rome", roman_day(d), f"How a Roman wrote today's date. No feast; next is {nxt[0][2]}, {when}.", 12)
    return Item("Rome", roman_day(d), "", 10)


def greece(d: date) -> Item:
    name, m, day = attic(d)
    key = f"{m}-{day}"
    if m <= 12 and find("attic", key):
        r = find("attic", key)[0]
        return Item("Athens", r[2], r[4] or f"Sacred to {r[3]}.", int(r[1]), r[3], REBUILT)
    monthly = find("attic_monthly", str(day))
    if monthly:
        r = monthly[0]
        return Item("Athens", r[2], r[4], int(r[1]), r[3], REBUILT)
    return Item("Athens", f"{day} {name}", f"In the {'first' if day <= 10 else 'second' if day <= 20 else 'last'} ten days of the month, as Athenians counted it.", 10, "", REBUILT)


def mesopotamia(d: date) -> Item:
    name, m, day = babylonian(d)
    feast = find("babylonian", f"{m}-{day}") if not name.endswith("II") else []
    god, sumerian, gloss = find("babylonian_months", str(m))[0][1:]
    if feast:
        r = feast[0]
        return Item("Babylon", r[2], r[4] or f"Sacred to {r[3]}.", int(r[1]), r[3], REBUILT)
    month = f"The month belongs to {god}. At Nippur it was {sumerian}, {gloss}."
    if day in (7, 14, 19, 21, 28):
        return Item("Babylon", f"{day} {name}, an evil day", f"The king could not eat cooked meat, change his clothes or ride his chariot. {month}", 28, god, REBUILT)
    if day == 15:
        return Item("Babylon", f"Shapattu, 15 {name}", f"Full moon day, when Sin wears his crown. {month}", 28, "Sin", REBUILT)
    if day == 1:
        return Item("Babylon", f"New crescent of {name}", f"Watchers on the walls reported the Moon to the king. {month}", 28, "Sin", REBUILT)
    if day == 20:
        return Item("Babylon", f"20 {name}", f"The twentieth belonged to Shamash, the Sun and judge. {month}", 22, "Shamash", REBUILT)
    return Item("Babylon", f"{day} {name}", month, 14, god, REBUILT)


def egypt(d: date) -> Item:
    _, m, day = coptic(d)
    found = find("egyptian", f"{m}-{day}")
    if found:
        r = found[0]
        return Item("Egypt", r[2], r[4] or f"Sacred to {r[3]}. One of the five days outside the year.", int(r[1]), r[3], REBUILT)
    if m == 13:
        return Item("Egypt", "Sixth day outside the year", "Added every fourth year from the time of Augustus.", 20, "", REBUILT)
    season = EGYPT_SEASONS[(m - 1) // 4]
    for k in range(1, 400):
        _, fm, fd = coptic(d + timedelta(days=k))
        nxt = find("egyptian", f"{fm}-{fd}")
        if nxt:
            when = "tomorrow" if k == 1 else f"in {k} days"
            break
    return Item("Egypt", f"{day} {EGYPT_NAMES[m - 1]}", f"Season of {season}. Next feast {when}: {nxt[0][2]}.", 12, "", REBUILT)


def ancient_feasts(d: date) -> list[Item]:
    return [rome(d), greece(d), egypt(d), mesopotamia(d)]


def ruler(d: date) -> dict[str, str]:
    """The planet of the weekday and the gods matched to it."""
    r = rows("weekday")[d.weekday()]
    return dict(zip(["planet", "Babylon", "Egypt", "Greece", "Rome", "North"], r[1:]))
