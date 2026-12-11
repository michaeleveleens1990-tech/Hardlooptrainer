#!/usr/bin/env python3
"""Bepaal de hardloop-modus uit tijdstip en weekdag (Europe/Amsterdam).

Gebruik: python3 scripts/modus.py [--nu 2026-12-06T21:31]
Uitvoer: ochtend | donderdag | avond | avond-laat | week | zelfcontrole   (de dichtstbijzijnde geplande slot, max 90 min ernaast)
"""
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

# (weekdag of None = dagelijks, uur, minuut, modus); maandag = 0
SLOTS = [
    (None, 6, 33, "ochtend"),
    (3, 19, 31, "donderdag"),
    (None, 21, 31, "avond"),
    (2, 22, 31, "avond-laat"),
    (4, 22, 31, "avond-laat"),
    (6, 22, 31, "avond-laat"),
    (6, 20, 38, "week"),
    (4, 8, 47, "zelfcontrole"),
]
TOLERANTIE_MIN = 90


def bepaal(nu: datetime) -> str:
    beste, afstand = None, None
    for dag, uur, minuut, modus in SLOTS:
        if dag is not None and nu.weekday() != dag:
            continue
        d = abs((nu.hour * 60 + nu.minute) - (uur * 60 + minuut))
        if afstand is None or d < afstand:
            beste, afstand = modus, d
    if beste is None or afstand > TOLERANTIE_MIN:
        raise SystemExit("geen modus bij dit tijdstip; geef de modus expliciet op")
    return beste


if __name__ == "__main__":
    tz = ZoneInfo("Europe/Amsterdam")
    if "--nu" in sys.argv:
        nu = datetime.fromisoformat(sys.argv[sys.argv.index("--nu") + 1]).replace(tzinfo=tz)
    else:
        nu = datetime.now(tz)
    print(bepaal(nu))
