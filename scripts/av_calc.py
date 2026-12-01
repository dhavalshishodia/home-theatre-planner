#!/usr/bin/env python3
"""
av_calc.py - room and equipment calculators for home-theatre planning (v2).

All lengths in metres, angles in degrees, levels in dB. Standard library only.

Sub-commands (run `python3 av_calc.py <cmd> -h` for options):
  screen      screen width/height from diagonal and aspect ratio
  view        horizontal viewing angle; size verdict
  throw       throw distance vs a projector's zoom range
  offset      lens offset / shift window for a given mount height (asymmetric ranges)
  nits        on-screen luminance from lumens, gain and screen size
  daylight    projector lumens needed for a given ambient light level
  speakers    azimuth and elevation (Dolby convention, 0-180 deg) per speaker, with role checks
  spl         SPL at the seat for an amplifier power, or power needed for a target SPL
  rows        multi-row seating: riser heights for clear sightlines + vertical angles
  modes       axial room modes (bass resonances) and centre nulls
  subs        subwoofer layouts for 1/2/4 subs with distances and arrival times
  rt60        Sabine reverberation time per octave band (125 Hz - 4 kHz)
  hdmi        video data rate vs HDMI link capacity
  rp22        check a design against CEDIA/CTA-RP22 level minimums
  amp         coarse amplifier class by room area (use `spl` for real sizing)
  seats       distance, off-axis and viewing angle per seat

Every function is importable; invalid input raises ValueError, which the CLI
prints as {"error": ...} with exit code 2.
"""
import argparse, json, math, sys

C_SOUND = 343.0

# ---------------------------------------------------------------- validation
def _pos(name, v, allow_zero=False):
    if v is None or not isinstance(v, (int, float)) or math.isnan(v) or math.isinf(v):
        raise ValueError(f"{name} must be a number")
    if v < 0 or (v == 0 and not allow_zero):
        raise ValueError(f"{name} must be {'>= 0' if allow_zero else '> 0'} (got {v})")
    return float(v)

def _vec(name, v, n):
    if not isinstance(v, (list, tuple)) or len(v) != n or not all(isinstance(x, (int, float)) for x in v):
        raise ValueError(f"{name} must be a list of {n} numbers")
    return tuple(float(x) for x in v)

# ---------------------------------------------------------------- screen / view
def screen_dims(diag_in, aspect=(16, 9)):
    """(width_m, height_m) for a diagonal in inches."""
    _pos("diagonal", diag_in); a, b = _pos("aspect w", aspect[0]), _pos("aspect h", aspect[1])
    d = diag_in * 0.0254; k = math.hypot(a, b)
    return d * a / k, d * b / k

def view_angle(width_m, distance_m):
    _pos("width", width_m); _pos("distance", distance_m)
    return math.degrees(2 * math.atan(width_m / (2 * distance_m)))

def view_verdict(angle):
    if angle < 26:  return "too small (smaller than the 1.5 x diagonal TV-room rule)"
    if angle < 30:  return "small (below 30 deg)"
    if angle < 36:  return "acceptable (TV-room feel)"
    if angle <= 42: return "cinema (36-40 deg target)"
    if angle <= 50: return "very immersive (front-row feel; check fast-motion comfort)"
    return "too close (half the picture in peripheral vision)"

# ---------------------------------------------------------------- throw
def throw_check(throw_m, image_width_m, tr_min, tr_max):
    _pos("throw", throw_m); _pos("image width", image_width_m); _pos("tr_min", tr_min); _pos("tr_max", tr_max)
    if tr_min > tr_max: raise ValueError("tr_min must be <= tr_max")
    tr = throw_m / image_width_m
    return {"throw_ratio": round(tr, 3), "in_range": tr_min <= tr <= tr_max,
            "throw_range_m": [round(tr_min * image_width_m, 3), round(tr_max * image_width_m, 3)]}

# ---------------------------------------------------------------- offset
def offset_check(lens_z, image_bottom_z, image_height_m, inverted, convention, off_min, off_max):
    """
    Can the lens reach the image without keystone?

    convention:
      'full' - "projection offset (full height)", e.g. 105 %: the FAR image edge is
               offset % x H from the lens axis (near edge (offset-100) % x H beyond it).
      'half' - offset in % of HALF the image height; 100 % puts the image edge on the
               lens axis, 0 % centres the image on the lens.
    off_min..off_max is the achievable range in that convention, including any
    optical lens shift. Ranges may be asymmetric (e.g. a native 105 % with +10 % shift
    -> 105..115; a "100 % default, +20 % up, full range down" spec -> -120..120 or as
    the maker states). Inverted (ceiling) mounts project downward.
    """
    _pos("lens height", lens_z, True); _pos("image bottom", image_bottom_z, True); H = _pos("image height", image_height_m)
    if off_min > off_max: raise ValueError("offset min must be <= max")
    if convention not in ("full", "half"): raise ValueError("convention must be 'full' or 'half'")
    centre = image_bottom_z + H / 2
    disp = (lens_z - centre) if inverted else (centre - lens_z)
    need = (disp / H + 0.5) * 100 if convention == "full" else disp / (H / 2) * 100
    def z_for(pct):
        d = (pct / 100 - 0.5) * H if convention == "full" else (pct / 100) * H / 2
        return centre + d if inverted else centre - d
    zs = sorted([z_for(off_min), z_for(off_max)])
    return {"required_offset_pct": round(need, 1), "available_pct": [off_min, off_max],
            "ok": off_min <= need <= off_max,
            "lens_height_window_m": [round(zs[0], 3), round(zs[1], 3)],
            "note": "Conventions differ between makers - state which one you used."}

# ---------------------------------------------------------------- brightness
def nits(lumens, gain, width_m, height_m, efficiency=0.7):
    """Luminance in cd/m2. efficiency ~0.6-0.75 converts rated to calibrated lumens."""
    _pos("lumens", lumens); _pos("gain", gain); _pos("width", width_m); _pos("height", height_m); _pos("efficiency", efficiency)
    return lumens * efficiency * gain / (math.pi * width_m * height_m)

def nits_verdict(n):
    if n < 40:  return "dim for SDR in a dark room"
    if n < 120: return "good for SDR in a dark room"
    if n < 250: return "bright; good HDR impact in a dark room, or SDR with some light"
    return "very bright; suits ambient light - in a dark room use Eco mode or a grey screen"

def daylight_lumens(ambient_lux, width_m, height_m, contrast_target=4.0, efficiency=0.65, gain=1.0):
    """Rule of thumb: image ~contrast_target x the ambient light falling on the screen."""
    _pos("lux", ambient_lux); _pos("ratio", contrast_target); _pos("gain", gain)
    return ambient_lux * contrast_target * width_m * height_m / (efficiency * gain)

# ---------------------------------------------------------------- speakers
# Typical placement ranges (degrees). Height ranges use side-view elevation, 0-180:
# 0 = ear level in front, 90 = straight overhead, 180 = ear level behind.
ROLES = {
    "front":          {"azimuth": (22, 30)},
    "centre":         {"azimuth": (0, 5)},
    "surround_5.1":   {"azimuth": (110, 120)},
    "side_surround":  {"azimuth": (90, 110)},
    "rear_surround":  {"azimuth": (135, 150)},
    "top_front":      {"elevation": (30, 55)},
    "top_middle":     {"elevation": (65, 100)},
    "top_rear":       {"elevation": (125, 150)},
}

def speaker_angles(listener, speakers, front_axis=(0, 1), align_tol_m=0.35):
    """
    listener: [x,y,z] at ear height; front_axis: unit vector towards the screen.
    speakers: {name: [x,y,z]} or {name: {"pos": [x,y,z], "role": "top_front"}}.
    Returns azimuth (0-180, left/right folded), raw elevation (-90..90),
    dolby_elevation (0-180 over the top), distance, lateral offset and a pass/fail
    check per role. `elevation` is the true angle above the ear plane along the
    (diagonal) line to the speaker; `dolby_elevation` is the side-view angle
    (front-back vertical plane, 0-180) used for the height-speaker role checks,
    matching Dolby's layout drawings where height speakers sit in line with the
    front L/R. For a speaker straight ahead or behind the two are equal.
    With "front" speakers present, height speakers are also checked for being in
    line with them (lateral offset within align_tol_m).
    """
    lx, ly, lz = _vec("listener", listener, 3); fx, fy = _vec("front_axis", front_axis, 2)
    n = math.hypot(fx, fy)
    if n == 0: raise ValueError("front_axis must be non-zero")
    fx, fy = fx / n, fy / n
    out = {}
    for name, spec in speakers.items():
        role = spec.get("role") if isinstance(spec, dict) else None
        x, y, z = _vec(f"{name} position", spec["pos"] if isinstance(spec, dict) else spec, 3)
        dx, dy, dz = x - lx, y - ly, z - lz
        horiz = math.hypot(dx, dy); dist = math.sqrt(horiz * horiz + dz * dz)
        if dist == 0: raise ValueError(f"{name} is at the listener position")
        fwd = dx * fx + dy * fy; side = dx * fy - dy * fx
        az = math.degrees(math.atan2(abs(side), fwd))
        el = math.degrees(math.atan2(dz, horiz))            # true elevation above the ear plane
        dolby_el = math.degrees(math.atan2(dz, fwd)) if dz >= 0 else (el if fwd >= 0 else 180 - el)
        # side-view elevation: angle in the front-back vertical plane, 0 = front, 90 = overhead,
        # 180 = behind. Dolby's layout drawings place height speakers in line with the front L/R
        # and give elevations in side view, so the lateral offset is ignored for role checks.
        r = {"azimuth": round(az, 1), "elevation": round(el, 1), "dolby_elevation": round(dolby_el, 1),
             "distance": round(dist, 2), "side": "left" if side > 0 else ("right" if side < 0 else "centre")}
        if role:
            if role not in ROLES: raise ValueError(f"unknown role {role}; use one of {sorted(ROLES)}")
            checks = {}
            for k, (lo, hi) in ROLES[role].items():
                v = r["azimuth"] if k == "azimuth" else r["dolby_elevation"]
                checks[k] = {"value": v, "range": [lo, hi], "ok": lo <= v <= hi}
            r["role"] = role; r["checks"] = checks
        r["lateral_offset_m"] = round(abs(side), 2)
        out[name] = r
    # Height speakers should sit roughly in line with the front L/R (same lateral
    # offset from the listener axis); flag any more than align_tol_m off.
    fronts = [v["lateral_offset_m"] for v in out.values() if v.get("role") == "front"]
    if fronts:
        ref = sum(fronts) / len(fronts)
        for v in out.values():
            if v.get("role", "").startswith("top_"):
                v["checks"]["in_line_with_fronts"] = {"value": v["lateral_offset_m"], "range": [round(ref - align_tol_m, 2), round(ref + align_tol_m, 2)],
                                                     "ok": abs(v["lateral_offset_m"] - ref) <= align_tol_m}
    return out

def toe_in(speaker_xy, listener_xy):
    """Blender z-rotation (deg) so a speaker whose front is local -Y faces the listener."""
    dx, dy = listener_xy[0] - speaker_xy[0], listener_xy[1] - speaker_xy[1]
    return math.degrees(math.atan2(dx, -dy))

# ---------------------------------------------------------------- SPL / amplifier
def spl_at_seat(sensitivity_db, power_w, distance_m, room_gain_db=0.0):
    """Peak SPL from one speaker: sensitivity (dB @ 1 W / 1 m) + 10log10(P) - 20log10(d) + room gain."""
    _pos("sensitivity", sensitivity_db); _pos("power", power_w); _pos("distance", distance_m)
    return sensitivity_db + 10 * math.log10(power_w) - 20 * math.log10(distance_m) + room_gain_db

def power_for_spl(sensitivity_db, target_db, distance_m, headroom_db=3.0, room_gain_db=0.0, impedance_ohm=8.0):
    """
    Amplifier watts (into 8 ohm rating) needed for a peak target at the seat.
    Sensitivity is per 2.83 V for most makers: a 4-ohm speaker's '2.83 V' figure
    implies 2 W, so subtract 3 dB when the speaker is 4 ohm nominal.
    Film reference level is 105 dB peaks per main channel at the seat; many home
    users listen 5-10 dB below it.
    """
    _pos("sensitivity", sensitivity_db); _pos("target", target_db); _pos("distance", distance_m); _pos("impedance", impedance_ohm)
    eff_sens = sensitivity_db - (3.0 if impedance_ohm <= 4.5 else 0.0)
    db_needed = target_db + headroom_db - eff_sens + 20 * math.log10(distance_m) - room_gain_db
    return 10 ** (db_needed / 10), eff_sens

def spl_verdict(watts_needed, amp_w):
    if amp_w is None: return None
    if watts_needed <= amp_w * 0.5: return "comfortable - plenty of headroom"
    if watts_needed <= amp_w: return "adequate - little headroom at peaks"
    return "short - lower the target, raise sensitivity, sit closer or add amplification"

# ---------------------------------------------------------------- rows / risers
def row_risers(screen_bottom_z, screen_height_m, rows, eye_h=1.1, head_clear=0.12, max_top_deg=35.0, max_centre_deg=15.0):
    """
    rows: distances (m) from the screen, front row first.
    Riser for each row so its sightline to the screen BOTTOM clears the head
    (eye + head_clear) of the row in front. Returns cumulative platform heights
    and vertical angles to the screen centre/top (comfort guide: centre <= 15 deg,
    top <= 35 deg up).
    """
    _pos("screen bottom", screen_bottom_z, True); H = _pos("screen height", screen_height_m)
    if not rows: raise ValueError("give at least one row distance")
    d = [_pos(f"row {i+1} distance", v) for i, v in enumerate(rows)]
    if any(b <= a for a, b in zip(d, d[1:])): raise ValueError("row distances must increase front to back")
    b = screen_bottom_z; out = []; prev = None
    for i, di in enumerate(d):
        if prev is None: riser = 0.0
        else:
            pd, pr = prev
            need = b + (eye_h + pr + head_clear - b) * di / pd - eye_h
            riser = max(need, pr)
        eye = eye_h + riser
        centre = b + H / 2; top = b + H
        a_c = math.degrees(math.atan2(centre - eye, di)); a_t = math.degrees(math.atan2(top - eye, di))
        out.append({"row": i + 1, "distance": di, "platform_height_m": round(riser, 3),
                    "step_from_previous_m": round(riser - (prev[1] if prev else 0.0), 3),
                    "angle_to_centre_deg": round(a_c, 1), "angle_to_top_deg": round(a_t, 1),
                    "comfortable": abs(a_c) <= max_centre_deg and a_t <= max_top_deg})
        prev = (di, riser)
    return out

# ---------------------------------------------------------------- modes / subs
def axial_modes(L, W, H, fmax=200):
    _pos("length", L); _pos("width", W); _pos("height", H)
    res = []
    for name, dim in (("length", L), ("width", W), ("height", H)):
        n = 1
        while n * C_SOUND / (2 * dim) <= fmax:
            res.append([round(n * C_SOUND / (2 * dim), 1), name, n]); n += 1
    res.sort()
    clusters = [[a, b] for a, b in zip(res, res[1:]) if b[0] - a[0] < 5]
    return res, clusters

def sub_layouts(L, W, seat, n_subs):
    """
    Common starting layouts (room x along L, y along W, screen at y = W).
    1 sub: front wall, a quarter of the way in; 2 subs: opposite side-wall mid-points
    (or front + rear wall mid-points); 4 subs: mid-point of each wall.
    These smooth seat-to-seat bass variation; confirm with measurement.
    Returns positions with distance and arrival time to the main seat - the AVR's
    distance/delay setting should match after calibration.
    """
    _pos("length", L); _pos("width", W); sx, sy = _vec("seat", seat, 2)
    if n_subs not in (1, 2, 4): raise ValueError("n_subs must be 1, 2 or 4")
    cand = {1: {"front_quarter": (L / 4, W - 0.3)},
            2: {"side_mid_W": (0.3, W / 2), "side_mid_E": (L - 0.3, W / 2)},
            4: {"front_mid": (L / 2, W - 0.3), "rear_mid": (L / 2, 0.3), "side_mid_W": (0.3, W / 2), "side_mid_E": (L - 0.3, W / 2)}}[n_subs]
    out = {}
    for k, (x, y) in cand.items():
        dist = math.hypot(x - sx, y - sy)
        out[k] = {"pos": [round(x, 2), round(y, 2)], "distance_m": round(dist, 2), "arrival_ms": round(dist / C_SOUND * 1000, 2)}
    return out

# ---------------------------------------------------------------- RT60
BANDS = [125, 250, 500, 1000, 2000, 4000]
# Approximate Sabine absorption coefficients per octave band (typical published values).
ABSORPTION = {
    "painted_plaster":              [0.01, 0.02, 0.02, 0.03, 0.04, 0.05],
    "concrete":                     [0.01, 0.01, 0.02, 0.02, 0.02, 0.02],
    "glass":                        [0.35, 0.25, 0.18, 0.12, 0.07, 0.04],
    "tile_stone":                   [0.01, 0.01, 0.01, 0.01, 0.02, 0.02],
    "wood_floor":                   [0.15, 0.11, 0.10, 0.07, 0.06, 0.07],
    "gypsum_board":                 [0.29, 0.10, 0.05, 0.04, 0.07, 0.09],
    "carpet_on_concrete":           [0.02, 0.06, 0.14, 0.37, 0.60, 0.65],
    "carpet_with_underlay":         [0.08, 0.24, 0.57, 0.69, 0.71, 0.73],
    "heavy_velvet_curtain_pleated": [0.14, 0.35, 0.55, 0.72, 0.70, 0.65],
    "light_curtain":                [0.03, 0.04, 0.11, 0.17, 0.24, 0.35],
    "acoustic_panel_50mm":          [0.25, 0.65, 0.85, 0.95, 0.95, 0.95],
    "acoustic_panel_100mm":         [0.60, 0.95, 1.00, 1.00, 1.00, 1.00],
    "upholstered_sofa_per_m2":      [0.45, 0.55, 0.60, 0.65, 0.65, 0.60],
    "wood_door":                    [0.14, 0.10, 0.10, 0.08, 0.10, 0.10],
    "open_stairwell":               [1.00, 1.00, 1.00, 1.00, 1.00, 1.00],
}

def rt60_eyring(volume_m3, surfaces):
    """Eyring-Norris RT60 per band; better than Sabine when mean absorption is high (> ~0.2)."""
    V = _pos("volume", volume_m3); S = sum(_pos(f"area of {m}", a) for m, a in surfaces)
    _, A = rt60(V, surfaces); out = {}
    for b in BANDS:
        abar = min(A[b] / S, 0.99)
        out[b] = 0.161 * V / (-S * math.log(1 - abar))
    return out, {b: A[b] / S for b in BANDS}

def rt60(volume_m3, surfaces):
    """surfaces: [[material, area_m2], ...]. Returns {band: seconds}, {band: sabins}."""
    V = _pos("volume", volume_m3)
    if not surfaces: raise ValueError("give at least one surface")
    A = [0.0] * len(BANDS)
    for m, a in surfaces:
        if m not in ABSORPTION: raise ValueError(f"unknown material {m}; known: {sorted(ABSORPTION)}")
        _pos(f"area of {m}", a)
        for i, c in enumerate(ABSORPTION[m]): A[i] += c * a
    return {b: 0.161 * V / A[i] for i, b in enumerate(BANDS)}, {b: A[i] for i, b in enumerate(BANDS)}

def rt60_verdict(t):
    if t < 0.2: return "very dead"
    if t <= 0.4: return "target (0.2-0.4 s)"
    if t <= 0.6: return "lively - add absorption"
    return "echoey - treat before buying speakers"

# ---------------------------------------------------------------- HDMI
TIMINGS = {  # active -> total pixels (CTA-861 style) per refresh family
    (1920, 1080): {"default": (2200, 1125)},
    (3840, 2160): {"default": (4400, 2250), 24: (5500, 2250), 25: (5280, 2250), 50: (5280, 2250)},
    (7680, 4320): {"default": (9000, 4400)},
}
LINKS = [("HDMI 1.4 (10.2 Gbps)", 10.2, 0.8), ("HDMI 2.0 (18 Gbps)", 18.0, 0.8),
         ("HDMI 2.1 FRL 40 Gbps", 40.0, 16 / 18), ("HDMI 2.1 FRL 48 Gbps", 48.0, 16 / 18),
         ("HDMI 2.2 FRL 96 Gbps (Ultra96 cable)", 96.0, 16 / 18)]

def hdmi_rate(width, height, fps, bit_depth=10, chroma="444"):
    if (width, height) not in TIMINGS: raise ValueError("supported resolutions: 1920x1080, 3840x2160, 7680x4320")
    _pos("fps", fps)
    if bit_depth not in (8, 10, 12): raise ValueError("bit depth must be 8, 10 or 12")
    factor = {"444": 3.0, "422": 2.0, "420": 1.5}.get(chroma)
    if factor is None: raise ValueError("chroma must be 444, 422 or 420")
    t = TIMINGS[(width, height)]; ht, vt = t.get(int(fps), t["default"])
    bpp = bit_depth * factor
    if chroma == "422": bpp = 24.0  # 4:2:2 is carried in a fixed 24-bit container up to 12-bit
    pclk = ht * vt * fps
    data = pclk * bpp / 1e9
    res = []
    for name, raw, eff in LINKS:
        cap = raw * eff
        status = "fits" if data <= cap else ("at limit - designed-for mode on this link" if data <= cap * 1.03 else "does not fit (needs DSC, chroma subsampling or lower bit depth)")
        res.append({"link": name, "payload_gbps": round(cap, 2), "status": status})
    return {"pixel_clock_mhz": round(pclk / 1e6, 1), "data_rate_gbps": round(data, 2), "links": res}


# ---------------------------------------------------------------- RP22 check
RP22 = {  # level: (screen SPL min, other SPL min, bass -3 dB Hz max, speakers min, wall gap m min)
    1: (99, 96, 35, 5, 0.5), 2: (102, 99, 30, 11, 0.8), 3: (105, 102, 20, 15, 1.2), 4: (108, 105, 18, 15, 1.5)}

def rp22_check(level, spl_screen=None, spl_other=None, bass_hz=None, speakers=None, wall_gap=None, auro=False):
    """Check a design against CEDIA/CTA-RP22 Appendix A minimums for one level (1-4)."""
    if level not in RP22: raise ValueError("level must be 1-4")
    s_min, o_min, b_max, n_min, g_min = RP22[level]
    if auro and level >= 3: n_min = 13
    out = {}
    def chk(name, val, lim, ge=True):
        if val is None: return
        out[name] = {"value": val, "limit": lim, "ok": (val >= lim) if ge else (val <= lim)}
    chk("screen_spl_db", spl_screen, s_min); chk("other_spl_db", spl_other, o_min)
    chk("bass_minus3db_hz", bass_hz, b_max, ge=False); chk("speakers", speakers, n_min); chk("wall_gap_m", wall_gap, g_min)
    return {"level": level, "checks": out,
            "passes_checked_items": all(v["ok"] for v in out.values()) if out else None,
            "note": "Partial check of the Appendix A items given here only - not a full RP22 compliance assessment "
                    "(noise floor, seat-to-seat variance, reflections and measurement are not covered)."}

# ---------------------------------------------------------------- amp (coarse) / seats
def amp_power(area_m2):
    _pos("area", area_m2)
    if area_m2 < 19: return "50-100 W per channel"
    if area_m2 <= 46.5: return "80-150 W per channel"
    return "100-150 W per channel minimum"

def seat_checks(screen_centre_xy, screen_width, seats, front_axis=(0, 1)):
    cx, cy = _vec("screen", screen_centre_xy, 2); fx, fy = _vec("front", front_axis, 2); _pos("screen width", screen_width)
    out = {}
    for n, s in seats.items():
        x, y = _vec(n, s, 2); dx, dy = cx - x, cy - y; d = math.hypot(dx, dy)
        if d == 0: raise ValueError(f"seat {n} is on the screen")
        off = math.degrees(math.atan2(abs(dx * fy - dy * fx), dx * fx + dy * fy))
        out[n] = {"distance": round(d, 2), "off_axis": round(off, 1), "view_angle": round(view_angle(screen_width, d), 1)}
    return out

# ================================================================ CLI
def _load(path):
    with open(path) as f: return json.load(f)

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    a = s.add_parser("screen"); a.add_argument("diag_in", type=float); a.add_argument("--aspect", default="16:9")
    a = s.add_parser("view"); a.add_argument("--diag", type=float, required=True); a.add_argument("--distance", type=float, required=True); a.add_argument("--aspect", default="16:9")
    a = s.add_parser("throw"); a.add_argument("--throw", type=float, required=True); a.add_argument("--diag", type=float, required=True); a.add_argument("--tr-min", type=float, required=True); a.add_argument("--tr-max", type=float, required=True); a.add_argument("--aspect", default="16:9")
    a = s.add_parser("offset"); a.add_argument("--lens-z", type=float, required=True); a.add_argument("--bottom", type=float, required=True); a.add_argument("--diag", type=float, required=True); a.add_argument("--aspect", default="16:9")
    a.add_argument("--inverted", action="store_true"); a.add_argument("--convention", choices=["full", "half"], required=True)
    a.add_argument("--range", nargs=2, type=float, metavar=("MIN", "MAX"), help="achievable offset %% range incl. lens shift")
    a.add_argument("--offset", type=float, help="native offset %% (alternative to --range)")
    a.add_argument("--shift-up", type=float, default=0.0); a.add_argument("--shift-down", type=float, default=0.0)
    a = s.add_parser("nits"); a.add_argument("--lumens", type=float, required=True); a.add_argument("--gain", type=float, default=1.0); a.add_argument("--diag", type=float, required=True); a.add_argument("--eff", type=float, default=0.7); a.add_argument("--aspect", default="16:9")
    a = s.add_parser("daylight"); a.add_argument("--lux", type=float, required=True); a.add_argument("--diag", type=float, required=True); a.add_argument("--ratio", type=float, default=4.0); a.add_argument("--gain", type=float, default=1.0); a.add_argument("--aspect", default="16:9")
    a = s.add_parser("speakers", help='JSON: {"listener":[x,y,z],"front":[0,1],"speakers":{name:[x,y,z] or {"pos":[..],"role":".."}}}'); a.add_argument("json_file")
    a = s.add_parser("spl"); a.add_argument("--sens", type=float, required=True, help="dB @ 2.83 V / 1 m"); a.add_argument("--distance", type=float, required=True)
    a.add_argument("--target", type=float, default=105.0, help="peak dB at seat (film reference 105)"); a.add_argument("--headroom", type=float, default=3.0)
    a.add_argument("--impedance", type=float, default=8.0); a.add_argument("--room-gain", type=float, default=0.0); a.add_argument("--amp-w", type=float, help="amplifier W per channel (8 ohm, all/2 ch driven)")
    a = s.add_parser("rows"); a.add_argument("--bottom", type=float, required=True); a.add_argument("--diag", type=float, required=True); a.add_argument("--rows", nargs="+", type=float, required=True)
    a.add_argument("--eye", type=float, default=1.1); a.add_argument("--clear", type=float, default=0.12); a.add_argument("--aspect", default="16:9")
    a = s.add_parser("modes"); a.add_argument("L", type=float); a.add_argument("W", type=float); a.add_argument("H", type=float)
    a = s.add_parser("subs"); a.add_argument("L", type=float); a.add_argument("W", type=float); a.add_argument("--seat", nargs=2, type=float, required=True); a.add_argument("-n", type=int, default=2)
    a = s.add_parser("rt60", help='JSON: {"volume":m3,"surfaces":[[material,area],...]}'); a.add_argument("json_file")
    a = s.add_parser("hdmi"); a.add_argument("--res", default="3840x2160"); a.add_argument("--fps", type=float, required=True); a.add_argument("--bits", type=int, default=10); a.add_argument("--chroma", default="444")
    a = s.add_parser("rp22"); a.add_argument("--level", type=int, required=True); a.add_argument("--spl-screen", type=float); a.add_argument("--spl-other", type=float)
    a.add_argument("--bass-hz", type=float); a.add_argument("--speakers", type=int); a.add_argument("--wall-gap", type=float); a.add_argument("--auro", action="store_true")
    a = s.add_parser("amp"); a.add_argument("area_m2", type=float)
    a = s.add_parser("seats", help='JSON: {"screen":[x,y],"diag":in,"front":[0,1],"seats":{name:[x,y]}}'); a.add_argument("json_file")
    a = p.parse_args(argv)

    try:
        asp = tuple(map(float, getattr(a, "aspect", "16:9").split(":")))
        if a.cmd == "screen":
            w, h = screen_dims(a.diag_in, asp); out = {"width_m": round(w, 3), "height_m": round(h, 3)}
        elif a.cmd == "view":
            w, _ = screen_dims(a.diag, asp); ang = view_angle(w, a.distance)
            out = {"view_angle": round(ang, 1), "verdict": view_verdict(ang),
                   "tv_room_rule_distance_m": round(a.diag * 0.0254 * 1.5, 2),
                   "width_for_40deg_m": round(2 * a.distance * math.tan(math.radians(20)), 2)}
        elif a.cmd == "throw":
            w, _ = screen_dims(a.diag, asp); out = throw_check(a.throw, w, a.tr_min, a.tr_max)
        elif a.cmd == "offset":
            if a.range: lo, hi = a.range
            elif a.offset is not None: lo, hi = a.offset - a.shift_down, a.offset + a.shift_up
            else: raise ValueError("give --range MIN MAX or --offset with --shift-up/--shift-down")
            w, h = screen_dims(a.diag, asp); out = offset_check(a.lens_z, a.bottom, h, a.inverted, a.convention, lo, hi)
        elif a.cmd == "nits":
            w, h = screen_dims(a.diag, asp); n = nits(a.lumens, a.gain, w, h, a.eff); out = {"nits": round(n), "verdict": nits_verdict(n)}
        elif a.cmd == "daylight":
            w, h = screen_dims(a.diag, asp); out = {"ansi_lumens_needed": round(daylight_lumens(a.lux, w, h, a.ratio, gain=a.gain))}
        elif a.cmd == "speakers":
            d = _load(a.json_file); out = speaker_angles(d["listener"], d["speakers"], d.get("front", (0, 1)))
        elif a.cmd == "spl":
            wn, eff = power_for_spl(a.sens, a.target, a.distance, a.headroom, a.room_gain, a.impedance)
            out = {"effective_sensitivity_db": eff, "watts_needed": round(wn, 1), "verdict": spl_verdict(wn, a.amp_w)}
            if a.amp_w: out["peak_spl_with_amp_db"] = round(spl_at_seat(eff, a.amp_w, a.distance, a.room_gain), 1)
            out["amp_note"] = ("Use the amplifier's 2-channel-driven rating at the speaker's impedance (e.g. 6 ohm, 20 Hz-20 kHz), "
                               "not a 1-channel or 1 kHz figure. All-channels-driven output is lower, and difficult loads "
                               "(low impedance dips, high phase angles) need current reserves this sizing does not model.")
        elif a.cmd == "rows":
            _, h = screen_dims(a.diag, asp); out = row_risers(a.bottom, h, a.rows, a.eye, a.clear)
        elif a.cmd == "modes":
            res, cl = axial_modes(a.L, a.W, a.H)
            out = {"axial_modes_hz": res, "clusters_within_5hz": cl,
                   "centre_nulls_m": {"length": round(a.L / 2, 3), "width": round(a.W / 2, 3)},
                   "advice": "Keep the main seat off the length/width centre; two or four subs smooth these."}
        elif a.cmd == "subs":
            out = sub_layouts(a.L, a.W, a.seat, a.n)
        elif a.cmd == "rt60":
            d = _load(a.json_file); t, A = rt60(d["volume"], d["surfaces"]); te, ab = rt60_eyring(d["volume"], d["surfaces"])
            diff = max(abs(t[b] - te[b]) / t[b] for b in BANDS)
            out = {"rt60_s": {str(k): round(v, 2) for k, v in t.items()}, "rt60_eyring_s": {str(k): round(v, 2) for k, v in te.items()},
                   "mean_absorption": {str(k): round(v, 2) for k, v in ab.items()}, "sabins": {str(k): round(v, 1) for k, v in A.items()},
                   "method_note": ("Sabine and Eyring differ by up to %d%%: absorption is high, trust Eyring." % round(diff * 100)) if diff > 0.15
                                  else "Sabine and Eyring agree within 15%. List every surface (walls, ceiling, floor, openings) so Eyring's area is right.",
                   "verdict_500_1k": rt60_verdict((t[500] + t[1000]) / 2),
                   "note": "Below ~200 Hz small rooms are dominated by modes; treat the 125 Hz figure as indicative only."}
        elif a.cmd == "hdmi":
            w, h = map(int, a.res.lower().split("x")); out = hdmi_rate(w, h, a.fps, a.bits, a.chroma)
        elif a.cmd == "rp22":
            out = rp22_check(a.level, a.spl_screen, a.spl_other, a.bass_hz, a.speakers, a.wall_gap, a.auro)
        elif a.cmd == "amp":
            out = {"coarse_class": amp_power(a.area_m2), "note": "Use `spl` with the speakers' sensitivity for real sizing."}
        elif a.cmd == "seats":
            d = _load(a.json_file); w, _ = screen_dims(d["diag"]); out = seat_checks(d["screen"], w, d["seats"], d.get("front", (0, 1)))
    except (ValueError, KeyError, OSError, json.JSONDecodeError) as e:
        print(json.dumps({"error": str(e)})); sys.exit(2)
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
