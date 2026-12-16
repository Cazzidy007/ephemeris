"""Checks every calendar against a source this project did not write."""
import json, re
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import pytest

from ephemeris import antiquity, calendars as C, culture, faith, history, sky
from ephemeris.core import Place, rows
from ephemeris.edition import build
from ephemeris.render import html, text

REF = Path(__file__).parent / "reference"
AUSTIN = Place()

# Hijri and Gregorian dates printed side by side on alavibohra.org
ALAVI = [((1446, 8, 1), (2025, 1, 30)), ((1446, 5, 2), (2024, 11, 3)), ((1445, 10, 19), (2024, 4, 27)), ((1444, 2, 1), (2022, 8, 28)),
         ((1444, 11, 30), (2023, 6, 18)), ((1444, 6, 22), (2023, 1, 14)), ((1445, 3, 17), (2023, 10, 1)), ((1445, 8, 2), (2024, 2, 11)),
         ((1447, 7, 30), (2026, 1, 18)), ((1447, 6, 3), (2025, 11, 23)), ((1447, 6, 17), (2025, 12, 7)), ((1447, 10, 25), (2026, 4, 12)),
         ((1447, 10, 27), (2026, 4, 14)), ((1448, 3, 8), (2026, 8, 20)), ((1448, 4, 8), (2026, 9, 19)), ((1448, 3, 3), (2026, 8, 15))]


@pytest.mark.parametrize("hijri,greg", ALAVI)
def test_alavi_bohra_calendar(hijri, greg):
    assert C.misri(date(*greg)) == hijri and C.misri_to_gregorian(*hijri) == date(*greg)


HEBCAL = {"Tu BiShvat": "Tu BiShvat", "Ta'anit Esther": "Fast of Esther", "Purim": "Purim", "Shushan Purim": "Shushan Purim",
          "Pesach I": "Passover", "Pesach VIII": "Passover, last day", "Yom HaShoah": "Yom HaShoah", "Yom HaZikaron": "Yom HaZikaron",
          "Yom HaAtzma'ut": "Yom HaAtzmaut", "Pesach Sheni": "Pesach Sheni", "Lag BaOmer": "Lag BaOmer", "Yom Yerushalayim": "Yom Yerushalayim",
          "Shavuot I": "Shavuot", "Tzom Tammuz": "Seventeenth of Tammuz", "Tish'a B'Av": "Tisha B'Av", "Tu B'Av": "Tu B'Av",
          "Tzom Gedaliah": "Fast of Gedaliah", "Yom Kippur": "Yom Kippur", "Sukkot I": "Sukkot", "Shmini Atzeret": "Shemini Atzeret",
          "Simchat Torah": "Simchat Torah", "Asara B'Tevet": "Fast of the Tenth of Tevet", "Chanukah: 2 Candles": "Hanukkah, day 1",
          "Chanukah: 8th Day": "Hanukkah, day 8", "Sukkot VII (Hoshana Raba)": "Hoshana Rabbah"}


def test_jewish_days_match_hebcal_2024_to_2035():
    ref = defaultdict(set)
    for day, name in json.loads((REF / "hebcal.json").read_text()):
        ref[day].add(name)
    d = date(2024, 1, 1)
    while d < date(2036, 1, 1):
        names = ref[d.isoformat()]
        if "Tish'a B'Av (observed)" in names:
            names = names | {"Tish'a B'Av"}
        elif d.weekday() == 5:
            names = names - {"Tish'a B'Av"}
        mine = {i.title for i in faith.jewish(d)}
        for theirs, ours in HEBCAL.items():
            assert (theirs in names) == (ours in mine), (d, ours)
        d += timedelta(days=1)


def test_catholic_days_match_romcal_2024_to_2035():
    skip = set("the of and saint saints bishop doctor priest virgin martyr martyrs deacon abbot religious our lady blessed mary lord holy".split())
    words = lambda s: {w for w in re.findall(r"[a-z]+", s.lower()) if w not in skip and len(w) > 2}
    for day, name, _ in json.loads((REF / "romcal.json").read_text()):
        mine = " ".join(f"{i.title} {i.text}" for i in faith.catholic(date.fromisoformat(day)))
        assert words(name) & words(mine) or not words(name), (day, name, mine)


def test_easter_and_pascha():
    assert C.western_easter(2027) == date(2027, 3, 28) and C.orthodox_pascha(2027) == date(2027, 5, 2)
    assert C.orthodox_pascha(2026) == date(2026, 4, 12)


@pytest.mark.parametrize("d", [(2024, 2, 10), (2025, 1, 29), (2026, 2, 17), (2027, 2, 6), (2028, 1, 26), (2029, 2, 13)])
def test_lunar_new_year(d):
    assert culture.lunar_date(date(*d))[:3] == (1, 1, False)


def test_solar_terms_match_lunar_python():
    from lunar_python import Solar
    d = date(2025, 1, 1)
    while d < date(2029, 1, 1):
        assert (culture.solar_term(d)[1] == 1) == bool(Solar.fromYmd(d.year, d.month, d.day).getLunar().getJieQi()), d
        d += timedelta(days=1)


def test_micro_seasons_line_up():
    ko = [r[0] for r in rows("ko72")]
    assert len(ko) == 72 and ko[51] == "Cold sets in, winter begins" and ko[63] == "East wind melts the ice"


@pytest.mark.parametrize("g,p", [((2025, 3, 21), (1404, 1, 1)), ((2026, 3, 21), (1405, 1, 1)), ((2024, 3, 20), (1403, 1, 1)), ((2025, 3, 20), (1403, 12, 30))])
def test_persian(g, p):
    assert C.persian(date(*g)) == p


def test_coptic_julian_roman():
    assert C.coptic(date(2024, 9, 11)) == (1741, 1, 1) and C.coptic(date(2023, 9, 12)) == (1740, 1, 1)
    assert C.coptic(date(2027, 1, 7))[1:] == (4, 29)  # Coptic Christmas
    assert C.julian(date(2027, 1, 7)) == (2026, 12, 25)
    for d, r in [((2026, 3, 15), "Id. Mar."), ((2026, 1, 1), "Kal. Ian."), ((2026, 1, 10), "a.d. IV Id. Ian."), ((2026, 12, 31), "prid. Kal. Ian."),
                 ((2028, 2, 24), "a.d. VI Kal. Mar."), ((2028, 2, 25), "a.d. bis VI Kal. Mar."), ((2028, 2, 29), "prid. Kal. Mar."), ((2026, 12, 25), "a.d. VIII Kal. Ian.")]:
        assert C.roman_day(date(*d)) == r


def test_roman_feasts_follow_the_julian_calendar():
    assert antiquity.rome(date(2026, 12, 30)).title == "Saturnalia"
    assert antiquity.rome(date(2026, 12, 17)).title != "Saturnalia"
    assert antiquity.rome(date(2027, 3, 28)).title == "Anna Perenna"  # Ides of March, Julian


def test_sky_against_published_times():
    """Published solstice and eclipse dates, in US Central time."""
    by = lambda *d: " ".join(f"{i.title} {i.text}" for i in sky.events(date(*d), AUSTIN))
    assert "December solstice" in by(2026, 12, 21) and "2:50 pm" in by(2026, 12, 21)
    assert "Total lunar eclipse" in by(2026, 3, 3) and "Total solar eclipse" in by(2026, 8, 12)
    assert "Total solar eclipse" in by(2027, 8, 2) and "Not visible" in by(2027, 8, 2)
    assert "covers 100%" in by(2024, 4, 8)  # Austin stood at the edge of totality
    assert "Full Moon" in by(2026, 12, 23) and "Geminids" in by(2026, 12, 14) or "Geminids" in by(2026, 12, 13)


def test_reconstructed_months_stay_sane():
    d = date(2024, 1, 1)
    while d < date(2032, 1, 1):
        for f in (C.attic, C.babylonian):
            assert 1 <= f(d)[2] <= 30, (f, d)
        d += timedelta(days=1)


def test_every_day_builds_clean():
    d = date(2027, 1, 1)
    while d < date(2029, 1, 1):
        ed = build(d, AUSTIN)
        page, plain = html(ed), text(ed)
        assert "—" not in page + plain and not re.search(r"\bNone\b(?! before dawn)", plain), d
        assert ".. " not in plain.replace("...", "") and "  ." not in plain, d
        assert {i.tradition for i in ed.faith} == set(faith.TRADITIONS) and len(ed.antiquity) == 4
        assert any(i.tradition == "Ancient" for i in ed.history), d
        assert len(page.encode()) < 100_000, "Gmail clips messages over 102 KB"
        d += timedelta(days=1)
