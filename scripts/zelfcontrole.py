#!/usr/bin/env python3
"""Wekelijkse zelfcontrole van de hardloopagent (alleen lezen).

Draait de tests, week.py en bereikbaarheid van de externe hosts. Connectors (Dropbox, Intervals.icu,
PushWard) controleert de agent zelf met tools. Uitvoer: JSON; "kritiek_ok" is false als iets
essentieels faalt (tests, week.py, Komoot of Nominatim). Overpass is informatief: zonder Overpass
valt routecheck terug op Nominatim.
"""
import json
import time, os, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = "hardloopcoach-zelfcontrole/1.0"


def http(url, method="GET", data=None):
    try:
        req = urllib.request.Request(url, data=data, headers={"User-Agent": UA}, method=method)
        return urllib.request.urlopen(req, timeout=25).status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:
        return "fout: " + str(e)[:60]


def run(cmd):
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return p.returncode, (p.stdout + p.stderr)[-300:]


def main():
    res = {}
    rc, out = run([sys.executable, "-m", "unittest", "discover", "-s", "tests"])
    res["tests_ok"] = rc == 0
    if rc != 0:
        res["tests_uitvoer"] = out
    rc, out = run([sys.executable, "scripts/week.py"])
    res["week_py_ok"] = rc == 0
    res["bestanden_ok"] = all(os.path.exists(os.path.join(ROOT, f)) for f in (
        "CLAUDE.md", ".claude/agents/ochtendcheck.md", ".claude/agents/avondcontrole.md",
        ".claude/agents/donderdagcheck.md", ".claude/agents/weekplan.md", "scripts/routecheck.py"))
    res["komoot_gpx_http"] = http("https://mcp.main.komoot.net/")  # host bereikbaar; echte GPX-paden zijn per planning uniek
    # Nominatim limiteert per seconde (629/429): een rate-limit is geen storing, dus een paar keer opnieuw proberen.
    for poging in range(4):
        res["nominatim_http"] = http("https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=52.13666&lon=5.03709&zoom=17")
        if res["nominatim_http"] not in (429, 629):
            break
        time.sleep(6)
    res["overpass_http_informatief"] = http("https://overpass.private.coffee/api/status")
    res["kritiek_ok"] = (res["tests_ok"] and res["week_py_ok"] and res["bestanden_ok"]
                         and res["komoot_gpx_http"] == 200 and res["nominatim_http"] == 200)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit(0 if res["kritiek_ok"] else 2)


if __name__ == "__main__":
    main()
