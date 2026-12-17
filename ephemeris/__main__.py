"""python -m ephemeris preview [YYYY-MM-DD]   writes out/YYYY-MM-DD.html and opens it
   python -m ephemeris send [YYYY-MM-DD]      emails it
   python -m ephemeris daily                  emails today's, unless it already went out"""
from __future__ import annotations

import base64
import os
import smtplib
import sys
import webbrowser
from datetime import date, datetime
from email.message import EmailMessage
from email.utils import formataddr, make_msgid
from pathlib import Path

from .core import load_place
from .edition import Edition, build
from .moonart import header
from .render import html, text

SENT = Path(__file__).resolve().parent.parent / "last-sent.txt"


def message(ed: Edition, image: bytes, sender: str, to: list[str]) -> EmailMessage:
    m = EmailMessage()
    m["Subject"], m["From"], m["To"] = ed.subject, formataddr(("Ephemeris", sender)), ", ".join(to)
    cid = make_msgid(domain="ephemeris.local")
    m.set_content(text(ed))
    m.add_alternative(html(ed, f"cid:{cid[1:-1]}"), subtype="html")
    m.get_payload()[1].add_related(image, "image", "jpeg", cid=cid, filename="moon.jpg", disposition="inline")
    return m


def send(ed: Edition, image: bytes) -> None:
    missing = [k for k in ("EMAIL_USER", "EMAIL_APP_PASSWORD") if not os.environ.get(k)]
    if missing:
        sys.exit(f"Missing: {', '.join(missing)}. See the setup steps in README.md.")
    user = os.environ["EMAIL_USER"]
    to = [a.strip() for a in (os.environ.get("EMAIL_TO") or user).split(",") if a.strip()]
    with smtplib.SMTP_SSL(os.environ.get("SMTP_HOST") or "smtp.gmail.com", 465, timeout=60) as s:
        s.login(user, os.environ["EMAIL_APP_PASSWORD"].replace(" ", ""))
        for one in to:  # separately, so subscribers never see each other
            s.send_message(message(ed, image, user, [one]))
    print(f"Sent '{ed.subject}' to {len(to)} reader(s)")


def main(argv: list[str]) -> None:
    command = argv[0] if argv else "preview"
    if command not in ("preview", "send", "daily"):
        sys.exit(__doc__)
    place = load_place()
    day = date.fromisoformat(argv[1]) if len(argv) > 1 and argv[1] else datetime.now(place.tz).date()
    if command == "daily" and SENT.exists() and SENT.read_text().strip() == str(day):
        return print(f"Already sent for {day}.")
    ed = build(day, place)
    image = header(ed.moon.angle, ed.moon.lit)
    if command == "send":
        return send(ed, image)
    if command == "daily":
        send(ed, image)
        SENT.write_text(f"{day}\n")
        return None
    out = Path("out")
    out.mkdir(exist_ok=True)
    f = out / f"{day}.html"
    f.write_text(html(ed, "data:image/jpeg;base64," + base64.b64encode(image).decode()), encoding="utf-8")
    f.with_suffix(".txt").write_text(text(ed), encoding="utf-8")
    print(f"{ed.subject}\n{f.resolve()}")
    if sys.stdout.isatty():
        webbrowser.open(f.resolve().as_uri())


if __name__ == "__main__":
    main(sys.argv[1:])
