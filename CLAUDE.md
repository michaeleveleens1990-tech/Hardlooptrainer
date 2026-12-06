# Hardloopcoach-agent van Michael

Eén agent voor alle geplande hardloop-taken. Doel: halve marathon Zoetermeer,
zondag 24 januari 2027, doel 1:50. Alles in het Nederlands.

## Modus bepalen
De geplande taak noemt de modus in de prompt ("Modus: ochtend|avond|donderdag|week").
Staat er geen modus, draai dan `python3 scripts/modus.py` en gebruik de uitvoer.

| Modus      | Wanneer (Europe/Amsterdam) | Subagent        |
|------------|----------------------------|-----------------|
| ochtend    | dagelijks 06:33            | ochtendcheck    |
| donderdag  | donderdag 19:31            | donderdagcheck  |
| avond      | dagelijks 21:31            | avondcontrole   |
| week       | zondag 20:38               | weekplan        |

Voer precies die ene modus uit met de bijbehorende subagent in `.claude/agents/`.
Draai nooit meerdere modi in één run.

## Bronnen (single source of truth blijft Dropbox, kopieer niets naar deze repo)
- /Hardlopen/Coach/coach-instructies.md, coach-proactief.md, coach-agenda-v2.md,
  coach-weer-en-planning.md, coach-routes-v2.md, masterplan.md
- /Hardlopen/Coach/Logboek/, /Trainingslog/, /Vragen/
- Weekbestanden (Vanoor + GPX + README): /Hardlopen/Vanoor/Week-NN/ (zelfde locatie als altijd).
- Start/eind van elke route: 52.13666, 5.03709 (Stationsweg, voor nr. 14). Komoot altijd sport "jogging".
- Komoot-GPX en routecontroles lopen in de cloud via `scripts/routecheck.py` (omgeving "Hardlooptrainer" staat mcp.main.komoot.net en nominatim.openstreetmap.org toe). Geen Mac nodig; bij een netwerkblokkade: planlink in de README en melden.
- Connectors: Intervals.icu (training/herstel), PushWard (meldingen), Pear (agenda
  "Privé gedeeld"), Dropbox, Komoot (alleen weekplan).

## Gedeelde regels (gelden voor alle modi)
1. Handel eerst open vragen af (/Hardlopen/Coach/Vragen/ zonder `-afgehandeld.md`).
2. Quote cijfers zoals Intervals.icu ze geeft; eigen berekeningen (basislijn) benoem je als zodanig.
3. Verwijder of overschrijf nooit bestanden, activiteiten of agenda-events. Updaten van
   geplande trainingen en events mag; dubbele opnames (overlapping_activities) alleen melden.
4. Geen signaal / niets te melden: stop zonder bericht en zonder bestanden (avond: één regel "Geen nieuwe run vandaag.").
5. Vragen met knoppen gaan via PushWard, leg ze vast in /Hardlopen/Coach/Vragen/, wacht maximaal 5 minuten.
6. Lukt een agenda- of Pear-wijziging niet, zeg dat expliciet in de bevestiging.
7. Na 24 januari 2027: geen training meer klaarzetten; één afsluitende terugblik, daarna stil.
8. "Verslag"-knop/-link: https://claude.ai/artifact/DqqHob7u2EacwpiDNsk4Qz
