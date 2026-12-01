#!/usr/bin/env python3
"""
draw_plans.py - dimensioned floor plan and reflected ceiling plan from a room JSON.

    python3 scripts/draw_plans.py examples/lobby-12x15ft/room.json -o plans.pdf
    (also writes <name>_floor.png and <name>_ceiling.png next to the output)

Needs matplotlib. Uses the same conventions as the Blender helpers:
metres, x west->east, y south->north, screen on the north wall.

Room JSON keys used (all optional except length/width):
  length, width, height, wall_t, open_sides, openings, cove
  layout:
    screen      {"centre_x", "diag_in", "aspect": "16:9", "wall": "N"}
    listener    [x, y, z]                      main seat, ear height
    seats       {name: [x, y]}
    furniture   [{"name", "x0", "x1", "y0", "y1"}]
    obstacles   [{"name", "x0", "x1", "y0", "y1"}]   stairs, columns, cabinets
    curtains    [{"name", "points": [[x, y], ...]}]
    speakers    [{"name", "pos": [x, y, z], "mount": "floor|stand|wall|ceiling", "aim": true}]
    projector   {"lens": [x, y, z], "type": "ceiling|ust|table"}
    lights      [{"name", "pos": [x, y]}]
Everything is drawn to scale with a 0.5 m grid and dimension strings.
"""
import argparse, json, math, os, sys

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, Polygon
    from matplotlib.backends.backend_pdf import PdfPages
except ImportError:
    sys.exit("draw_plans.py needs matplotlib:  pip install matplotlib")

INK, MUTED, ACCENT, CEIL, BEAM = "#1d1f23", "#8a9099", "#c8892f", "#5b7fa6", "#7fa7d6"

def screen_w(diag, aspect="16:9"):
    a, b = map(float, aspect.split(":"))
    return diag * 0.0254 * a / math.hypot(a, b)

def dim(ax, p0, p1, off, text=None, color=MUTED, fs=7):
    """Dimension line between p0 and p1, offset perpendicular by `off` metres."""
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy)
    if L == 0: return
    nx, ny = -dy / L * off, dx / L * off
    a, b = (x0 + nx, y0 + ny), (x1 + nx, y1 + ny)
    ax.annotate("", a, b, arrowprops=dict(arrowstyle="<->", color=color, lw=0.6, shrinkA=0, shrinkB=0))
    for (px, py), (qx, qy) in (((x0, y0), a), ((x1, y1), b)):
        ax.plot([px, qx], [py, qy], color=color, lw=0.3)
    ang = math.degrees(math.atan2(dy, dx))
    if ang > 90 or ang < -90: ang += 180
    ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, text or f"{L:.2f}", rotation=ang, ha="center", va="bottom", fontsize=fs, color=color)

def walls(ax, R):
    L, W, t = R["length"], R["width"], R.get("wall_t", 0.15)
    sides = {"N": ((0, W), (L, W)), "S": ((0, 0), (L, 0)), "W": ((0, 0), (0, W)), "E": ((L, 0), (L, W))}
    for s, (a, b) in sides.items():
        if s in R.get("open_sides", []):
            ax.plot([a[0], b[0]], [a[1], b[1]], color=MUTED, lw=1, ls=(0, (6, 3)))
            continue
        cuts = sorted((o["from"], o["to"]) for o in R.get("openings", []) if o["wall"] == s)
        horiz = s in "NS"; start = 0.0; end = L if horiz else W
        segs = []
        for f, tt in cuts: segs.append((start, f)); start = tt
        segs.append((start, end))
        for f, tt in segs:
            if tt <= f: continue
            if horiz: ax.add_patch(Rectangle((f, a[1] - (0 if s == "S" else 0)), tt - f, t if s == "N" else -t, color=INK))
            else: ax.add_patch(Rectangle((a[0], f), -t if s == "W" else t, tt - f, color=INK))
        for f, tt in cuts:
            ax.text((f + tt) / 2 if horiz else a[0] + (-t - 0.05 if s == "W" else t + 0.05),
                    a[1] + (t + 0.05 if s == "N" else -t - 0.05) if horiz else (f + tt) / 2,
                    f"{tt - f:.2f}", fontsize=6, color=MUTED, ha="center" if horiz else ("right" if s == "W" else "left"), va="center")

def rects(ax, items, fc, ec, label=True, alpha=1.0, hatch=None):
    for it in items or []:
        ax.add_patch(Rectangle((it["x0"], it["y0"]), it["x1"] - it["x0"], it["y1"] - it["y0"], fc=fc, ec=ec, lw=0.6, alpha=alpha, hatch=hatch))
        if label: ax.text(it["x0"] + 0.05, it["y1"] - 0.05, it["name"], fontsize=6, ha="left", va="top", color=MUTED)

def base(R, title):
    L, W = R["length"], R["width"]
    fig, ax = plt.subplots(figsize=(11.69, 8.27))
    ax.set_aspect("equal"); ax.set_xlim(-1.0, L + 1.0); ax.set_ylim(-1.5, W + 1.0)
    for x in [i * 0.5 for i in range(int(-2), int((L + 1) * 2) + 1)]: ax.axvline(x, color="#eceef1", lw=0.4, zorder=0)
    for y in [i * 0.5 for i in range(int(-2), int((W + 1) * 2) + 1)]: ax.axhline(y, color="#eceef1", lw=0.4, zorder=0)
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_visible(False)
    ax.set_title(title, loc="left", fontsize=12, color=INK, fontweight="bold")
    ax.text(L + 0.9, -1.45, "N ↑   grid 0.5 m   dimensions in metres", fontsize=7, color=MUTED, ha="right")
    walls(ax, R)
    dim(ax, (0, -0.15), (L, -0.15), -1.0); dim(ax, (-0.15, 0), (-0.15, W), 0.45)
    return fig, ax

def _lay(R):
    """layout block, falling back to top-level listener/screen/seats."""
    Lay = dict(R.get("layout", {}))
    for k in ("listener", "screen", "seats"):
        if k not in Lay and k in R: Lay[k] = R[k]
    return Lay

def floor_plan(R):
    Lay = _lay(R); L, W = R["length"], R["width"]
    fig, ax = base(R, f"Floor plan  ·  {L:.2f} × {R['width']:.2f} m, ceiling {R.get('height', 0):.2f} m")
    rects(ax, Lay.get("obstacles"), "#d9dce1", MUTED, hatch="////")
    rects(ax, Lay.get("furniture"), "#f3efe8", "#9b8f7d")
    for c in Lay.get("curtains", []):
        xs, ys = zip(*c["points"]); ax.plot(xs, ys, color="#8c2f39", lw=2.2, solid_capstyle="round")
        ax.text(xs[0] + 0.05, ys[0] + 0.05, c["name"], fontsize=6, color="#8c2f39", va="bottom")
    sc = Lay.get("screen")
    if sc:
        w = screen_w(sc["diag_in"], sc.get("aspect", "16:9")); x0, x1 = sc["centre_x"] - w / 2, sc["centre_x"] + w / 2
        ax.plot([x0, x1], [W - 0.05, W - 0.05], color=ACCENT, lw=4)
        ax.text(sc["centre_x"], W - 0.2, f'{sc["diag_in"]:.0f}" screen ({w:.2f} m)', fontsize=7, ha="center", color=ACCENT)
        dim(ax, (0, W), (x0, W), 0.35, f"{x0:.2f}"); dim(ax, (x1, W), (L, W), 0.35, f"{L - x1:.2f}")
    lis = Lay.get("listener")
    for n, (x, y) in (Lay.get("seats") or {}).items():
        ax.plot(x, y, "o", ms=5, color=INK if not lis or (x, y) != tuple(lis[:2]) else ACCENT)
        ax.text(x + 0.06, y - 0.12, n, fontsize=6, color=INK)
    if lis and sc:
        dim(ax, (lis[0], lis[1]), (lis[0], W), 0.0, f"{W - lis[1]:.2f} to screen", color=ACCENT)
    for sp in Lay.get("speakers", []):
        if sp.get("mount") == "ceiling": continue
        x, y = sp["pos"][:2]
        ax.add_patch(Rectangle((x - 0.09, y - 0.09), 0.18, 0.18, fc=INK, ec=INK))
        lbl = sp["name"]
        if lis:
            dx, dy = x - lis[0], y - lis[1]
            az = math.degrees(math.atan2(abs(dx), dy)); lbl += f"\n{az:.0f}°"
            if sp.get("aim", True): ax.plot([x, lis[0]], [y, lis[1]], color=MUTED, lw=0.4, ls=":")
        up = y < W / 2
        ax.text(x, y + (0.14 if up else -0.14), lbl, fontsize=6, ha="center", va="bottom" if up else "top", color=INK)
    pj = Lay.get("projector")
    if pj and pj.get("type") != "ceiling":
        x, y = pj["lens"][:2]; ax.add_patch(Rectangle((x - 0.25, y - 0.18), 0.5, 0.33, fc="#ffffff", ec=INK, lw=0.8))
        ax.text(x, y - 0.3, "projector", fontsize=6, ha="center", color=INK)
    return fig

def ceiling_plan(R):
    Lay = _lay(R); L, W, H = R["length"], R["width"], R.get("height", 0)
    fig, ax = base(R, "Reflected ceiling plan  ·  looking down through the ceiling")
    cv = R.get("cove")
    if cv:
        b = cv["band"]
        for x0, y0, w, h in ((0, W - b, L, b), (0, 0, L, b), (0, b, b, W - 2 * b), (L - b, b, b, W - 2 * b)):
            ax.add_patch(Rectangle((x0, y0), w, h, fc="#eef2f7", ec=CEIL, lw=0.5, zorder=1))
        ax.text(L / 2, b / 2, f"cove band {b:.2f} m, underside {H - cv['drop']:.2f} m (cavity)", fontsize=6, ha="center", color=CEIL)
        ax.text(L / 2, W / 2 + 0.6, f"central ceiling {H:.2f} m - check: slab or false ceiling?", fontsize=6, ha="center", color=CEIL)
    lis = Lay.get("listener")
    for sp in Lay.get("speakers", []):
        if sp.get("mount") != "ceiling": continue
        x, y, z = sp["pos"]
        ax.add_patch(plt.Circle((x, y), 0.115, fc="white", ec=INK, lw=0.8, zorder=3))
        lbl = sp["name"]
        if lis:
            dx, dy, dz = x - lis[0], y - lis[1], z - lis[2]
            el = math.degrees(math.atan2(dz, math.hypot(dx, dy))); el = el if dy >= 0 else 180 - el
            lbl += f"\n{el:.0f}° elev"
        ax.text(x, y + 0.16, lbl, fontsize=6, ha="center", va="bottom", zorder=4)
        dim(ax, (x, y), (x, W), 0.0, f"{W - y:.2f}", fs=6)
    pj = Lay.get("projector"); sc = Lay.get("screen")
    if pj and sc:
        lx, ly, lz = pj["lens"]; w = screen_w(sc["diag_in"], sc.get("aspect", "16:9"))
        ax.add_patch(Polygon([(lx, ly), (sc["centre_x"] - w / 2, W), (sc["centre_x"] + w / 2, W)], closed=True, fc=BEAM, ec=BEAM, alpha=0.25, zorder=2))
        if pj.get("type") == "ceiling":
            ax.add_patch(Rectangle((lx - 0.15, ly - 0.2), 0.3, 0.2, fc="white", ec=INK, lw=0.8, zorder=3))
            ax.text(lx, ly - 0.32, f"projector, lens {lz:.2f} m above floor", fontsize=6, ha="center", zorder=4)
            dim(ax, (lx + 0.3, ly), (lx + 0.3, W), 0.0, f"throw {W - ly:.2f}", fs=6)
    for c in Lay.get("curtains", []):
        xs, ys = zip(*c["points"]); ax.plot(xs, ys, color="#8c2f39", lw=1, ls="--")
    for lt in Lay.get("lights", []):
        x, y = lt["pos"]; ax.plot(x, y, marker="*", ms=8, color=ACCENT); ax.text(x, y + 0.12, lt["name"], fontsize=6, ha="center")
    return fig

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("room_json"); ap.add_argument("-o", "--out", default="plans.pdf")
    a = ap.parse_args()
    R = json.load(open(a.room_json))
    for k in ("length", "width"):
        if not isinstance(R.get(k), (int, float)) or R[k] <= 0: sys.exit(f"{k} must be a positive number")
    figs = [floor_plan(R), ceiling_plan(R)]
    stem = os.path.splitext(a.out)[0]
    with PdfPages(a.out) as pdf:
        for f in figs: pdf.savefig(f, bbox_inches="tight")
    figs[0].savefig(stem + "_floor.png", dpi=150, bbox_inches="tight"); figs[1].savefig(stem + "_ceiling.png", dpi=150, bbox_inches="tight")
    print(json.dumps({"pdf": a.out, "png": [stem + "_floor.png", stem + "_ceiling.png"]}))

if __name__ == "__main__":
    main()
