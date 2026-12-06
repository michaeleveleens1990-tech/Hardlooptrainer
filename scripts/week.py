#!/usr/bin/env python3
"""Weeknummer, datums en einddatum-guard voor de hardloopagent (Europe/Amsterdam).

Gebruik: python3 scripts/week.py [--nu 2026-12-06]
Uitvoer (JSON): vandaag, na_wedstrijd, dagen_tot_wedstrijd, komende_week (NN), week_klaarzetten,
maandag..zondag van de komende week, en labels "Wo 09/12" voor de standaarddagen.

Regel: de zondagrun van 22-11-2026 zette Week-02 klaar, 29-11 Week-03, 06-12 Week-04, ...
dus NN = (zondag - 15-11-2026) / 7 + 1. Na de wedstrijd (zo 24-1-2027) wordt niets meer klaargezet.
"""
import json, sys
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

EERSTE_ZONDAG = date(2026, 11, 15)   # Week-01
WEDSTRIJD = date(2027, 1, 24)
DAGEN = ["Ma", "Di", "Wo", "Do", "Vr", "Za", "Zo"]


def label(d):
    return f"{DAGEN[d.weekday()]} {d.day:02d}/{d.month:02d}"


def bereken(vandaag):
    # eerstvolgende zondag (vandaag als het zondag is)
    zondag = vandaag + timedelta(days=(6 - vandaag.weekday()) % 7)
    nn = (zondag - EERSTE_ZONDAG).days // 7 + 1
    maandag = zondag + timedelta(days=1)          # komende week: ma t/m zo
    komende = [maandag + timedelta(days=i) for i in range(7)]
    return {
        "vandaag": vandaag.isoformat(),
        "dagen_tot_wedstrijd": (WEDSTRIJD - vandaag).days,
        "na_wedstrijd": vandaag > WEDSTRIJD,
        "komende_week": f"{nn:02d}",
        "week_klaarzetten": maandag <= WEDSTRIJD and vandaag <= WEDSTRIJD,
        "week_start": maandag.isoformat(),
        "week_einde": komende[-1].isoformat(),
        "label_wo": label(komende[2]),
        "label_vr": label(komende[4]),
        "label_zo": label(komende[6]),
    }


if __name__ == "__main__":
    if "--nu" in sys.argv:
        d = date.fromisoformat(sys.argv[sys.argv.index("--nu") + 1])
    else:
        d = datetime.now(ZoneInfo("Europe/Amsterdam")).date()
    print(json.dumps(bereken(d), ensure_ascii=False, indent=1))
