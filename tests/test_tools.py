"""Tests for rew_import.py, draw_plans.py and the proposal builder (skipped when a dependency is missing)."""
import importlib.util, json, math, os, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import rew_import as rw  # noqa: E402

def fake_rew(path, sep=" ", comma_decimal=False):
    with open(path, "w") as f:
        f.write("* Measurement data measured by REW\n* Freq(Hz) SPL(dB) Phase(degrees)\n")
        fr = 15.0
        while fr < 400:
            spl = 75 + 9 * math.exp(-((fr - 37.5) / 3) ** 2) - 12 * math.exp(-((fr - 94) / 4) ** 2)
            line = sep.join([f"{fr:.3f}", f"{spl:.2f}", "0.0"])
            f.write((line.replace(".", ",") if comma_decimal else line) + "\n"); fr *= 2 ** (1 / 48)

class REW(unittest.TestCase):
    def setUp(self): self.d = tempfile.mkdtemp()
    def tearDown(self): shutil.rmtree(self.d)
    def check(self, sep, cdec):
        p = os.path.join(self.d, "m.txt"); fake_rew(p, sep, cdec)
        s = rw.fr_summary(rw.read_fr(p), room=(4.572, 3.658, 3.048))
        kinds = {(e["type"], round(e["freq_hz"])) for e in s["peaks_and_dips"]}
        self.assertIn(("peak", 38), kinds); self.assertIn(("dip", 94), kinds)
        self.assertTrue(any("length n=1" in e.get("likely_mode", "") for e in s["peaks_and_dips"]))
    def test_space(self): self.check(" ", False)
    def test_comma(self): self.check(", ", False)
    def test_semicolon_decimal_comma(self): self.check(";", True)
    def test_rt60(self):
        p = os.path.join(self.d, "rt.txt")
        open(p, "w").write("Freq (Hz)\tT20 (s)\tT30 (s)\n500\t0.37\t0.38\n1000\t0.32\t0.33\n")
        self.assertAlmostEqual(rw.rt60_summary(rw.read_rt60(p))["mid_band_s"], 0.355, delta=0.01)
    def test_empty(self):
        p = os.path.join(self.d, "e.txt"); open(p, "w").write("* nothing\n")
        with self.assertRaises(ValueError): rw.read_fr(p)

@unittest.skipUnless(importlib.util.find_spec("matplotlib"), "matplotlib not installed")
class Plans(unittest.TestCase):
    def test_example(self):
        d = tempfile.mkdtemp()
        try:
            out = os.path.join(d, "p.pdf")
            r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "draw_plans.py"),
                                os.path.join(ROOT, "examples", "lobby-12x15ft", "room.json"), "-o", out], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            for f in (out, os.path.join(d, "p_floor.png"), os.path.join(d, "p_ceiling.png")): self.assertGreater(os.path.getsize(f), 10000)
        finally: shutil.rmtree(d)

def _node_docx():
    if not shutil.which("node"): return False
    return subprocess.run(["node", "-e", "require('docx')"], cwd=os.path.join(ROOT, "scripts", "proposal"), capture_output=True).returncode == 0

@unittest.skipUnless(_node_docx(), "node + docx not available")
class Proposal(unittest.TestCase):
    def test_example_totals(self):
        d = tempfile.mkdtemp()
        try:
            r = subprocess.run(["node", "build_proposal.js", os.path.join(ROOT, "examples", "lobby-12x15ft", "proposal.json"), os.path.join(d, "x.docx")],
                               cwd=os.path.join(ROOT, "scripts", "proposal"), capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            rep = json.loads(r.stdout[: r.stdout.rindex("]") + 1])
            first = rep[0]
            self.assertEqual(first["tier"], "The Top Tier")
            self.assertTrue(any("allIn" in x for x in rep))
        finally: shutil.rmtree(d)

if __name__ == "__main__":
    unittest.main()
