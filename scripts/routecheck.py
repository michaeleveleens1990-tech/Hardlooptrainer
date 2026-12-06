#!/usr/bin/env python3
"""Controleer en maak een Komoot-GPX schoon volgens coach-routes-v2.md.

Gebruik:
  python3 scripts/routecheck.py <gpx-url-of-bestand> --target-km 10 \
      --name "Wo 25/11 · route 10 km" --out WNN-1-Wo-....gpx [--roads] [--others a.gpx b.gpx]

Doet: downloaden, <ele> verwijderen, track-naam zetten, afstand, start/eind (<=30 m van
52.13666,5.03709), zelfoverlap (<=10%), overlap met andere routes van de week,
en met --roads het wegtype per ~350 m via Nominatim (1 verzoek/sec).
Uitvoer: JSON met "ok" en per controle de uitkomst.
"""
import argparse, json, math, re, sys, time, urllib.request, urllib.parse

START = (52.13666, 5.03709)
UA = "hardloopcoach-routecheck/1.0"


def hav(a, b):
    R = 6371000.0
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def load(src):
    if re.match(r"https?://", src):
        req = urllib.request.Request(src, headers={"User-Agent": UA})
        return urllib.request.urlopen(req, timeout=60).read().decode("utf-8")
    return open(src, encoding="utf-8").read()


def points(gpx):
    return [(float(a), float(b)) for a, b in re.findall(r'<trkpt lat="([-\d.]+)" lon="([-\d.]+)"', gpx)]


def clean(gpx, name):
    gpx = re.sub(r"<ele>.*?</ele>", "", gpx)
    if name:
        esc = name.replace("&", "&amp;").replace("<", "&lt;")
        gpx = re.sub(r"<name>.*?</name>", f"<name>{esc}</name>", gpx)
    return gpx


def resample(pts, step=10.0):
    """Punten elke `step` meter langs de echte polyline; totaal = som van de segmenten."""
    out, cum, nxt = [(pts[0], 0.0)], 0.0, step
    for a, b in zip(pts, pts[1:]):
        seg = hav(a, b)
        if seg == 0:
            continue
        while nxt <= cum + seg:
            f = (nxt - cum) / seg
            out.append(((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f), nxt))
            nxt += step
        cum += seg
    return out, cum


def self_overlap(rs, total):
    idx = [i for i, (_, c) in enumerate(rs) if 500 <= c <= total - 500]
    hit = 0
    for i in idx:
        pi, ci = rs[i]
        for j, (pj, cj) in enumerate(rs):
            if cj - ci > 400 and hav(pi, pj) <= 20:
                hit += 1
                break
    return 100.0 * hit / max(1, len(idx))


def overlap_with(rs, other):
    if not other:
        return 0.0
    o = [p for p, _ in other]
    hit = sum(1 for p, _ in rs if any(hav(p, q) <= 20 for q in o))
    return 100.0 * hit / len(rs)


def roads_nominatim(rs):
    seq, nxt = [], 0.0
    for p, c in rs:
        if c >= nxt:
            q = urllib.parse.urlencode({"format": "jsonv2", "lat": f"{p[0]:.6f}", "lon": f"{p[1]:.6f}", "zoom": 17})
            req = urllib.request.Request("https://nominatim.openstreetmap.org/reverse?" + q, headers={"User-Agent": UA})
            try:
                d = json.loads(urllib.request.urlopen(req, timeout=30).read())
                t = d.get("type") or d.get("category") or "?"
            except Exception as e:
                t = "fout:" + str(e)[:40]
            seq.append((round(c), t))
            nxt += 350
            time.sleep(1.05)
    return beoordeel_nominatim(seq)


def beoordeel_nominatim(seq):
    """seq = [(afstand_m, wegtype)]. Afkeuren: snelweg/autoweg/_link. Primary: alleen melden
    (Komoot plant in het hardloopprofiel niet bewust over autowegen; besluit Michael 6-12-2026)."""
    bad = [s for s in seq if s[1] in ("motorway", "trunk", "motorway_link", "trunk_link", "primary_link")]
    prim = [s for s in seq if s[1] == "primary"]
    return {"punten": seq, "afkeuren": bool(bad), "slecht": bad,
            "waarschuwing_primary": [{"afstand_m": a} for a, _ in prim],
            "primary_punten": len(prim), "bron": "nominatim"}


HOOFD = ("motorway", "trunk", "primary")
OVERPASS = ["https://overpass.private.coffee/api/interpreter",
            "https://overpass-api.de/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter"]
RIJ_STEP = 20.0          # meter tussen controlepunten
MIN_PRIMARY_M = 200      # aaneengesloten stuk waar primary het dichtst bij ligt -> afkeuren
MIN_AUTOWEG_M = 40       # motorway/trunk (en _link): al bij kort stuk afkeuren


def _proj(lat0):
    kx = 111320.0 * math.cos(math.radians(lat0))
    return lambda p: ((p[1]) * kx, p[0] * 110540.0)


def _dist_pt_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    t = 0.0 if l2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def beoordeel_wegen(rs, ways):
    """Pure beoordeling: voor elk routepunt de dichtstbijzijnde weg (OSM-way); stukken waar dat
    een hoofdweg is, worden aaneengesloten geteld. ways = [{"highway":..,"name":..,"geometry":[(lat,lon),..]}]"""
    if not rs:
        return {"afkeuren": False, "runs": [], "bron": "overpass"}
    proj = _proj(rs[0][0][0])
    segs = []
    for w in ways:
        g = [proj(p) for p in w["geometry"]]
        for a, b in zip(g, g[1:]):
            segs.append((w["highway"], w.get("name", ""), a, b))
    samples, nxt = [], 0.0
    for p, c in rs:
        if c >= nxt:
            samples.append((p, c))
            nxt += RIJ_STEP
    runs, cur = [], None
    for p, c in samples:
        px, py = proj(p)
        best, bt, bn = None, None, ""
        for hw, nm, a, b in segs:
            d = _dist_pt_seg(px, py, a[0], a[1], b[0], b[1])
            if best is None or d < best:
                best, bt, bn = d, hw, nm
        # alleen als de weg echt vlakbij ligt (<=15 m); anders onbekend
        base = bt.replace("_link", "") if bt else None
        hoofd = best is not None and best <= 15 and base in HOOFD
        if hoofd:
            if cur and cur["type"] == bt:
                cur["einde"] = c
            else:
                cur = {"type": bt, "naam": bn, "start": c, "einde": c}
                runs.append(cur)
        else:
            cur = None
    bad = []
    for r in runs:
        lengte = r["einde"] - r["start"] + RIJ_STEP
        r["lengte_m"] = round(lengte)
        autoweg = r["type"].endswith("_link") or r["type"] in ("motorway", "trunk")
        if (autoweg and lengte >= MIN_AUTOWEG_M) or (r["type"] == "primary" and lengte >= MIN_PRIMARY_M):
            bad.append(r)
    return {"afkeuren": bool(bad), "slecht": bad, "hoofdweg_stukken": runs, "bron": "overpass"}


def roads_overpass(rs):
    # polyline om de ~50 m, query alle highway-ways binnen 15 m
    pl = [p for p, c in rs][::5]
    coords = ",".join(f"{a:.6f},{b:.6f}" for a, b in pl)
    q = f'[out:json][timeout:90];way(around:15,{coords})["highway"];out tags geom;'
    last = None
    for url in OVERPASS:
        for _ in range(2):
            try:
                req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": q}).encode(),
                                             headers={"User-Agent": UA})
                d = json.loads(urllib.request.urlopen(req, timeout=120).read())  # foutpagina's zijn geen JSON
                ways = [{"highway": e["tags"].get("highway", ""), "name": e["tags"].get("name", ""),
                         "geometry": [(g["lat"], g["lon"]) for g in e.get("geometry", [])]}
                        for e in d.get("elements", []) if e.get("type") == "way"]
                r = beoordeel_wegen(rs, ways)
                r["aantal_ways"] = len(ways)
                r["server"] = url.split("/")[2]
                return r
            except Exception as e:  # netwerk, drukte of kapotte server: volgende poging/server
                last = f"{url.split('/')[2]}: {str(e)[:60]}"
                time.sleep(3)
    raise RuntimeError(last)


def roads(rs):
    try:
        return roads_overpass(rs)
    except Exception as e:
        r = roads_nominatim(rs)
        r["bron"] = "nominatim (terugval: overpass faalde: %s)" % e
        return r


def analyse(gpx, target_km, others=()):
    """Pure controle op GPX-tekst (geen netwerk). Geeft dict met uitkomsten."""
    pts = points(gpx)
    if len(pts) < 10:
        return {"ok": False, "fout": "geen track gevonden"}, None, 0.0
    rs, total = resample(pts)
    res = {"afstand_km": round(total / 1000, 2)}
    res["afstand_ok"] = abs(total / 1000 - target_km) <= 0.5
    ds, de = hav(pts[0], START), hav(pts[-1], START)
    res["start_eind_m"] = [round(ds), round(de)]
    res["start_eind_ok"] = ds <= 30 and de <= 30
    res["zelfoverlap_pct"] = round(self_overlap(rs, total), 1)
    res["zelfoverlap_ok"] = res["zelfoverlap_pct"] <= 10
    ov = {}
    for name, other_gpx in others:
        orgs, _ = resample(points(other_gpx))
        ov[name] = round(overlap_with(rs, orgs), 1)
    res["overlap_andere_routes_pct"] = ov
    res["overlap_boven_30"] = any(v > 30 for v in ov.values())  # alleen melden in README, geen afkeuring
    res["ok"] = res["afstand_ok"] and res["start_eind_ok"] and res["zelfoverlap_ok"]
    return res, rs, total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--target-km", type=float, required=True)
    ap.add_argument("--name")
    ap.add_argument("--out")
    ap.add_argument("--roads", action="store_true")
    ap.add_argument("--others", nargs="*", default=[])
    a = ap.parse_args()

    gpx = clean(load(a.src), a.name)
    res, rs, total = analyse(gpx, a.target_km, [(f, load(f)) for f in a.others])
    if rs is None:
        print(json.dumps(res)); sys.exit(1)
    ok = res["ok"]
    if a.roads:
        r = roads(rs)
        res["wegen"] = r
        ok = ok and not r["afkeuren"]
    res["ok"] = ok
    if a.out:
        open(a.out, "w", encoding="utf-8").write(gpx)
        res["geschreven"] = a.out
    print(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit(0 if ok else 2)


if __name__ == "__main__":
    main()
