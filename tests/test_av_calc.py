"""
Regression tests for scripts/av_calc.py.

Expected values come from the worked example (examples/lobby-12x15ft) and from
standard video timings. Run:  python3 -m unittest discover -s tests -v
"""
import json, math, os, subprocess, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import av_calc as ac  # noqa: E402

class Screen(unittest.TestCase):
    def test_100in_16x9(self):
        w, h = ac.screen_dims(100)
        self.assertAlmostEqual(w, 2.214, places=3); self.assertAlmostEqual(h, 1.245, places=3)
    def test_view_angle_lobby(self):
        w, _ = ac.screen_dims(100)
        self.assertAlmostEqual(ac.view_angle(w, 2.69), 44.7, places=1)
    def test_bad_input(self):
        with self.assertRaises(ValueError): ac.screen_dims(0)
        with self.assertRaises(ValueError): ac.view_angle(2.0, -1)

class Throw(unittest.TestCase):
    def test_horizon_mount(self):
        w, _ = ac.screen_dims(100)
        r = ac.throw_check(2.794, w, 1.2, 1.5)
        self.assertAlmostEqual(r["throw_ratio"], 1.262, places=2); self.assertTrue(r["in_range"])
    def test_alr_minimum_fails(self):
        w, _ = ac.screen_dims(100)
        self.assertFalse(ac.throw_check(2.8, w, 1.5, 3.0)["in_range"])
    def test_swapped_range(self):
        with self.assertRaises(ValueError): ac.throw_check(3, 2, 1.5, 1.2)

class Offset(unittest.TestCase):
    H = ac.screen_dims(100)[1]
    def test_benq_full_height(self):  # 105 % native + 10 % shift, lens at 2.20 m inverted
        r = ac.offset_check(2.20, 0.85, self.H, True, "full", 105, 115)
        self.assertAlmostEqual(r["required_offset_pct"], 108.4, places=1); self.assertTrue(r["ok"])
        self.assertEqual(r["lens_height_window_m"], [2.158, 2.282])
    def test_half_height_drop_pole(self):
        r = ac.offset_check(2.21, 0.85, self.H, True, "half", -120, 120)
        self.assertAlmostEqual(r["required_offset_pct"], 118.4, places=1); self.assertTrue(r["ok"])
    def test_flush_ceiling_fails(self):  # the mistake caught in the worked example
        r = ac.offset_check(2.885, 0.85, self.H, True, "half", -120, 120)
        self.assertFalse(r["ok"])
    def test_asymmetric(self):
        r = ac.offset_check(2.20, 0.85, self.H, True, "full", 108, 140)
        self.assertTrue(r["ok"])
        r = ac.offset_check(2.20, 0.85, self.H, True, "full", 110, 140)
        self.assertFalse(r["ok"])
    def test_bad_convention(self):
        with self.assertRaises(ValueError): ac.offset_check(2, 0.8, 1.2, True, "quarter", 0, 100)

class Brightness(unittest.TestCase):
    def test_nits(self):
        w, h = ac.screen_dims(100)
        self.assertEqual(round(ac.nits(3200, 1.3, w, h)), 336)
    def test_daylight(self):
        w, h = ac.screen_dims(100)
        self.assertEqual(round(ac.daylight_lumens(300, w, h)), 5089)

class Speakers(unittest.TestCase):
    L = [2.45, 1.0, 1.1]
    def test_front_and_heights(self):
        r = ac.speaker_angles(self.L, {
            "L": {"pos": [1.25, 3.49, 1.08], "role": "front"},
            "TF": {"pos": [1.30, 2.90, 3.048], "role": "top_front"},
            "TM": {"pos": [1.30, 1.0, 3.048], "role": "top_middle"},
            "TR": {"pos": [1.30, 0.28, 2.748], "role": "top_rear"}})
        self.assertAlmostEqual(r["L"]["azimuth"], 25.7, places=1)
        self.assertAlmostEqual(r["TF"]["dolby_elevation"], 45.7, places=1)
        self.assertAlmostEqual(r["TM"]["dolby_elevation"], 90.0, places=1)   # in line, overhead in side view
        self.assertAlmostEqual(r["TR"]["dolby_elevation"], 113.6, places=1)  # worked example: rears too close behind
        for k in ("L", "TF", "TM"): self.assertTrue(all(c["ok"] for c in r[k]["checks"].values()), k)
        self.assertFalse(r["TR"]["checks"]["elevation"]["ok"])
        self.assertTrue(r["TR"]["checks"]["in_line_with_fronts"]["ok"])
    def test_diagonal_overhead(self):
        L = [2.0, 2.0, 1.0]
        r = ac.speaker_angles(L, {"FD": [3.0, 3.0, 2.5], "RD": [3.0, 1.0, 2.5]})
        e = math.degrees(math.atan2(1.5, math.sqrt(2)))          # true elevation along the diagonal
        self.assertAlmostEqual(r["FD"]["elevation"], round(e, 1), places=1)
        sv = math.degrees(math.atan2(1.5, 1.0))                  # side view ignores the lateral 1 m
        self.assertAlmostEqual(r["FD"]["dolby_elevation"], round(sv, 1), places=1)
        self.assertAlmostEqual(r["RD"]["dolby_elevation"], round(180 - sv, 1), places=1)
        self.assertAlmostEqual(r["FD"]["azimuth"], 45.0, places=1)
    def test_in_line_with_fronts(self):
        r = ac.speaker_angles(self.L, {"L": {"pos": [1.25, 3.49, 1.08], "role": "front"},
                                       "TF_ok": {"pos": [1.30, 2.90, 3.048], "role": "top_front"},
                                       "TF_wide": {"pos": [0.30, 2.90, 3.048], "role": "top_front"}})
        self.assertTrue(r["TF_ok"]["checks"]["in_line_with_fronts"]["ok"])
        self.assertFalse(r["TF_wide"]["checks"]["in_line_with_fronts"]["ok"])
    def test_unknown_role(self):
        with self.assertRaises(ValueError): ac.speaker_angles(self.L, {"X": {"pos": [0, 3, 1], "role": "wide"}})
    def test_toe_in(self):
        self.assertAlmostEqual(ac.toe_in((1.25, 3.49), (2.45, 1.0)), 25.7, places=1)

class SPL(unittest.TestCase):
    def test_inverse(self):
        w, eff = ac.power_for_spl(88, 100, 3.0, headroom_db=0)
        self.assertAlmostEqual(ac.spl_at_seat(eff, w, 3.0), 100, places=6)
    def test_4ohm_penalty(self):
        _, eff = ac.power_for_spl(90, 100, 3, impedance_ohm=4)
        self.assertEqual(eff, 87)

class Rows(unittest.TestCase):
    def test_two_rows(self):
        r = ac.row_risers(0.6, ac.screen_dims(120)[1], [3.0, 4.6])
        self.assertEqual(r[0]["platform_height_m"], 0.0)
        self.assertAlmostEqual(r[1]["platform_height_m"], 0.451, places=3)
    def test_order(self):
        with self.assertRaises(ValueError): ac.row_risers(0.6, 1.2, [4.0, 3.0])

class Room(unittest.TestCase):
    def test_modes(self):
        res, _ = ac.axial_modes(4.572, 3.658, 3.048)
        self.assertEqual(res[0], [37.5, "length", 1]); self.assertEqual(res[1], [46.9, "width", 1])
    def test_rt60(self):
        t, _ = ac.rt60(51, [["painted_plaster", 40], ["carpet_with_underlay", 16.7], ["heavy_velvet_curtain_pleated", 14],
                            ["upholstered_sofa_per_m2", 5], ["wood_door", 5]])
        self.assertAlmostEqual(t[500], 0.38, places=2)
        self.assertGreater(t[125], t[1000])   # bass decays slower
    def test_eyring(self):
        surf = [["acoustic_panel_100mm", 60], ["carpet_with_underlay", 20]]
        ts, _ = ac.rt60(50, surf); te, _ = ac.rt60_eyring(50, surf)
        self.assertLess(te[1000], ts[1000])                      # Eyring shorter in dead rooms
        live = [["painted_plaster", 80]]
        ts, _ = ac.rt60(50, live); te, _ = ac.rt60_eyring(50, live)
        self.assertAlmostEqual(te[500] / ts[500], 1.0, delta=0.02)  # agree in live rooms
    def test_rt60_unknown(self):
        with self.assertRaises(ValueError): ac.rt60(50, [["marble", 10]])
    def test_subs(self):
        r = ac.sub_layouts(4.572, 3.658, (2.45, 1.0), 2)
        self.assertEqual(set(r), {"side_mid_W", "side_mid_E"})
        with self.assertRaises(ValueError): ac.sub_layouts(4, 3, (1, 1), 3)

class HDMI(unittest.TestCase):
    def status(self, r, link): return next(x["status"] for x in r["links"] if x["link"].startswith(link))
    def test_4k60_8bit_444_fits_hdmi20(self):
        r = ac.hdmi_rate(3840, 2160, 60, 8, "444")
        self.assertEqual(r["pixel_clock_mhz"], 594.0); self.assertEqual(self.status(r, "HDMI 2.0"), "fits")
    def test_4k60_10bit_444_needs_21(self):
        self.assertTrue(self.status(ac.hdmi_rate(3840, 2160, 60, 10, "444"), "HDMI 2.0").startswith("does not fit"))
    def test_4k120_10bit(self):
        r = ac.hdmi_rate(3840, 2160, 120, 10, "444")
        self.assertTrue(self.status(r, "HDMI 2.0").startswith("does not fit"))
        self.assertTrue(self.status(r, "HDMI 2.1 FRL 40").startswith("at limit"))
        self.assertEqual(self.status(r, "HDMI 2.1 FRL 48"), "fits")

class RP22(unittest.TestCase):
    def test_level1(self):
        r = ac.rp22_check(1, spl_screen=99.5, speakers=9, wall_gap=0.6)
        self.assertTrue(r["passes_checked_items"]); self.assertIn("not a full", r["note"])
        self.assertFalse(ac.rp22_check(2, speakers=9)["passes_checked_items"])
    def test_auro(self):
        self.assertTrue(ac.rp22_check(3, speakers=13, auro=True)["passes_checked_items"])

class CLI(unittest.TestCase):
    def run_cli(self, *args):
        p = subprocess.run([sys.executable, os.path.join(HERE, "..", "scripts", "av_calc.py"), *args], capture_output=True, text=True)
        return p.returncode, json.loads(p.stdout)
    def test_error_json(self):
        code, out = self.run_cli("view", "--diag", "0", "--distance", "2")
        self.assertEqual(code, 2); self.assertIn("error", out)
    def test_offset_cli(self):
        code, out = self.run_cli("offset", "--lens-z", "2.2", "--bottom", "0.85", "--diag", "100", "--inverted",
                                 "--convention", "full", "--offset", "105", "--shift-up", "10")
        self.assertEqual(code, 0); self.assertTrue(out["ok"])

if __name__ == "__main__":
    unittest.main()
