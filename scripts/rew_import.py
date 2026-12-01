#!/usr/bin/env python3
"""
rew_import.py - read Room EQ Wizard (REW) text exports and summarise them.

    # frequency response (File > Export > Export measurement as text)
    python3 scripts/rew_import.py fr seat_middle.txt seat_east.txt --room 4.572 3.658 3.048

    # decay times: any text/CSV table with a frequency column and T20/T30/EDT columns
    python3 scripts/rew_import.py rt60 rt60_export.txt

The parser is deliberately tolerant: lines starting with '*', '#' or text headers are
skipped, separators may be spaces, tabs, commas or semicolons, and a decimal comma
is accepted when the separator is not a comma. Column order for FR is assumed to be
frequency, SPL[, phase]. For RT60 the header row is used to find the columns.

FR summary (default 20-200 Hz, where room modes dominate):
  - average level, spread (max - min) and standard deviation in the band
  - peaks / dips more than --threshold dB from the band's median level
  - each peak matched to the nearest axial mode when --room is given
  - with several files: seat-to-seat variation per 1/3-octave band
Use it to decide sub placement, then let the AVR's room correction cut peaks.
Do not try to fill deep, narrow dips with EQ - move the seat or the sub instead.
"""
import argparse, json, math, os, re, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from av_calc import axial_modes  # noqa: E402

NUM = re.compile(r"^[+-]?(\d+([.,]\d*)?|[.,]\d+)([eE][+-]?\d+)?$")

def _split(line):
    """Returns (tokens, comma_is_decimal)."""
    line = line.strip()
    for sep in (";", "\t"):
        if sep in line: return [t.strip() for t in line.split(sep) if t.strip()], True
    if "," in line:
        # comma-separated values unless commas sit between digits with spaces as separators
        if re.search(r"\d,\d", line) and " " in line and "," not in line.replace(" ", "").split(",")[0][-1:]:
            toks = line.split()
            if all(NUM.match(t) for t in toks): return toks, True
        return [t for t in re.split(r"\s*,\s*|\s+", line) if t], False
    return line.split(), False

def read_table(path):
    """Returns (header_tokens or None, rows of floats)."""
    header, rows = None, []
    with open(path, encoding="utf-8", errors="replace") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith(("*", "#", "//")): continue
            toks, cdec = _split(line)
            if toks and all(NUM.match(t) for t in toks):
                try: rows.append([float(t.replace(",", ".")) if cdec else float(t) for t in toks])
                except ValueError: pass
            elif not rows:
                header = toks
    if not rows: raise ValueError(f"{path}: no numeric rows found")
    return header, rows

def read_fr(path):
    _, rows = read_table(path)
    pts = sorted((r[0], r[1]) for r in rows if len(r) >= 2 and r[0] > 0)
    if len(pts) < 10: raise ValueError(f"{path}: too few frequency points")
    return pts

def _interp(pts, f):
    if f <= pts[0][0]: return pts[0][1]
    if f >= pts[-1][0]: return pts[-1][1]
    lo, hi = 0, len(pts) - 1
    while hi - lo > 1:
        m = (lo + hi) // 2
        if pts[m][0] <= f: lo = m
        else: hi = m
    (f0, a), (f1, b) = pts[lo], pts[hi]
    t = math.log(f / f0) / math.log(f1 / f0)
    return a + t * (b - a)

def _grid(fmin, fmax, ppo=48):
    n = int(math.log2(fmax / fmin) * ppo) + 1
    return [fmin * 2 ** (i / ppo) for i in range(n)]

def smooth(pts, f, frac=3):
    """Power-average over a 1/frac-octave window centred on f."""
    lo, hi = f * 2 ** (-0.5 / frac), f * 2 ** (0.5 / frac)
    vals = [10 ** (_interp(pts, x) / 10) for x in _grid(lo, hi, 96)]
    return 10 * math.log10(sum(vals) / len(vals))

def fr_summary(pts, fmin=20.0, fmax=200.0, threshold=6.0, room=None):
    if fmin <= 0 or fmax <= fmin: raise ValueError("need 0 < fmin < fmax")
    g = _grid(fmin, fmax)
    lv = [_interp(pts, f) for f in g]
    ref = statistics.median(lv)                 # robust reference level for the band
    dev = [a - ref for a in lv]
    events = []
    for i in range(1, len(g) - 1):
        if (dev[i] >= threshold and dev[i] >= dev[i - 1] and dev[i] >= dev[i + 1]) or \
           (dev[i] <= -threshold and dev[i] <= dev[i - 1] and dev[i] <= dev[i + 1]):
            events.append({"type": "peak" if dev[i] > 0 else "dip", "freq_hz": round(g[i], 1), "deviation_db": round(dev[i], 1)})
    if room:
        modes, _ = axial_modes(*room, fmax=fmax * 1.1)
        for e in events:
            m = min(modes, key=lambda m: abs(math.log(m[0] / e["freq_hz"])))
            if abs(m[0] - e["freq_hz"]) / e["freq_hz"] < 0.06:
                e["likely_mode"] = f"{m[1]} n={m[2]} ({m[0]} Hz)"
    return {"band_hz": [fmin, fmax], "median_db": round(ref, 1), "mean_db": round(statistics.fmean(lv), 1),
            "spread_db": round(max(lv) - min(lv), 1), "stdev_db": round(statistics.pstdev(lv), 1),
            "peaks_and_dips": events}

def seat_variation(curves, fmin=20.0, fmax=200.0):
    """Per 1/3-octave band: max - min smoothed level across seats."""
    bands = []; f = 25.0
    while f <= fmax:
        if f >= fmin: bands.append(f)
        f *= 2 ** (1 / 3)
    out = {}
    for b in bands:
        vals = [smooth(c, b, 3) for c in curves]
        out[str(round(b))] = round(max(vals) - min(vals), 1)
    worst = max(out.values()) if out else 0
    return {"seat_spread_db_by_band": out, "worst_db": worst,
            "verdict": "even" if worst <= 6 else ("uneven - try another sub position or a second sub" if worst <= 12 else "very uneven - sub placement or seat position needs work")}

def read_rt60(path):
    header, rows = read_table(path)
    if not header: raise ValueError(f"{path}: needs a header row naming the columns (e.g. Freq, T20, T30)")
    h = [t.lower() for t in header]
    fcol = next((i for i, t in enumerate(h) if t.startswith(("freq", "band", "hz"))), 0)
    cols = {name: next((i for i, t in enumerate(h) if t.startswith(key)), None)
            for name, key in (("t20", "t20"), ("t30", "t30"), ("edt", "edt"), ("topt", "topt"))}
    cols = {k: v for k, v in cols.items() if v is not None}
    if not cols: raise ValueError(f"{path}: no T20/T30/EDT/Topt column in header {header}")
    out = {}
    for r in rows:
        if len(r) <= max([fcol] + list(cols.values())): continue
        out[str(int(round(r[fcol])))] = {k: round(r[i], 3) for k, i in cols.items()}
    return out

def rt60_summary(table):
    key = next((k for k in ("t30", "t20", "topt", "edt") if all(k in v for v in table.values())), None)
    mids = [v[key] for f, v in table.items() if 400 <= int(f) <= 1100] if key else []
    m = statistics.fmean(mids) if mids else None
    verdict = None
    if m is not None:
        verdict = "very dead" if m < 0.2 else "target (0.2-0.4 s)" if m <= 0.4 else "lively - add absorption" if m <= 0.6 else "echoey - treat first"
    return {"metric": key, "mid_band_s": round(m, 2) if m else None, "verdict": verdict,
            "note": "Below ~200 Hz decay is modal; judge bass by the FR plot and waterfall, not RT60."}

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest="cmd", required=True)
    a = s.add_parser("fr"); a.add_argument("files", nargs="+"); a.add_argument("--fmin", type=float, default=20); a.add_argument("--fmax", type=float, default=200)
    a.add_argument("--threshold", type=float, default=6.0); a.add_argument("--room", nargs=3, type=float, metavar=("L", "W", "H"))
    a = s.add_parser("rt60"); a.add_argument("file")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "fr":
            curves = [read_fr(f) for f in a.files]
            out = {os.path.basename(f): fr_summary(c, a.fmin, a.fmax, a.threshold, a.room) for f, c in zip(a.files, curves)}
            if len(curves) > 1: out["_seats"] = seat_variation(curves, a.fmin, a.fmax)
        else:
            t = read_rt60(a.file); out = {"bands": t, "summary": rt60_summary(t)}
    except (ValueError, OSError) as e:
        print(json.dumps({"error": str(e)})); sys.exit(2)
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
