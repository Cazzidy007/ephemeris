"""Jewish, Catholic, Orthodox and Alavi Bohra observances for a Gregorian day."""
from __future__ import annotations

from datetime import date, timedelta

from pyluach import dates as hd, parshios

from .calendars import (hebrew, hebrew_is_leap, hebrew_to_gregorian, julian, misri, orthodox_pascha, western_easter)
from .core import Item, find, ordinal

DAY = timedelta(days=1)
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


# --------------------------------------------------------------------- Jewish
def jewish(d: date) -> list[Item]:
    y, m, day = hebrew(d)
    leap, wd = hebrew_is_leap(y), d.weekday()
    purim_month = 13 if leap else 12
    out: list[Item] = []
    add = lambda t, x, w: out.append(Item("Jewish", t, x, w))

    def shifted(month: int, dom: int, rules: dict[int, int]) -> bool:
        """True if today is the observed date, after weekday postponements."""
        base = hebrew_to_gregorian(y, month, dom)
        return d == base + timedelta(days=rules.get(base.weekday(), 0))

    if (m, day) in ((7, 1), (7, 2)):
        add(f"Rosh Hashanah{', second day' if day == 2 else ''}", f"The year {y} opens with the shofar.", 96 if day == 1 else 80)
    if shifted(7, 3, {5: 1}):
        add("Fast of Gedaliah", "Remembers the governor killed after Nebuchadnezzar took Jerusalem.", 42)
    if (m, day) == (7, 10):
        add("Yom Kippur", "The Day of Atonement. A fast of 25 hours.", 98)
    if m == 7 and 15 <= day <= 20:
        add("Sukkot" if day == 15 else f"Sukkot, day {day - 14}", "The feast of booths.", 88 if day == 15 else 50)
    if (m, day) == (7, 21):
        add("Hoshana Rabbah", "Seventh day of Sukkot, with willow branches beaten on the ground.", 55)
    if (m, day) == (7, 22):
        add("Shemini Atzeret", "The prayer for rain.", 78)
    if (m, day) == (7, 23):
        add("Simchat Torah", "The year's reading of the Torah ends and begins again. Israel keeps it a day earlier.", 78)
    n = (d - hebrew_to_gregorian(y, 9, 25)).days + 1
    if 1 <= n <= 8:
        add(f"Hanukkah, day {n}", "Judah Maccabee rededicated the Temple in 164 BC." if n in (1, 8)
            else f"{n} candles burned last night{f', and {n + 1} burn tonight' if n < 8 else ''}.", 90 if n == 1 else 70 if n == 8 else 60)
    if (m, day) == (10, 10):
        add("Fast of the Tenth of Tevet", "Nebuchadnezzar began the siege of Jerusalem (2 Kings 25:1), in January 588 BC on the usual dating.", 60)
    if shifted(purim_month, 13, {5: -2}):
        add("Fast of Esther", "", 40)
    if (m, day) == (purim_month, 14):
        add("Purim", "Esther saves the Jews of Persia.", 86)
    if (m, day) == (purim_month, 15):
        add("Shushan Purim", "Purim in Jerusalem, and once in walled Susa.", 48)
    if m == 1 and 15 <= day <= 22:
        add({15: "Passover", 21: "Passover, seventh day", 22: "Passover, last day"}.get(day, f"Passover, day {day - 14}"),
            {15: "The going out of Egypt.", 21: "By tradition, the crossing of the sea."}.get(day, ""), 97 if day == 15 else 72 if day == 21 else 56)
    if shifted(1, 27, {4: -1, 6: 1}):
        add("Yom HaShoah", "Holocaust Remembrance Day.", 72)
    indep = {4: -1, 5: -2, 0: 1}
    if shifted(2, 5, indep):
        add("Yom HaAtzmaut", "Israel's Independence Day, 1948.", 62)
    if shifted(2, 4, {3: -1, 4: -2, 6: 1}):
        add("Yom HaZikaron", "Israel's Memorial Day.", 50)
    if m == 3 and day in (6, 7):
        add("Shavuot" if day == 6 else "Shavuot, second day", "The giving of the Torah at Sinai.", 90 if day == 6 else 60)
    if shifted(4, 17, {5: 1}):
        add("Seventeenth of Tammuz", "A fast for the breach of the walls of Jerusalem, opening three weeks of mourning.", 52)
    if shifted(5, 9, {5: 1}):
        add("Tisha B'Av", "The fast for both Temples, burned by Babylon in 586 BC and by Rome in AD 70.", 90)
    if day == 30 or (day == 1 and m != 7):
        add("Rosh Chodesh", "The new month is welcomed with Hallel.", 34)
    key = f"{12 if m == 13 and day == 27 else m}-{day}"
    if not (leap and m == 12 and day == 27):
        out += [Item("Jewish", r[2], r[3], int(r[1])) for r in find("jewish", key)]
    omer = (d - hebrew_to_gregorian(y, 1, 16)).days + 1
    if 1 <= omer <= 49 and not any(i.weight >= 60 for i in out):
        add(f"Day {omer} of the Omer", "The count from Passover to Shavuot.", 22)
    return sorted(out, key=lambda i: -i.weight)


# pyluach spells the Ashkenazi way; use the common modern spelling
_PARSHA = {"Bereishis": "Bereshit", "Toldos": "Toledot", "Shemos": "Shemot", "Va'eira": "Vaera", "Yisro": "Yitro",
           "Ki Sisa": "Ki Tisa", "Acharei Mos": "Acharei Mot", "Bechukosai": "Bechukotai", "Beha'aloscha": "Behaalotecha",
           "Shelach": "Shelach", "Chukas": "Chukat", "Mattos": "Matot", "Va'eschanan": "Vaetchanan", "Ki Seitzei": "Ki Teitzei",
           "Ki Savo": "Ki Tavo", "V'zos Haberachah": "V'Zot HaBerachah"}


def torah_portion(d: date) -> str:
    shabbat = d + timedelta(days=(5 - d.weekday()) % 7)
    name = parshios.getparsha_string(hd.HebrewDate.from_pydate(shabbat), israel=False)
    return "-".join(_PARSHA.get(p, p) for p in name.split(", ")) if name else ""


# ------------------------------------------------------------------- Catholic
def advent_start(y: int) -> date:
    return date(y, 12, 3) - timedelta(days=(date(y, 12, 3).weekday() + 1) % 7)


def baptism_of_lord(y: int) -> date:
    epiphany = date(y, 1, 2) + timedelta(days=(6 - date(y, 1, 2).weekday()) % 7)
    return epiphany + (DAY if epiphany.day >= 7 else 7 * DAY)


def catholic_season(d: date) -> str:
    y, wd = d.year, WEEKDAYS[d.weekday()]
    easter, adv = western_easter(y), advent_start(y)
    ash, pentecost = easter - 46 * DAY, easter + 49 * DAY
    week = lambda start: (d - start).days // 7 + 1
    if d >= date(y, 12, 25) or d <= baptism_of_lord(y):
        return "Christmas season"
    if d >= adv:
        return f"{wd} of the {ordinal(week(adv))} week of Advent"
    if d < ash:
        base = baptism_of_lord(y)
        base -= timedelta(days=(base.weekday() + 1) % 7)
        return f"{wd} of the {ordinal(week(base))} week in Ordinary Time"
    if d < easter - 42 * DAY:
        return f"{wd} after Ash Wednesday" if d > ash else "Ash Wednesday"
    if d < easter - 7 * DAY:
        return f"{wd} of the {ordinal(week(easter - 42 * DAY))} week of Lent"
    if d < easter:
        return f"{wd} of Holy Week"
    if d <= pentecost:
        return "Easter Octave" if d < easter + 7 * DAY else f"{wd} of the {ordinal(week(easter))} week of Easter"
    return f"{wd} of the {ordinal(34 - ((adv - d).days - 1) // 7)} week in Ordinary Time"


# Feasts of the Lord and solemnities that outrank an ordinary Sunday
_KEEP_ON_SUNDAY = {"02-02", "06-24", "06-29", "08-06", "08-15", "09-14", "11-01", "11-02", "11-09", "12-24", "12-25", "01-01"}


def catholic(d: date) -> list[Item]:
    y, e, adv, sunday = d.year, western_easter(d.year), advent_start(d.year), d.weekday() == 6
    out: list[Item] = []
    add = lambda t, x, w: out.append(Item("Catholic", t, x, w))
    off = (d - e).days
    movable = {
        -46: ("Ash Wednesday", "Lent opens with ashes and a fast.", 88),
        -21: ("Laetare Sunday", "Rose vestments at mid-Lent.", 35), -7: ("Palm Sunday", "Holy Week begins.", 86),
        -3: ("Holy Thursday", "The Last Supper.", 88), -2: ("Good Friday", "The Crucifixion. A day of fasting.", 97),
        -1: ("Holy Saturday", "The Vigil is lit tonight.", 84), 0: ("Easter Sunday", "The Resurrection.", 100),
        1: ("Easter Monday", "", 45), 7: ("Divine Mercy Sunday", "", 48),
        39: ("Ascension", "Forty days after Easter. Most US dioceses move it to Sunday.", 75),
        49: ("Pentecost", "The descent of the Spirit.", 88), 50: ("Mary, Mother of the Church", "", 40),
        56: ("Trinity Sunday", "", 60), 63: ("Corpus Christi", "Kept on this Sunday in the US, on the Thursday before elsewhere.", 62),
        68: ("Sacred Heart of Jesus", "", 58), 69: ("Immaculate Heart of Mary", "", 38)}
    if off in movable:
        add(*movable[off])
    if d == adv:
        add("First Sunday of Advent", "The Church's year begins.", 72)
    if d == adv + 14 * DAY:
        add("Gaudete Sunday", "Rose vestments, and the third candle.", 40)
    if d == adv - 7 * DAY:
        add("Christ the King", "Last Sunday of the Church's year.", 62)
    epiphany = date(y, 1, 2) + timedelta(days=(6 - date(y, 1, 2).weekday()) % 7)
    if d == epiphany:
        add("Epiphany", "The visit of the Magi, on the US date.", 84)
    if d == baptism_of_lord(y):
        add("Baptism of the Lord", "Closes the Christmas season.", 58)
    holy_family = date(y, 12, 30) if date(y, 12, 25).weekday() == 6 else date(y, 12, 25) + timedelta(days=6 - date(y, 12, 25).weekday())
    if d == holy_family:
        add("Holy Family", "", 48)
    # Transferred solemnities
    annunciation = date(y, 3, 25)
    if -7 <= (annunciation - e).days <= 7:
        annunciation = e + 8 * DAY
    elif annunciation.weekday() == 6:
        annunciation += DAY
    joseph = date(y, 3, 19)
    if (joseph - e).days >= -7:
        joseph = e - 8 * DAY
    elif joseph.weekday() == 6:
        joseph += DAY
    immaculate = date(y, 12, 8) + (DAY if date(y, 12, 8).weekday() == 6 else 0 * DAY)
    moved = {"03-25": annunciation, "03-19": joseph, "12-08": immaculate}
    for key, when in moved.items():
        if d == when:
            r = find("catholic", key)[0]
            add(r[2], r[3], {"03-25": 80, "03-19": 72, "12-08": 84}[key])
    key = f"{d:%m-%d}"
    weights = {"S": 88, "F": 60, "M": 40, "m": 26}
    special = {"12-25": 100, "12-24": 80, "01-01": 72, "01-06": 48, "12-26": 55, "12-27": 48, "12-12": 64, "12-16": 34}
    blocked = -7 <= off <= 7 or any(i.weight >= 58 for i in out)
    if key not in moved and not (d == epiphany and key == "01-06"):
        for r in find("catholic", key):
            if blocked and r[1] != "S":
                continue
            if sunday and r[1] != "S" and key not in _KEEP_ON_SUNDAY and not ("12-16" <= key <= "12-23"):
                continue
            title, text = r[2], r[3]
            if key == "01-06":
                title, text = "Epiphany, traditional date", "Three Kings' Day across the Catholic world. The US liturgy keeps it on Sunday."
            add(title, text, special.get(key, weights[r[1]]))
    # Traditional Ember Days
    ember = {adv_w + k * DAY for adv_w in [_wed_after(date(y, 12, 13)), _wed_after(date(y, 9, 14)), e - 39 * DAY, e + 52 * DAY] for k in (0, 2, 3)}
    if d in ember and not any(i.weight > 45 for i in out):
        add(f"Ember {WEEKDAYS[d.weekday()]}", "One of the old fast days at the turn of the four seasons.", 30)
    return sorted(out, key=lambda i: -i.weight)


def _wed_after(d: date) -> date:
    return d + timedelta(days=(2 - d.weekday() - 1) % 7 + 1)


# ------------------------------------------------------------------- Orthodox
_PASCHAL = {
    -70: ("Sunday of the Publican and Pharisee", "The Lenten Triodion opens.", 36), -63: ("Sunday of the Prodigal Son", "", 34),
    -57: ("Saturday of Souls", "Prayers for the dead.", 34), -56: ("Meatfare Sunday", "", 38),
    -49: ("Cheesefare Sunday", "Forgiveness Sunday, the eve of Lent.", 52), -48: ("Clean Monday", "Great Lent begins. Greeks fly kites.", 76),
    -42: ("Sunday of Orthodoxy", "The return of the icons in 843.", 56), -35: ("Sunday of Gregory Palamas", "", 36),
    -28: ("Sunday of the Cross", "", 38), -21: ("Sunday of John Climacus", "", 34), -14: ("Sunday of Mary of Egypt", "", 36),
    -8: ("Lazarus Saturday", "", 52), -7: ("Palm Sunday", "Great and Holy Week begins.", 84), -3: ("Holy Thursday", "", 78),
    -2: ("Great Friday", "The Epitaphios is carried through the streets.", 94), -1: ("Holy Saturday", "The flame is passed at midnight.", 82),
    0: ("Pascha", "Christ is risen. The feast of feasts.", 99), 1: ("Bright Monday", "", 46), 7: ("Thomas Sunday", "", 46),
    14: ("Sunday of the Myrrh-bearers", "", 36), 24: ("Mid-Pentecost", "", 32), 39: ("Ascension", "", 76), 49: ("Pentecost", "", 88),
    50: ("Day of the Holy Spirit", "", 46), 56: ("Sunday of All Saints", "", 42)}


def orthodox(d: date) -> list[Item]:
    p = orthodox_pascha(d.year)
    out = []
    if (d - p).days in _PASCHAL:
        t, x, w = _PASCHAL[(d - p).days]
        out.append(Item("Orthodox", t, x, w))
    big = bool(out) and out[0].weight >= 76
    george_moved = date(d.year, 4, 23) <= p
    for r in find("orthodox", f"{d:%m-%d}"):
        if r[0] == "04-23" and george_moved:
            continue
        out.append(Item("Orthodox", r[2], r[3], int(r[1]) - (20 if big and r[0] != "03-25" else 0)))
    if george_moved and d == p + DAY:
        r = find("orthodox", "04-23")[0]
        out.append(Item("Orthodox", r[2], "Moved to Bright Monday this year, since his own day fell in Lent.", 52))
    _, jm, jd = julian(d)
    for r in find("orthodox", f"{jm:02d}-{jd:02d}"):
        w = int(r[1])
        if w >= 75:
            extra = {"12-25": "Christmas in Russia, Serbia, Georgia, Jerusalem and Mount Athos."}.get(r[0], r[3])
            out.append(Item("Orthodox", f"{r[2]} (Old Calendar)", extra, w - 8))
    return sorted(out, key=lambda i: -i.weight)


def old_calendar_line(d: date) -> str:
    _, m, day = julian(d)
    name = date(2001, m, 1).strftime("%B")
    found = find("orthodox", f"{m:02d}-{day:02d}")
    return f"Old Calendar churches keep {day} {name}" + (f": {found[0][2]}." if found else ".")


def orthodox_fast(d: date) -> str:
    p = orthodox_pascha(d.year)
    off = (d - p).days
    if -48 <= off < 0:
        return "Great Lent" if off < -7 else "Holy Week"
    if off >= 57 and d < date(d.year, 6, 29):
        return "Apostles' Fast"
    if date(d.year, 8, 1) <= d <= date(d.year, 8, 14):
        return "Dormition Fast"
    if date(d.year, 11, 15) <= d <= date(d.year, 12, 24):
        return "Nativity Fast"
    return ""


# ---------------------------------------------------------------- Alavi Bohra
def bohra(d: date) -> list[Item]:
    _, m, day = misri(d)
    out = [Item("Alavi Bohra", r[2], r[3], int(r[1])) for r in find("bohra", f"{m}-{day}")]
    if not out and m == 9:
        out.append(Item("Alavi Bohra", f"{ordinal(day)} of Ramadan", "The fast runs from dawn to sunset.", 40))
    if not out and m == 7 and 13 <= day <= 15:
        out.append(Item("Alavi Bohra", "Ayyam ul-Beez", "The white days of the full moon in Rajab, kept with fasting.", 38))
    return out


TRADITIONS = {"Jewish": jewish, "Catholic": catholic, "Orthodox": orthodox, "Alavi Bohra": bohra}


def eve(d: date) -> list[Item]:
    """Jewish and Muslim days open at sunset, so flag tomorrow's great days today."""
    out = []
    for name in ("Jewish", "Alavi Bohra"):
        for i in TRADITIONS[name](d + DAY):
            if i.weight >= 86 and not i.title.startswith("First day of Ramadan") or i.title.startswith("First day of Ramadan"):
                out.append(Item(name, f"{i.title} begins at sunset" if name == "Jewish" or i.weight >= 86 else i.title, i.text, i.weight - 12))
    return out


def next_up(name: str, d: date, floor: int = 35, limit: int = 60) -> tuple[Item, date] | None:
    for k in range(1, limit):
        found = [i for i in TRADITIONS[name](d + k * DAY) if i.weight >= floor]
        if found:
            return found[0], d + k * DAY
    return None
