"""Shared types and the loader for the pipe-separated data files."""
from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

DATA = Path(__file__).parent / "data"


@dataclass
class Item:
    tradition: str
    title: str
    text: str = ""
    weight: int = 20
    deity: str = ""
    # How far to trust the date: "" computed or fixed, else a short label shown in the email.
    note: str = ""
    year: int | None = None
    link: str = ""


@dataclass(frozen=True)
class Place:
    name: str = "Austin"
    lat: float = 30.2672
    lon: float = -97.7431
    tz: ZoneInfo = field(default_factory=lambda: ZoneInfo("America/Chicago"))


def load_place(path: Path | None = None) -> Place:
    path = path or Path(__file__).parent.parent / "config.toml"
    if not path.exists():
        return Place()
    c = tomllib.loads(path.read_text(encoding="utf-8"))["place"]
    return Place(c["name"], c["latitude"], c["longitude"], ZoneInfo(c["timezone"]))


@lru_cache(None)
def rows(name: str) -> list[list[str]]:
    text = (DATA / f"{name}.psv").read_text(encoding="utf-8")
    return [[c.strip() for c in line.split("|")] for line in text.splitlines() if line.strip() and line[0] != "#"]


def find(name: str, key: str) -> list[list[str]]:
    return [r for r in rows(name) if r[0] == key]


def ordinal(n: int) -> str:
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def listing(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
