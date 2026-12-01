#!/usr/bin/env python3
"""
av_calc.py - room and equipment calculators for home-theatre planning.

All lengths in metres, angles in degrees. No third-party dependencies.

Sub-commands (run `python3 av_calc.py <cmd> -h` for options):
  screen      screen width/height from diagonal and aspect ratio
  view        horizontal viewing angle per seat; THX/SMPTE/Dolby checks
  throw       throw distance <-> ratio, against a projector's zoom range
  offset      vertical lens offset / shift check for a given mount height
  nits        on-screen luminance from lumens, gain and screen size
  daylight    projector lumens needed for a given ambient light level
  speakers    azimuth and elevation of each speaker from the main seat
  modes       axial room modes (bass resonances) from room dimensions
  rt60        Sabine reverberation-time estimate from surfaces
  amp         Dolby's amplifier-power guide by room area
  seats       distance and off-axis angle from each seat to the screen

Every function is importable, so other scripts can reuse them.
"""
import argparse, json, math, sys

# ---------------------------------------------------------------- screen
def screen_dims(diag_in, aspect=(16, 9)):
    """Return (width_m, height_m) for a diagonal in inches."""
    a, b = aspect
    d = diag_in * 0.0254
    k = math.hypot(a, b)
    return d * a / k, d * b / k

# ---------------------------------------------------------------- view
def view_angle(width_m, distance_m):
    return math.degrees(2 * math.atan(width_m / (2 * distance_m)))

def view_verdict(angle):
    if angle < 26:  return "too small (below Dolby's distance = 1.5 x diagonal floor)"
    if angle < 30:  return "small (below SMPTE 30 deg minimum)"
    if angle < 36:  return "acceptable (SMPTE 30 deg; TV-room feel)"
    if angle <= 42: return "cinema (THX 36-40 deg target)"
    if angle <= 50: return "very immersive (front-row feel; check fast-motion comfort)"
    return "too close (width close to distance; half the picture in peripheral vision)"

# ---------------------------------------------------------------- throw
def throw_check(throw_m, image_width_m, tr_min, tr_max):
    tr = throw_m / image_width_m
    return {"throw_ratio": round(tr, 3), "in_range": tr_min <= tr <= tr_max,
            "throw_range_m": (round(tr_min * image_width_m, 3), round(tr_max * image_width_m, 3))}

# ---------------------------------------------------------------- offset
def offset_check(lens_z, image_bottom_z, image_height_m, inverted, convention, offset_pct, shift_pct=0.0):
    """
    Check whether the lens height can reach the image without keystone.

    convention:
      'full' - BenQ/Optoma style "projection offset (full height)", e.g. 105%:
               the far image edge sits offset% x H from the lens axis, i.e.
               the near edge is (offset%-100%) x H beyond the axis.
      'half' - Epson/XGIMI style offset in % of HALF the image height, where
               100% puts the image edge on the lens axis.
    offset_pct: native offset; shift_pct: extra optical lens shift available
                (added in the same units). Gives the achievable range
                [offset_pct - shift_pct, offset_pct + shift_pct] unless the
                maker states an asymmetric range: then pass the max as offset
                and the min via shift (documented in the output).

    Inverted (ceiling) mounts project downward: image top must be below lens.
    """
    H = image_height_m
    top = image_bottom_z + H
    centre = image_bottom_z + H / 2
    # required displacement of the image centre from the lens axis, in metres
    disp = (lens_z - centre) if inverted else (centre - lens_z)
    if convention == "full":
        need_pct = (disp / H + 0.5) * 100            # far-edge distance / H
    elif convention == "half":
        need_pct = disp / (H / 2) * 100
    else:
        raise ValueError("convention must be 'full' or 'half'")
    lo, hi = offset_pct - shift_pct, offset_pct + shift_pct
    ok = lo <= need_pct <= hi
    # lens heights that work
    def z_for(pct):
        d = ((pct / 100) - 0.5) * H if convention == "full" else (pct / 100) * H / 2
        return centre + d if inverted else centre - d
    zs = sorted([z_for(lo), z_for(hi)])
    return {"required_offset_pct": round(need_pct, 1), "available_pct": (lo, hi), "ok": ok,
            "lens_height_window_m": (round(zs[0], 3), round(zs[1], 3)),
            "note": "Read the maker's definition of offset before trusting this - conventions differ."}

# ---------------------------------------------------------------- nits
def nits(lumens, gain, width_m, height_m, efficiency=0.7):
    """Luminance (cd/m2). efficiency ~0.6-0.75 for calibrated vs rated lumens."""
    return lumens * efficiency * gain / (math.pi * width_m * height_m)

def nits_verdict(n):
    if n < 40:  return "dim (below SDR cinema reference ~48 nits)"
    if n < 120: return "good for a dark room (SDR 48-100 nits)"
    if n < 250: return "bright; good for HDR in a dark room or SDR with some light"
    return "very bright; suits ambient light. In a dark room use Eco mode or a grey screen."

# ---------------------------------------------------------------- daylight
def daylight_lumens(ambient_lux, width_m, height_m, contrast_target=4.0, efficiency=0.65, gain=1.0):
    """Rule of thumb: image must be ~contrast_target x the ambient light on the screen."""
    return ambient_lux * contrast_target * width_m * height_m / (efficiency * gain)

# ---------------------------------------------------------------- speakers
DOLBY = {  # typical ranges from Dolby's home-theatre / Atmos placement guidelines
    "L/R": (22, 30, "azimuth"), "C": (0, 0, "azimuth"),
    "surround_5.1": (110, 120, "azimuth"), "side_surround_7.1": (90, 110, "azimuth"),
    "rear_surround_7.1": (135, 150, "azimuth"),
    "top_front_elev": (30, 55, "elevation"), "top_middle_elev": (65, 100, "elevation"),
    "top_rear_elev": (30, 55, "elevation"),
}

def speaker_angles(listener, speakers, front_axis=(0, 1)):
    """listener (x,y,z ear); speakers {name:(x,y,z)}; front_axis = unit vector towards the screen."""
    fx, fy = front_axis
    out = {}
    for n, (x, y, z) in speakers.items():
        dx, dy, dz = x - listener[0], y - listener[1], z - listener[2]
        fwd = dx * fx + dy * fy
        side = dx * fy - dy * fx
        az = math.degrees(math.atan2(abs(side), fwd))
        el = math.degrees(math.atan2(dz, math.hypot(dx, dy)))
        out[n] = {"azimuth": round(az, 1), "elevation": round(el, 1), "distance": round(math.sqrt(dx*dx + dy*dy + dz*dz), 2)}
    return out

def toe_in(speaker_xy, listener_xy):
    """Blender-style z-rotation (deg) so a speaker whose front is local -Y faces the listener."""
    dx, dy = listener_xy[0] - speaker_xy[0], listener_xy[1] - speaker_xy[1]
    return math.degrees(math.atan2(dx, -dy))

# ---------------------------------------------------------------- modes
def axial_modes(L, W, H, c=343.0, fmax=200):
    res = []
    for name, dim in (("length", L), ("width", W), ("height", H)):
        n = 1
        while True:
            f = n * c / (2 * dim)
            if f > fmax: break
            res.append((round(f, 1), name, n)); n += 1
    res.sort()
    clusters = [(a, b) for a, b in zip(res, res[1:]) if b[0] - a[0] < 5]
    return res, clusters

def null_positions(dim, order=1):
    """First-order axial mode has its pressure null at the centre of the dimension."""
    return [round(dim * (2 * k + 1) / (2 * order), 3) for k in range(order)]

# ---------------------------------------------------------------- rt60
ABSORPTION_500HZ = {  # approximate Sabine coefficients at 500 Hz
    "painted_plaster": 0.02, "concrete": 0.02, "glass": 0.04, "tile_stone": 0.02, "wood_floor": 0.10,
    "gypsum_board": 0.05, "carpet_on_concrete": 0.14, "carpet_with_underlay": 0.57,
    "heavy_velvet_curtain_pleated": 0.55, "light_curtain": 0.15, "acoustic_panel_50mm": 0.85,
    "acoustic_panel_100mm": 1.00, "upholstered_sofa_per_m2": 0.60, "wood_door": 0.10,
    "open_stairwell": 1.00,
}

def rt60(volume_m3, surfaces):
    """surfaces: list of (material, area_m2). Returns seconds (Sabine)."""
    A = sum(ABSORPTION_500HZ[m] * a for m, a in surfaces)
    return 0.161 * volume_m3 / A, A

def rt60_verdict(t):
    if t < 0.2: return "very dead; may sound lifeless"
    if t <= 0.4: return "home-theatre target (0.2-0.4 s)"
    if t <= 0.6: return "lively; dialogue may blur - add absorption"
    return "echoey - treat before buying speakers"

# ---------------------------------------------------------------- amp
def amp_power(area_m2):
    if area_m2 < 19: return "50-100 W per channel"
    if area_m2 <= 46.5: return "80-150 W per channel"
    return "100-150 W per channel minimum"

# ---------------------------------------------------------------- seats
def seat_checks(screen_centre_xy, screen_width, seats, front_axis=(0, 1)):
    out = {}
    for n, (x, y) in seats.items():
        dx, dy = screen_centre_xy[0] - x, screen_centre_xy[1] - y
        d = math.hypot(dx, dy)
        fx, fy = front_axis
        off = math.degrees(math.atan2(abs(dx * fy - dy * fx), dx * fx + dy * fy))
        out[n] = {"distance": round(d, 2), "off_axis": round(off, 1), "view_angle": round(view_angle(screen_width, d), 1)}
    return out

# ================================================================ CLI
def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    a = s.add_parser("screen"); a.add_argument("diag_in", type=float); a.add_argument("--aspect", default="16:9")
    a = s.add_parser("view"); a.add_argument("--diag", type=float, required=True); a.add_argument("--distance", type=float, required=True); a.add_argument("--aspect", default="16:9")
    a = s.add_parser("throw"); a.add_argument("--throw", type=float, required=True); a.add_argument("--diag", type=float, required=True); a.add_argument("--tr-min", type=float, required=True); a.add_argument("--tr-max", type=float, required=True)
    a = s.add_parser("offset"); a.add_argument("--lens-z", type=float, required=True); a.add_argument("--bottom", type=float, required=True); a.add_argument("--diag", type=float, required=True)
    a.add_argument("--inverted", action="store_true"); a.add_argument("--convention", choices=["full", "half"], required=True)
    a.add_argument("--offset", type=float, required=True, help="native offset %%"); a.add_argument("--shift", type=float, default=0.0, help="optical lens shift %% available")
    a = s.add_parser("nits"); a.add_argument("--lumens", type=float, required=True); a.add_argument("--gain", type=float, default=1.0); a.add_argument("--diag", type=float, required=True); a.add_argument("--eff", type=float, default=0.7)
    a = s.add_parser("daylight"); a.add_argument("--lux", type=float, required=True); a.add_argument("--diag", type=float, required=True); a.add_argument("--ratio", type=float, default=4.0); a.add_argument("--gain", type=float, default=1.0)
    a = s.add_parser("speakers", help="JSON: {\"listener\":[x,y,z],\"front\":[0,1],\"speakers\":{name:[x,y,z]}}"); a.add_argument("json_file")
    a = s.add_parser("modes"); a.add_argument("L", type=float); a.add_argument("W", type=float); a.add_argument("H", type=float)
    a = s.add_parser("rt60", help="JSON: {\"volume\":m3,\"surfaces\":[[material,area],...]}"); a.add_argument("json_file")
    a = s.add_parser("amp"); a.add_argument("area_m2", type=float)
    a = s.add_parser("seats", help="JSON: {\"screen\":[x,y],\"diag\":in,\"front\":[0,1],\"seats\":{name:[x,y]}}"); a.add_argument("json_file")
    a = p.parse_args(argv)
    asp = tuple(map(float, getattr(a, "aspect", "16:9").split(":")))

    if a.cmd == "screen":
        w, h = screen_dims(a.diag_in, asp); print(json.dumps({"width_m": round(w, 3), "height_m": round(h, 3)}))
    elif a.cmd == "view":
        w, _ = screen_dims(a.diag, asp); ang = view_angle(w, a.distance)
        print(json.dumps({"view_angle": round(ang, 1), "verdict": view_verdict(ang),
                          "dolby_suggested_distance_m (1.5 x diagonal; conservative TV-room rule)": round(a.diag * 0.0254 * 1.5, 2),
                          "thx_40deg_width_m": round(2 * a.distance * math.tan(math.radians(20)), 2)}))
    elif a.cmd == "throw":
        w, _ = screen_dims(a.diag); print(json.dumps(throw_check(a.throw, w, a.tr_min, a.tr_max)))
    elif a.cmd == "offset":
        w, h = screen_dims(a.diag); print(json.dumps(offset_check(a.lens_z, a.bottom, h, a.inverted, a.convention, a.offset, a.shift)))
    elif a.cmd == "nits":
        w, h = screen_dims(a.diag); n = nits(a.lumens, a.gain, w, h, a.eff); print(json.dumps({"nits": round(n), "verdict": nits_verdict(n)}))
    elif a.cmd == "daylight":
        w, h = screen_dims(a.diag); print(json.dumps({"ansi_lumens_needed": round(daylight_lumens(a.lux, w, h, a.ratio, gain=a.gain))}))
    elif a.cmd == "speakers":
        d = json.load(open(a.json_file)); res = speaker_angles(d["listener"], d["speakers"], tuple(d.get("front", (0, 1))))
        print(json.dumps({"angles": res, "dolby_reference": DOLBY}, indent=1))
    elif a.cmd == "modes":
        res, cl = axial_modes(a.L, a.W, a.H)
        print(json.dumps({"axial_modes_hz": res, "clusters_within_5hz": cl,
                          "first_order_nulls_m": {"length": null_positions(a.L), "width": null_positions(a.W)},
                          "advice": "Keep the main seat out of the length/width centre; two subs on opposite mid-walls smooth these."}, indent=1))
    elif a.cmd == "rt60":
        d = json.load(open(a.json_file)); t, A = rt60(d["volume"], d["surfaces"])
        print(json.dumps({"rt60_s": round(t, 2), "absorption_sabins": round(A, 1), "verdict": rt60_verdict(t)}))
    elif a.cmd == "amp":
        print(json.dumps({"dolby_amp_guide": amp_power(a.area_m2)}))
    elif a.cmd == "seats":
        d = json.load(open(a.json_file)); w, _ = screen_dims(d["diag"])
        print(json.dumps(seat_checks(d["screen"], w, d["seats"], tuple(d.get("front", (0, 1)))), indent=1))

if __name__ == "__main__":
    main()
