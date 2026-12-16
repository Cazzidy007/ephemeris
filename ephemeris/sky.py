"""Everything overhead, computed with Astronomy Engine (good to about one arcminute)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta

import astronomy as A

from .calendars import from_astro, sun_longitude, to_astro
from .core import Item, Place, listing

PLANETS = [A.Body.Mercury, A.Body.Venus, A.Body.Mars, A.Body.Jupiter, A.Body.Saturn]
QUARTERS = ["New Moon", "First Quarter", "Full Moon", "Last Quarter"]
# name, solar longitude of maximum (J2000, International Meteor Organization), rate per hour under a perfect sky
METEORS = [("Quadrantids", 283.15, 80), ("Lyrids", 32.32, 18), ("Eta Aquariids", 45.5, 50),
           ("Southern Delta Aquariids", 128.0, 25), ("Perseids", 140.0, 100), ("Orionids", 208.0, 20),
           ("Leonids", 235.27, 10), ("Geminids", 262.2, 150), ("Ursids", 270.7, 10)]


@dataclass
class Moon:
    name: str
    angle: float        # 0 new, 90 first quarter, 180 full
    lit: float          # 0 to 1
    age: float
    constellation: str
    quarter_at: datetime | None
    upcoming: list[tuple[str, datetime]]


def clock(t: datetime) -> str:
    return t.strftime("%I:%M %p").lstrip("0").lower()


def day_bounds(d: date, place: Place) -> tuple[datetime, datetime]:
    n = d + timedelta(days=1)
    return datetime(d.year, d.month, d.day, tzinfo=place.tz), datetime(n.year, n.month, n.day, tzinfo=place.tz)


def moon(d: date, place: Place) -> Moon:
    start, end = day_bounds(d, place)
    # Describe the Moon as it stands in the evening, when people look up.
    t = to_astro(start + timedelta(hours=20))
    angle = A.MoonPhase(t)
    lit = A.Illumination(A.Body.Moon, t).phase_fraction
    q, upcoming, hit, name = A.SearchMoonQuarter(to_astro(start)), [], None, ""
    for _ in range(5):
        when = from_astro(q.time).astimezone(place.tz)
        if when < end:
            hit, name = when, QUARTERS[q.quarter]
        else:
            upcoming.append((QUARTERS[q.quarter], when))
        q = A.NextMoonQuarter(q)
    if not name:
        name = ["Waxing Crescent", "Waxing Gibbous", "Waning Gibbous", "Waning Crescent"][int(angle // 90) % 4]
    new = A.SearchMoonPhase(0, t, -30)
    eq = A.Equator(A.Body.Moon, t, A.Observer(place.lat, place.lon, 0), False, True)
    return Moon(name, angle, lit, t.ut - new.ut, A.Constellation(eq.ra, eq.dec).name, hit, upcoming[:4])


def sun_times(d: date, place: Place):
    obs, start = A.Observer(place.lat, place.lon, 0), to_astro(day_bounds(d, place)[0])
    up = from_astro(A.SearchRiseSet(A.Body.Sun, obs, A.Direction.Rise, start, 1)).astimezone(place.tz)
    down = from_astro(A.SearchRiseSet(A.Body.Sun, obs, A.Direction.Set, start, 1)).astimezone(place.tz)
    return up, down


def _altitude(body, when: datetime, place: Place) -> tuple[float, float]:
    t, obs = to_astro(when), A.Observer(place.lat, place.lon, 0)
    eq = A.Equator(body, t, obs, True, True)
    h = A.Horizon(t, obs, eq.ra, eq.dec, A.Refraction.Normal)
    return h.altitude, h.azimuth


def _separation(a, b, when: datetime) -> float:
    t = to_astro(when)
    return A.AngleBetween(A.GeoVector(a, t, True), A.GeoVector(b, t, True))


def visible_planets(d: date, place: Place) -> tuple[list[str], list[str]]:
    up, down = sun_times(d, place)
    dusk, dawn = [], []
    for p in PLANETS:
        if A.Illumination(p, to_astro(down)).mag > 2.0:
            continue
        if _altitude(p, down + timedelta(minutes=45), place)[0] > 6:
            dusk.append(p.name)
        if _altitude(p, up - timedelta(minutes=45), place)[0] > 6:
            dawn.append(p.name)
    return dusk, dawn


def events(d: date, place: Place) -> list[Item]:
    start, end = day_bounds(d, place)
    t0, out = to_astro(start), []
    inside = lambda t: t is not None and start <= from_astro(t) < end
    local = lambda t: clock(from_astro(t).astimezone(place.tz))
    add = lambda title, text, w: out.append(Item("Sky", title, text, w))

    # Solstices and equinoxes
    s = A.Seasons(d.year)
    for t, title, text in [
        (s.mar_equinox, "March equinox", "Day and night are near equal everywhere. Spring opens in the north."),
        (s.jun_solstice, "June solstice", "Longest day of the year in the northern hemisphere."),
        (s.sep_equinox, "September equinox", "Day and night are near equal everywhere. Autumn opens in the north."),
        (s.dec_solstice, "December solstice", "Longest night of the year in the northern hemisphere. The Sun turns back.")]:
        if inside(t):
            add(title, f"{text} Exact at {local(t)}.", 92)

    # Eclipses
    lunar = A.SearchLunarEclipse(t0)
    if inside(lunar.peak):
        kind = lunar.kind.name.lower()
        seen = _altitude(A.Body.Moon, from_astro(lunar.peak), place)[0] > 0
        add(f"{kind.capitalize()} lunar eclipse", f"Deepest at {local(lunar.peak)}. "
            + (f"The Moon is up over {place.name}." if seen else f"The Moon is below the horizon in {place.name}."),
            {"total": 98, "partial": 86, "penumbral": 55}[kind] - (0 if seen else 12))
    solar = A.SearchGlobalSolarEclipse(t0)
    if inside(solar.peak):
        kind = solar.kind.name.lower()
        here = A.SearchLocalSolarEclipse(t0, A.Observer(place.lat, place.lon, 0))
        seen = inside(here.peak.time) and here.peak.altitude > 0
        add(f"{kind.capitalize()} solar eclipse", f"Greatest eclipse at {local(solar.peak)}. "
            + (f"In {place.name} the Moon covers {here.obscuration:.0%} of the Sun at {local(here.peak.time)}." if seen
               else f"Not visible from {place.name}."), 99 if seen else 96 if kind == "total" else 82)

    # Meteor showers: the night whose evening holds the maximum
    noon = start + timedelta(hours=12)
    a, b = sun_longitude(noon), sun_longitude(noon + timedelta(days=1))
    for name, lon, rate in METEORS:
        x = lon + 0.01397 * (d.year + d.month / 12 - 2000)
        if (x - a) % 360 < (b - a) % 360:
            lit = A.Illumination(A.Body.Moon, to_astro(start + timedelta(hours=25))).phase_fraction
            sky = "The Moon is thin and will not spoil it." if lit < .35 else \
                  "Moonlight will hide the fainter ones." if lit < .75 else "A bright Moon will drown most of them."
            add(f"{name} peak tonight", f"Up to {rate} meteors an hour under a perfect sky. {sky}", min(80, 42 + rate // 3))

    # Moon near planets, planets near each other
    hours = [start + timedelta(hours=h) for h in range(0, 25, 2)]
    for p in PLANETS:
        if A.AngleFromSun(p, to_astro(noon)) < 14:
            continue
        seps = [(_separation(A.Body.Moon, p, h), h) for h in hours]
        best, when = min(seps)
        if best < 5 and seps[0][0] > best and seps[-1][0] >= best and when != hours[-1]:
            add(f"Moon near {p.name}", f"They stand {best:.0f} degrees apart, closest around {clock(when)}."
                if best >= 1.5 else f"They stand about one degree apart, closest around {clock(when)}.", 46 if best < 2.5 else 38)
    for i, p in enumerate(PLANETS):
        for r in PLANETS[i + 1:]:
            if min(A.AngleFromSun(p, to_astro(noon)), A.AngleFromSun(r, to_astro(noon))) < 12:
                continue
            x, y, z = (_separation(p, r, noon + timedelta(days=k)) for k in (-1, 0, 1))
            if y < 2 and y < x and y <= z:
                add(f"{p.name} meets {r.name}", f"The two planets pass {y:.1f} degrees apart.", 62)

    # Oppositions and elongations
    for p in (A.Body.Mars, A.Body.Jupiter, A.Body.Saturn):
        t = A.SearchRelativeLongitude(p, 0, t0)
        if inside(t):
            add(f"{p.name} at opposition", "Opposite the Sun: up all night and at its brightest of the year.", 66)
    for p in (A.Body.Mercury, A.Body.Venus):
        e = A.SearchMaxElongation(p, t0)
        if inside(e.time):
            side = "evening" if e.visibility == A.Visibility.Evening else "morning"
            add(f"{p.name} at greatest elongation", f"At its farthest from the Sun, {e.elongation:.0f} degrees, in the {side} sky.", 45)

    # Earth's distance from the Sun; the Moon's from Earth
    apsis = A.SearchPlanetApsis(A.Body.Earth, t0)
    if inside(apsis.time):
        near = apsis.kind == A.ApsisKind.Pericenter
        add("Earth at perihelion" if near else "Earth at aphelion",
            f"{'Closest to' if near else 'Farthest from'} the Sun this year: {apsis.dist_km / 1.609344e6:.1f} million miles.", 48)
    m = A.SearchLunarApsis(t0)
    if inside(m.time):
        near = m.kind == A.ApsisKind.Pericenter
        add("Moon at perigee" if near else "Moon at apogee",
            f"{'Nearest' if near else 'Farthest'} point of the month, {m.dist_km / 1.609344:,.0f} miles away.", 24)

    # Quarters of the Moon
    q = moon(d, place)
    if q.quarter_at:
        full, new = q.name == "Full Moon", q.name == "New Moon"
        text, w = f"Exact at {clock(q.quarter_at)}.", 74 if full else 66 if new else 48
        if full:
            dist = A.GeoVector(A.Body.Moon, to_astro(q.quarter_at), True).Length() * A.KM_PER_AU
            if dist < 360000:
                text, w = text + " A supermoon, near its closest to Earth.", 80
        elif new:
            text += " The sky is at its darkest, and lunar months turn over."
        add(q.name, text, w)
    return sorted(out, key=lambda i: -i.weight)


def tonight(d: date, place: Place) -> list[str]:
    """Plain lines about the Sun and planets, always present."""
    up, down = sun_times(d, place)
    y_up, y_down = sun_times(d - timedelta(days=1), place)
    length, delta = down - up, round(((down - up) - (y_down - y_up)).total_seconds())
    h, m = divmod(round(length.total_seconds() / 60), 60)
    change = "the same as yesterday" if abs(delta) < 2 else \
        f"{abs(delta) // 60} min {abs(delta) % 60} s {'longer' if delta > 0 else 'shorter'} than yesterday" if abs(delta) >= 60 else \
        f"{abs(delta)} seconds {'longer' if delta > 0 else 'shorter'} than yesterday"
    dusk, dawn = visible_planets(d, place)
    lines = [f"Sun up {clock(up)}, down {clock(down)}. {h} h {m:02d} min of daylight, {change}."]
    lines.append((f"After dusk: {listing(dusk)}. " if dusk else "No bright planet after dusk. ")
                 + (f"Before dawn: {listing(dawn)}." if dawn else "None before dawn."))
    return lines
