"""Calendar conversions. Every function takes a Gregorian ``date`` (daytime) and
returns the date in another calendar. No network and no lookup tables."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from functools import lru_cache

import astronomy as A
from dateutil.easter import EASTER_ORTHODOX, EASTER_WESTERN, easter
from lunar_python import Solar
from pyluach import dates as hebrew_dates

JDN_OFFSET = 1721425  # date.toordinal() + offset = Julian Day Number


def jdn(d: date) -> int:
    return d.toordinal() + JDN_OFFSET


def from_jdn(n: int) -> date:
    return date.fromordinal(n - JDN_OFFSET)


def to_astro(dt: datetime) -> A.Time:
    u = dt.astimezone(timezone.utc)
    return A.Time.Make(u.year, u.month, u.day, u.hour, u.minute, u.second)


def from_astro(t: A.Time) -> datetime:
    return t.Utc().replace(tzinfo=timezone.utc)


# ---------------------------------------------------------------- Misri Hijri
# Fatimid tabular calendar used by the Alavi (and Dawoodi) Bohras: Thursday
# epoch, 15 July 622 Julian, with this leap pattern in each 30-year cycle.
MISRI_LEAP = (2, 5, 8, 10, 13, 16, 19, 21, 24, 27, 29)
MISRI_EPOCH = 1948439
MISRI_MONTHS = ["Muharram", "Safar", "Rabi al-Awwal", "Rabi al-Akhar", "Jumada al-Ula",
                "Jumada al-Ukhra", "Rajab", "Sha'ban", "Ramadan", "Shawwal",
                "Dhu al-Qa'da", "Dhu al-Hijja"]


def _misri_year_start(y: int) -> int:
    c, r = divmod(y - 1, 30)
    return MISRI_EPOCH + c * 10631 + r * 354 + sum(1 for leap in MISRI_LEAP if leap <= r)


def misri_to_gregorian(y: int, m: int, d: int) -> date:
    return from_jdn(_misri_year_start(y) + (m - 1) * 29 + m // 2 + d - 1)


def misri(d: date) -> tuple[int, int, int]:
    n = jdn(d)
    y = int((n - MISRI_EPOCH) / 354.36667) + 1
    while _misri_year_start(y + 1) <= n:
        y += 1
    while _misri_year_start(y) > n:
        y -= 1
    rest = n - _misri_year_start(y)
    m = 12
    while (m - 1) * 29 + m // 2 > rest:
        m -= 1
    return y, m, rest - ((m - 1) * 29 + m // 2) + 1


# --------------------------------------------------------------------- Hebrew
HEBREW_MONTHS = {1: "Nisan", 2: "Iyar", 3: "Sivan", 4: "Tammuz", 5: "Av", 6: "Elul",
                 7: "Tishrei", 8: "Cheshvan", 9: "Kislev", 10: "Tevet", 11: "Shevat",
                 12: "Adar", 13: "Adar II"}


def hebrew(d: date) -> tuple[int, int, int]:
    h = hebrew_dates.HebrewDate.from_pydate(d)
    return h.year, h.month, h.day


def hebrew_is_leap(y: int) -> bool:
    return (7 * y + 1) % 19 < 7


def hebrew_month_name(y: int, m: int) -> str:
    return "Adar I" if m == 12 and hebrew_is_leap(y) else HEBREW_MONTHS[m]


def hebrew_to_gregorian(y: int, m: int, d: int) -> date:
    return hebrew_dates.HebrewDate(y, m, d).to_pydate()


# ----------------------------------------------------- Julian, Coptic, Easter
def julian(d: date) -> tuple[int, int, int]:
    c = jdn(d) + 32082
    e = (4 * c + 3) // 1461
    f = c - 1461 * e // 4
    m = (5 * f + 2) // 153
    return e - 4800 + m // 10, m + 3 - 12 * (m // 10), f - (153 * m + 2) // 5 + 1


COPTIC_MONTHS = ["Thout", "Paopi", "Hathor", "Koiak", "Tobi", "Meshir", "Paremhat",
                 "Paremoude", "Pashons", "Paoni", "Epip", "Mesori", "the Little Month"]
COPTIC_EPOCH = 1825030


def coptic(d: date) -> tuple[int, int, int]:
    n = jdn(d) - COPTIC_EPOCH
    y = (4 * n + 1463) // 1461
    rest = n - (365 * (y - 1) + y // 4)
    return y, rest // 30 + 1, rest % 30 + 1


def western_easter(y: int) -> date:
    return easter(y, EASTER_WESTERN)


def orthodox_pascha(y: int) -> date:
    return easter(y, EASTER_ORTHODOX)


# ---------------------------------------------------------------------- Roman
_ROMAN = [(10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
_LATIN = ["Ian", "Feb", "Mar", "Apr", "Mai", "Iun", "Iul", "Aug", "Sept", "Oct", "Nov", "Dec"]


def roman_numeral(n: int) -> str:
    out = ""
    for v, s in _ROMAN:
        while n >= v:
            out, n = out + s, n - v
    return out


def roman_day(d: date) -> str:
    """Today's civil date written the way a Roman would have written it."""
    ides = 15 if d.month in (3, 5, 7, 10) else 13
    nones = ides - 8
    here, nxt = _LATIN[d.month - 1], _LATIN[d.month % 12]
    if d.day == 1:
        return f"Kal. {here}."
    if d.day <= ides:
        target, name = (nones, "Non.") if d.day <= nones else (ides, "Id.")
        gap = target - d.day
        if gap == 0:
            return f"{name} {here}."
        return f"prid. {name} {here}." if gap == 1 else f"a.d. {roman_numeral(gap + 1)} {name} {here}."
    last = (d.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
    # In leap years Rome doubled 24 February instead of adding a 29th.
    if d.month == 2 and last.day == 29:
        if d.day == 25:
            return "a.d. bis VI Kal. Mar."
        day, length = (d.day - 1 if d.day > 24 else d.day), 28
    else:
        day, length = d.day, last.day
    gap = length - day + 1
    return f"prid. Kal. {nxt}." if gap == 1 else f"a.d. {roman_numeral(gap + 1)} Kal. {nxt}."


# --------------------------------------------------------- Sun-driven calendars
def solar_longitude_moment(target: float, near: date) -> datetime | None:
    start = to_astro(datetime(near.year, near.month, near.day, tzinfo=timezone.utc) - timedelta(days=12))
    t = A.SearchSunLongitude(target % 360, start, 30)
    return from_astro(t) if t else None


def sun_longitude(dt: datetime) -> float:
    return A.SunPosition(to_astro(dt)).elon


def solar_step(d: date, utc_offset: float, step: int) -> tuple[int, int, int]:
    """Which ``step``-degree slice of the Sun's path the civil day belongs to at a
    given longitude. Returns (index from 0 degrees, day within slice, slice length
    so far is not needed). A slice starts on the civil day containing the crossing."""
    tz = timezone(timedelta(hours=utc_offset))
    end = datetime(d.year, d.month, d.day, tzinfo=tz) + timedelta(days=1)
    idx = int(sun_longitude(end) // step)
    day = 1
    while True:
        prev = end - timedelta(days=day)
        if int(sun_longitude(prev) // step) != idx:
            return idx, day, step
        day += 1


PERSIAN_MONTHS = ["Farvardin", "Ordibehesht", "Khordad", "Tir", "Mordad", "Shahrivar",
                  "Mehr", "Aban", "Azar", "Dey", "Bahman", "Esfand"]


@lru_cache(None)
def nowruz(gy: int) -> date:
    """First day of the Iranian year: the equinox day, or the next if past noon Tehran."""
    t = from_astro(A.Seasons(gy).mar_equinox).astimezone(timezone(timedelta(hours=3, minutes=30)))
    return t.date() if t.hour < 12 else t.date() + timedelta(days=1)


def persian(d: date) -> tuple[int, int, int]:
    gy = d.year if d >= nowruz(d.year) else d.year - 1
    n = (d - nowruz(gy)).days
    m, day = (n // 31, n % 31) if n < 186 else (6 + (n - 186) // 30, (n - 186) % 30)
    return gy - 621, m + 1, day + 1


# ---------------------------------------------------------------- East Asia
def chinese(d: date):
    """lunar_python Lunar object. Negative month means leap month."""
    return Solar.fromYmd(d.year, d.month, d.day).getLunar()


# --------------------------------------------- Reconstructed ancient lunar months
@lru_cache(None)
def _noumenia_from(day_ordinal: int) -> date:
    """Month start on or before the day: the daylight following the first sunset at
    which the Moon is at least 20 hours old. Sunset is taken as 16:00 UTC, which is
    within about two hours for both Athens and Babylon all year."""
    d = date.fromordinal(day_ordinal)
    t = to_astro(datetime(d.year, d.month, d.day, tzinfo=timezone.utc) - timedelta(days=33))
    best = None
    for _ in range(3):
        q = A.SearchMoonPhase(0, t, 40)
        c = from_astro(q)
        sunset = c.replace(hour=16, minute=0, second=0, microsecond=0)
        while sunset - c < timedelta(hours=20):
            sunset += timedelta(days=1)
        first = sunset.date() + timedelta(days=1)
        if first <= d:
            best = first
        t = q.AddDays(1)
    return best


def lunar_month_start(d: date) -> date:
    return _noumenia_from(d.toordinal())


ATTIC_MONTHS = ["Hekatombaion", "Metageitnion", "Boedromion", "Pyanepsion", "Maimakterion",
                "Poseideon", "Gamelion", "Anthesterion", "Elaphebolion", "Mounichion",
                "Thargelion", "Skirophorion"]


@lru_cache(None)
def _attic_new_year(gy: int) -> date:
    solstice = from_astro(A.Seasons(gy).jun_solstice).date()
    s = lunar_month_start(solstice + timedelta(days=31))
    while lunar_month_start(s - timedelta(days=1)) > solstice:
        s = lunar_month_start(s - timedelta(days=1))
    return s


def attic(d: date) -> tuple[str, int, int]:
    """(month name, month index 1-12, day). Intercalary month: second Poseideon."""
    gy = d.year if d >= _attic_new_year(d.year) else d.year - 1
    start, nxt = _attic_new_year(gy), _attic_new_year(gy + 1)
    here = lunar_month_start(d)
    n = round((here - start).days / 29.53)
    leap = round((nxt - start).days / 29.53) == 13
    if leap and n == 6:
        return "Poseideon II", 13, (d - here).days + 1
    if leap and n > 6:
        n -= 1
    return ATTIC_MONTHS[n], n + 1, (d - here).days + 1


BABYLONIAN_MONTHS = ["Nisannu", "Ayyaru", "Simanu", "Du'uzu", "Abu", "Ululu", "Tashritu",
                     "Arahsamna", "Kislimu", "Tebetu", "Shabatu", "Addaru"]


def babylonian(d: date) -> tuple[str, int, int]:
    """Day from the computed first crescent; month from its direct descendant in the
    Hebrew calendar, whose month names are the Babylonian ones."""
    start = lunar_month_start(d)
    _, m, _ = hebrew(start + timedelta(days=10))
    day = (d - start).days + 1
    if m == 13:
        return "Addaru II", 12, day
    return BABYLONIAN_MONTHS[m - 1], m, day
