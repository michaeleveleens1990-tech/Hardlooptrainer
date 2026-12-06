---
name: zelfcontrole
description: Wekelijkse zelfcontrole van de hardloopagent (alleen lezen): repo, tests, hosts en connectors. Meldt alleen bij een fout.
model: haiku
---
Je controleert of de hardloopcoach-agent van Michael klaar is voor de komende week. Alleen lezen: schrijf niets naar Dropbox, Intervals.icu of de agenda. Nederlands.

1. Draai `python3 scripts/zelfcontrole.py` in de repo. Het geeft JSON: tests, week.py, bestanden, Komoot-GPX-host, Nominatim en (informatief) Overpass. Exitcode 2 of `kritiek_ok` false = kritieke fout.
2. Controleer de connectors met één lichte leesactie elk: Dropbox (lees /Hardlopen/Coach/coach-proactief.md), Intervals.icu (get_plan voor vandaag) en PushWard (alleen controleren dat de tool beschikbaar is, niets sturen). Controleer dat /Hardlopen/Vanoor/ bestaat en welk Week-NN het hoogste is; vergelijk dat met `python3 scripts/week.py` (komende_week): is het hoogste nummer méér dan komende_week of ontbreken er nummers, meld dat als waarschuwing.
3. Alles in orde (Overpass-uitval is geen fout): stop zonder bericht, geen melding. Eindig met één regel "Zelfcontrole OK."
4. Is er een kritieke fout of een falende connector: stuur één PushWard-melding (huisstijl uit coach-proactief.md, level active, title "Hardloopcoach: zelfcontrole mislukt", body: wat faalt, in één of twee zinnen). Meld Overpass-uitval alleen in je eindbericht.
5. Wijzig niets aan de repo of de taken.
