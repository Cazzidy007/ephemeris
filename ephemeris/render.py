"""Turns an Edition into email HTML (tables and inline styles only) and plain text."""
from __future__ import annotations

from html import escape

from .core import Item
from .edition import Edition, day_month
from .history import year_label, years_ago

# Colours of a painted royal tomb: lapis ceiling, yellow stars, red ochre, malachite, gypsum.
LAPIS, STAR, OCHRE, GREEN, GYPSUM, INK, SOFT, LINE = (
    "#101e42", "#e9b949", "#a5432b", "#2b6f5c", "#e8ebf0", "#1b2238", "#5c6478", "#dfe3ea")
SERIF = "'Palatino Linotype',Palatino,'Book Antiqua',Georgia,serif"
SANS = "Calibri,Carlito,'Segoe UI',Helvetica,Arial,sans-serif"


def tidy(s: str) -> str:
    """House rule: no em dashes, whatever the source wrote."""
    return s.replace(" — ", ", ").replace("—", ", ")


def e(s: str) -> str:
    return escape(tidy(s), quote=False)


def _note(text: str, color: str) -> str:
    return f'<span style="font-size:13px;color:{color};font-style:italic;">&nbsp; {e(text)}</span>' if text else ""


def _section(title: str, color: str, body: str, intro: str = "") -> str:
    lead = f'<p style="margin:0 0 6px;font:16px/1.45 {SANS};color:{SOFT};">{intro}</p>' if intro else ""
    return f"""
<tr><td class="pad" style="padding:26px 34px 4px;">
<h2 style="margin:0 0 10px;padding:0 0 7px;border-bottom:2px solid {color};font:bold 23px/1.2 {SERIF};color:{color};">{e(title)}</h2>{lead}
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">{body}</table>
</td></tr>"""


def _row(label: str, title: str, text: str, color: str, note: str = "", sub: str = "", link: str = "", last: bool = False, big: bool = False) -> str:
    t = e(title)
    if link:
        t = f'<a href="{escape(link)}" style="color:{INK};text-decoration:underline;text-decoration-color:{STAR};text-underline-offset:3px;">{t}</a>'
    size = f"font:bold 21px/1.15 {SERIF}" if big else f"font:bold 15px/1.4 {SANS}"
    if not title:  # a plain sentence, with its article linked inside
        body = f'<div style="font:17px/1.45 {SANS};color:{INK};">{text}</div>'
        head = ""
    else:
        body = f'<div style="font:16px/1.45 {SANS};color:{SOFT};padding-top:1px;">{e(text)}</div>' if text else ""
        head = f'<div style="font:bold 17px/1.35 {SANS};color:{INK};">{t}{_note(note, OCHRE)}</div>'
    subline = f'<div class="sub" style="font:13px/1.3 {SANS};color:{SOFT};padding-top:2px;">{e(sub)}</div>' if sub else ""
    border = "" if last else f"border-bottom:1px solid {LINE};"
    return f"""<tr>
<td class="lab" width="124" valign="top" style="width:124px;padding:10px 12px 10px 0;{border}{size};color:{color};">{e(label)}{subline}</td>
<td class="val" valign="top" style="padding:9px 0 10px;{border}">{head}{body}</td>
</tr>"""


def _linked(i: Item) -> str:
    a = f'<a href="{escape(i.link)}" style="color:{INK};text-decoration:underline;text-decoration-color:{STAR};text-underline-offset:3px;">'
    sentence, name = e(i.text), e(i.title)
    at = sentence.lower().find(name.lower())
    if at < 0:
        return f"{sentence} {a}{name}</a>"
    return f"{sentence[:at]}{a}{sentence[at:at + len(name)]}</a>{sentence[at + len(name):]}"


def _rows(items: list[Item], color: str) -> str:
    out, previous = [], None
    for n, i in enumerate(items):
        out.append(_row("" if i.tradition == previous else i.tradition, i.title, i.text, color, i.note, link=i.link, last=n == len(items) - 1))
        previous = i.tradition
    return "".join(out)


def html(ed: Edition, image_src: str = "cid:moon") -> str:
    d, lead = ed.day, ed.lead
    same = lambda i: i.title == lead.title and i.text == lead.text

    def without_lead(items: list[Item]) -> list[Item]:
        # The lead is told in full at the top, so its own section only names it.
        return [Item(i.tradition, i.title, "", i.weight, i.deity, i.note, i.year, i.link) if same(i) else i for i in items]

    cells = ""
    for n, (name, value, rebuilt) in enumerate(ed.calendars):
        if n % 3 == 0:
            cells += "<tr>"
        cells += (f'<td class="cal" width="33%" valign="top" style="width:33%;padding:9px 8px 9px 0;">'
                  f'<div style="font:bold 18px/1.2 {SERIF};color:{INK};">{e(value)}</div>'
                  f'<div style="font:14px/1.35 {SANS};color:{SOFT};">{e(name)}{"*" if rebuilt else ""}</div></td>')
        if n % 3 == 2:
            cells += "</tr>"

    sky = "".join(_row("Today", i.title, i.text, LAPIS) if n == 0 else _row("", i.title, i.text, LAPIS)
                  for n, i in enumerate(without_lead(ed.sky)[:5]))
    quarters = "; ".join(f"{n} {day_month(t.date())}" for n, t in ed.moon.upcoming[:3])
    sun, planets = ed.sky_lines
    first, _, rest = sun.partition(". ")
    sky += _row("Sun", first, rest, LAPIS) + _row("Planets", *_split(planets), LAPIS) + _row("Moon ahead", quarters, "", LAPIS, last=True)

    hist = "".join(_row(year_label(i.year), "" if i.tradition == "History" else i.title, _linked(i) if i.tradition == "History" else "" if same(i) else i.text, LAPIS, i.note,
                        sub="" if i.year == 0 else f"{years_ago(i.year, d.year):,} years ago", link=i.link, last=n == len(ed.history) - 1, big=True)
                   for n, i in enumerate(ed.history))
    ahead = "".join(_row(f"{w:%a} {w.day} {w:%b}", i.title, "", OCHRE, "" if i.tradition in ("Sky", "Ancient", "History") else i.tradition, last=n == len(ed.ahead) - 1) for n, (w, i) in enumerate(ed.ahead))

    lead_when = f"{year_label(lead.year)}. " if lead.year else ""
    lead_note = f" ({lead.note})" if lead.note else ""
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light"><meta name="supported-color-schemes" content="light">
<title>{e(ed.subject)}</title>
<style>
body{{margin:0;padding:0;-webkit-text-size-adjust:100%;}} img{{display:block;border:0;}} a:focus{{outline:2px solid {STAR};}}
@media (max-width:560px){{
.pad{{padding-left:20px!important;padding-right:20px!important;}}
.lab{{display:block!important;width:auto!important;padding:11px 0 0!important;border-bottom:0!important;}}
.lab:empty{{padding:0!important;}}
.val{{display:block!important;padding-top:1px!important;}}
.sub{{display:inline!important;padding-left:8px!important;}}
.cal div:first-child{{font-size:16px!important;}}
.date{{font-size:38px!important;}}
}}
</style></head>
<body style="margin:0;padding:0;background:{GYPSUM};">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;">{e(ed.moon_line)} {e(lead.text)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="{GYPSUM}" style="background:{GYPSUM};"><tr><td align="center">
<table role="presentation" width="660" cellpadding="0" cellspacing="0" border="0" bgcolor="#ffffff" style="width:100%;max-width:660px;background:#ffffff;">
<tr><td bgcolor="{LAPIS}" style="background:{LAPIS};"><img src="{image_src}" width="660" alt="The Moon tonight: {e(ed.moon.name)}, {ed.moon.lit:.0%} lit" style="width:100%;max-width:660px;height:auto;color:{STAR};font:16px {SANS};"></td></tr>
<tr><td class="pad" align="center" bgcolor="{LAPIS}" style="background:{LAPIS};padding:0 40px 30px;">
<div style="font:18px/1.3 {SANS};color:#c3cbe0;">{d:%A}</div>
<h1 class="date" style="margin:2px 0 6px;font:normal 50px/1.05 {SERIF};color:#ffffff;">{day_month(d)} {d.year}</h1>
<div style="font:17px/1.4 {SANS};color:#c3cbe0;">{e(ed.moon_line)}</div>
<div style="width:60px;border-top:2px solid {STAR};margin:20px auto 16px;font-size:0;line-height:0;">&nbsp;</div>
<div style="font:bold 27px/1.2 {SERIF};color:{STAR};">{e(lead.title)}</div>
<div style="font:18px/1.45 {SANS};color:#ffffff;padding-top:7px;max-width:510px;margin:0 auto;">{e(lead_when + lead.text + lead_note)}</div>
</td></tr>
<tr><td class="pad" style="padding:22px 34px 2px;">
<h2 style="margin:0 0 4px;font:bold 23px/1.2 {SERIF};color:{INK};">Today in nine calendars</h2>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">{cells}</table></td></tr>
{_section("The sky over " + ed.place.name, LAPIS, sky)}
{_section("Faith", GREEN, _rows(without_lead(ed.faith), GREEN))}
{_section("Living traditions", GREEN, _rows(without_lead(ed.culture), GREEN))}
{_section("Gods of the ancient world", OCHRE, _rows(without_lead(_once_noted(ed.antiquity)), OCHRE), e(ed.ruler))}
{_section("On this day", LAPIS, hist) if hist else ""}
{_section("Coming up", OCHRE, ahead) if ahead else ""}
<tr><td class="pad" style="padding:24px 34px 30px;font:14px/1.5 {SANS};color:{SOFT};">
<div style="border-top:1px solid {LINE};padding-top:14px;">* Athens and Babylon counted from the first sight of the crescent. Their dates here are computed and can be off by a day. Egyptian feasts follow the later fixed calendar.
Jewish and Muslim days began at sunset last night. Roman feasts follow the Julian calendar, now 13 days behind ours. Historical events before 1582 keep the Julian day and month that historians quote, so Caesar is remembered on 15 March.<br>
Moon, Sun and planets are computed for {e(ed.place.name)}. Modern history is from Wikipedia, CC BY-SA 4.0, and only where two articles agree on the date.</div>
</td></tr></table></td></tr></table></body></html>"""
    return page


def _split(line: str) -> tuple[str, str]:
    a, _, b = line.partition(". ")
    return a, b


def _once_noted(items: list[Item]) -> list[Item]:
    """The footer explains reconstructed dates, so do not repeat the label on every row."""
    return [Item(i.tradition, i.title + ("*" if i.note and i.tradition in ("Athens", "Babylon") else ""), i.text, i.weight, i.deity, "", i.year, i.link) for i in items]


def text(ed: Edition) -> str:
    out = [f"{ed.day:%A}, {day_month(ed.day)} {ed.day.year}", ed.moon_line, "", ed.lead.title.upper(),
           (f"{year_label(ed.lead.year)}. " if ed.lead.year else "") + ed.lead.text]
    out += ["", "TODAY IN NINE CALENDARS"] + [f"  {n}: {v}" for n, v, _ in ed.calendars]
    out += ["", f"THE SKY OVER {ed.place.name.upper()}"] + [f"  {i.title}. {i.text}" for i in ed.sky] + [f"  {s}" for s in ed.sky_lines]
    for name, items in (("FAITH", ed.faith), ("LIVING TRADITIONS", ed.culture), ("GODS OF THE ANCIENT WORLD", ed.antiquity)):
        out += ["", name] + [f"  {i.tradition}: {i.title.rstrip('.')}. {i.text}" for i in items]
    out += ["", "ON THIS DAY"] + [f"  {year_label(i.year)}: {'' if i.tradition == 'History' else i.title.rstrip('.') + '. '}{i.text}{f' ({i.note})' if i.note else ''}" for i in ed.history]
    out += ["", "COMING UP"] + [f"  {w:%a} {w.day} {w:%b}: {i.title} ({i.tradition})" for w, i in ed.ahead]
    return tidy("\n".join(out)) + "\n"
