import math, os, sys, unittest
from datetime import date, datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import routecheck, week, modus  # noqa: E402

LAT0, LON0 = routecheck.START


def gpx_from(points):
    trk = "".join(f'<trkpt lat="{a:.6f}" lon="{b:.6f}"><ele>1</ele></trkpt>' for a, b in points)
    return f'<gpx><metadata><name>x</name></metadata><trk><name>x</name><trkseg>{trk}</trkseg></trk></gpx>'


def circle(radius_m, start=(LAT0, LON0), n=400, laps=1):
    # cirkel die in het startpunt begint en eindigt
    dlat = radius_m / 111320.0
    dlon = radius_m / (111320.0 * math.cos(math.radians(LAT0)))
    cy, cx = start[0] + dlat, start[1]
    out = []
    for i in range(n * laps + 1):
        t = 2 * math.pi * i / n
        out.append((cy - dlat * math.cos(t), cx + dlon * math.sin(t)))
    return out


class RouteCheck(unittest.TestCase):
    def test_goede_lus(self):
        r = 1600 / (2 * math.pi)  # ~1,6 km omtrek -> kies 3 km
        r = 3000 / (2 * math.pi)
        res, _, _ = routecheck.analyse(gpx_from(circle(r)), 3.0)
        self.assertTrue(res["ok"], res)

    def test_verkeerde_afstand(self):
        res, _, _ = routecheck.analyse(gpx_from(circle(3000 / (2 * math.pi))), 5.0)
        self.assertFalse(res["afstand_ok"])

    def test_start_op_marco_pololaan(self):
        fout = (52.1385, 5.0355)
        res, _, _ = routecheck.analyse(gpx_from(circle(3000 / (2 * math.pi), start=fout)), 3.0)
        self.assertFalse(res["start_eind_ok"])

    def test_twee_rondjes_is_zelfoverlap(self):
        res, _, _ = routecheck.analyse(gpx_from(circle(3000 / (2 * math.pi), laps=2)), 6.0)
        self.assertFalse(res["zelfoverlap_ok"], res)

    def test_afstand_is_echte_polylinelengte(self):
        # cirkel met bekende omtrek: polyline van 400 punten ligt binnen 0,1% van 2*pi*r
        r = 5000 / (2 * math.pi)
        _, _, total = routecheck.analyse(gpx_from(circle(r)), 5.0)
        self.assertAlmostEqual(total / 1000, 5.0, delta=0.01)

    def test_overlap_boven_30_wijst_niet_af(self):
        g = gpx_from(circle(3000 / (2 * math.pi)))
        res, _, _ = routecheck.analyse(g, 3.0, [("zelfde", g)])
        self.assertTrue(res["overlap_boven_30"])
        self.assertTrue(res["ok"])

    def test_ele_weg_en_naam(self):
        g = routecheck.clean(gpx_from(circle(100)), "Wo 09/12 · route 3 km")
        self.assertNotIn("<ele>", g)
        self.assertIn("<name>Wo 09/12 · route 3 km</name>", g)

    def test_overlap_met_zichzelf(self):
        g = gpx_from(circle(3000 / (2 * math.pi)))
        res, _, _ = routecheck.analyse(g, 3.0, [("zelfde", g)])
        self.assertTrue(res["overlap_boven_30"])


def lijn(lat, lon0, lon1, n=60):
    return [(lat, lon0 + (lon1 - lon0) * i / n) for i in range(n + 1)]


class Wegen(unittest.TestCase):
    """Offline test van beoordeel_wegen met synthetische OSM-ways (geen netwerk)."""
    LAT = 52.14

    def route(self, lat, lon0=5.03, lon1=5.045):
        pts = lijn(lat, lon0, lon1, 300)
        rs, _ = routecheck.resample(pts)
        return rs

    def test_fietspad_naast_primary_is_ok(self):
        d = 8 / 110540.0          # fietspad 8 m ten noorden van de hoofdweg
        ways = [{"highway": "primary", "name": "Hoofdweg", "geometry": lijn(self.LAT, 5.02, 5.055)},
                {"highway": "cycleway", "name": "", "geometry": lijn(self.LAT + d, 5.02, 5.055)}]
        r = routecheck.beoordeel_wegen(self.route(self.LAT + d), ways)
        self.assertFalse(r["afkeuren"], r)

    def test_lopen_op_primary_wordt_afgekeurd(self):
        ways = [{"highway": "primary", "name": "Hoofdweg", "geometry": lijn(self.LAT, 5.02, 5.055)}]
        r = routecheck.beoordeel_wegen(self.route(self.LAT), ways)
        self.assertTrue(r["afkeuren"], r)

    def test_korte_kruising_is_ok(self):
        # route kruist een primary in ~30 m
        ways = [{"highway": "primary", "name": "Kruising",
                 "geometry": [(self.LAT - 0.001, 5.0375), (self.LAT + 0.001, 5.0375)]}]
        r = routecheck.beoordeel_wegen(self.route(self.LAT), ways)
        self.assertFalse(r["afkeuren"], r)

    def test_trunk_wordt_snel_afgekeurd(self):
        ways = [{"highway": "trunk_link", "name": "", "geometry": lijn(self.LAT, 5.0360, 5.0368, 10)}]
        r = routecheck.beoordeel_wegen(self.route(self.LAT), ways)
        self.assertTrue(r["afkeuren"], r)


class Nominatim(unittest.TestCase):
    def test_primary_is_alleen_waarschuwing(self):
        r = routecheck.beoordeel_nominatim([(0, "residential"), (350, "primary"), (700, "primary"), (1050, "cycleway")])
        self.assertFalse(r["afkeuren"])
        self.assertEqual(r["primary_punten"], 2)

    def test_snelweg_en_trunk_link_wijzen_af(self):
        self.assertTrue(routecheck.beoordeel_nominatim([(0, "motorway")])["afkeuren"])
        self.assertTrue(routecheck.beoordeel_nominatim([(0, "trunk_link")])["afkeuren"])


class Week(unittest.TestCase):
    def test_week04_op_6_december(self):
        w = week.bereken(date(2026, 12, 6))
        self.assertEqual(w["komende_week"], "04")
        self.assertEqual(w["label_wo"], "Wo 09/12")
        self.assertTrue(w["week_klaarzetten"])

    def test_week03_en_02(self):
        self.assertEqual(week.bereken(date(2026, 11, 29))["komende_week"], "03")
        self.assertEqual(week.bereken(date(2026, 11, 22))["komende_week"], "02")

    def test_wedstrijdweek_en_daarna(self):
        w = week.bereken(date(2027, 1, 17))
        self.assertEqual(w["komende_week"], "10")
        self.assertTrue(w["week_klaarzetten"])
        w = week.bereken(date(2027, 1, 24))
        self.assertFalse(w["week_klaarzetten"])
        self.assertFalse(w["na_wedstrijd"])
        self.assertTrue(week.bereken(date(2027, 1, 25))["na_wedstrijd"])


class Modus(unittest.TestCase):
    tz = ZoneInfo("Europe/Amsterdam")

    def test_vier_slots(self):
        c = lambda y, m, d, h, mi: modus.bepaal(datetime(y, m, d, h, mi, tzinfo=self.tz))
        self.assertEqual(c(2026, 12, 7, 6, 33), "ochtend")
        self.assertEqual(c(2026, 12, 10, 19, 31), "donderdag")
        self.assertEqual(c(2026, 12, 8, 21, 31), "avond")
        self.assertEqual(c(2026, 12, 6, 20, 38), "week")
        self.assertEqual(c(2026, 12, 11, 8, 47), "zelfcontrole")

    def test_avond_laat_op_trainingsdag(self):
        c = lambda y, m, d, h, mi: modus.bepaal(datetime(y, m, d, h, mi, tzinfo=self.tz))
        self.assertEqual(c(2026, 12, 11, 22, 31), "avond-laat")
        self.assertEqual(c(2026, 12, 10, 22, 31), "avond")

    def test_geen_modus_midden_op_de_dag(self):
        with self.assertRaises(SystemExit):
            modus.bepaal(datetime(2026, 12, 8, 13, 0, tzinfo=self.tz))


if __name__ == "__main__":
    unittest.main()
