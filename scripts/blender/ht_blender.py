"""
ht_blender.py - helpers for modelling a home-theatre room in Blender (4.x / 5.x).

Use inside Blender (e.g. via a Blender MCP execute-code tool):

    exec(open('/path/to/ht_blender.py').read())          # or paste the file
    room = build_room(json.load(open('room.json')))     # see room_example.json

Conventions (keep them - the reference docs assume them):
  * metres; x = west->east, y = south->north, z = up; floor at z = 0
  * screen wall is the NORTH wall (y = room width); viewers face +y
  * speakers / projectors are built with their FRONT facing local -Y, then
    rotated about Z with toe_in() so the front faces the main seat
  * every variant (budget tier) lives in its own collection, offset in x by
    VARIANT_STEP so several versions sit side by side in one scene
  * objects get a variant prefix ("A_", "B_", ...) so names stay unique
"""
import bpy, bmesh, math
from mathutils import Vector, Euler

VARIANT_STEP = 9.0

# ------------------------------------------------------------------ basics
def collection(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    par = parent or bpy.context.scene.collection
    if c.name not in [x.name for x in par.children]:
        par.children.link(c)
    return c

def material(name, rgb, rough=0.5, metal=0.0, emit=None, strength=2.0, sheen=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if "Sheen Weight" in b.inputs: b.inputs["Sheen Weight"].default_value = sheen
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m

def box(name, x0, x1, y0, y1, z0, z1, mat, coll, bevel=0.0, parent=None):
    """Axis-aligned box from world extents (vertex coords are absolute; origin at 0)."""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector(((v.co.x + .5) * (x1 - x0) + x0, (v.co.y + .5) * (y1 - y0) + y0, (v.co.z + .5) * (z1 - z0) + z0))
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); me.materials.append(mat); coll.objects.link(o)
    if bevel:
        md = o.modifiers.new("Bevel", "BEVEL"); md.width = bevel; md.segments = 4; md.limit_method = "ANGLE"
    if parent: o.parent = parent
    return o

def cylinder(name, r, depth, loc, mat, coll, axis="Z", parent=None, seg=48):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=depth)
    rot = {"Y": Euler((math.pi / 2, 0, 0)), "X": Euler((0, math.pi / 2, 0))}.get(axis)
    if rot: bmesh.ops.rotate(bm, verts=bm.verts, matrix=rot.to_matrix())
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location = loc; me.materials.append(mat); coll.objects.link(o)
    if parent: o.parent = parent
    return o

def empty(name, loc, coll, rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); e.location = loc; e.rotation_euler = rot
    e.empty_display_size = 0.1; coll.objects.link(e); return e

def box_uv(o, scale=1.0):
    """World-space box-projected UVs so tiling textures keep real-world scale (1 UV unit = 1 m)."""
    if o.data.users > 1: o.data = o.data.copy()
    me = o.data; bm = bmesh.new(); bm.from_mesh(me)
    uvl = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    mw = o.matrix_world; nm = mw.to_3x3()
    for f in bm.faces:
        n = nm @ f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            p = mw @ l.vert.co
            l[uvl].uv = {0: (p.y * scale, p.z * scale), 1: (p.x * scale, p.z * scale), 2: (p.x * scale, p.y * scale)}[ax]
    bm.to_mesh(me); bm.free()

def planar_uv_xz(o):
    """0-1 UVs across an object's X/Z extent (for a screen surface showing an image)."""
    me = o.data
    if not me.uv_layers: me.uv_layers.new()
    uv = me.uv_layers.active.data
    xs = [v.co.x for v in me.vertices]; zs = [v.co.z for v in me.vertices]
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = ((co.x - min(xs)) / (max(xs) - min(xs)), (co.z - min(zs)) / (max(zs) - min(zs)))

def world_bbox(objs):
    P = []
    for o in objs:
        if o.type == "MESH": P += [o.matrix_world @ Vector(c) for c in o.bound_box]
    return [min(p.x for p in P), max(p.x for p in P), min(p.y for p in P), max(p.y for p in P), min(p.z for p in P), max(p.z for p in P)]

# ------------------------------------------------------------------ room
def build_room(spec, prefix="", dx=0.0):
    """
    spec = {
      "length": 4.572, "width": 3.658, "height": 3.048, "wall_t": 0.15,
      "cove": {"band": 0.45, "drop": 0.30},              # optional perimeter false ceiling
      "openings": [{"wall": "W", "from": 2.75, "to": 3.66, "z0": 0, "z1": 3.0}, ...],
      "open_sides": ["S"]                                # e.g. a railing over a stairwell
    }
    Walls: N (y = width), S (y = 0), W (x = 0), E (x = length).
    Openings are cut with boolean DIFFERENCE modifiers (kept live, so they can be edited).
    """
    L, W, H, t = spec["length"], spec["width"], spec["height"], spec.get("wall_t", 0.15)
    coll = collection(f"{prefix}Room") if prefix else collection("Room")
    wall = material("Wall", (0.78, 0.76, 0.72), 0.9)
    floor = material("Floor", (0.5, 0.5, 0.5), 0.6)
    objs = {}
    objs["Floor"] = box(f"{prefix}Floor", dx, dx + L, 0, W, -0.05, 0, floor, coll)
    objs["Ceiling"] = box(f"{prefix}Ceiling", dx, dx + L, 0, W, H, H + 0.15, wall, coll)
    sides = {"N": (dx - t, dx + L + t, W, W + t), "S": (dx - t, dx + L + t, -t, 0),
             "W": (dx - t, dx, 0, W), "E": (dx + L, dx + L + t, 0, W)}
    for s, (x0, x1, y0, y1) in sides.items():
        if s in spec.get("open_sides", []): continue
        objs[f"Wall_{s}"] = box(f"{prefix}Wall_{s}", x0, x1, y0, y1, 0, H, wall, coll)
    for i, op in enumerate(spec.get("openings", [])):
        w = objs.get(f"Wall_{op['wall']}")
        if not w: continue
        x0, x1, y0, y1 = sides[op["wall"]]
        if op["wall"] in "NS": x0, x1 = dx + op["from"], dx + op["to"]
        else: y0, y1 = op["from"], op["to"]
        cut = box(f"{prefix}Cut_{i}", x0 - 0.01, x1 + 0.01, y0 - 0.01, y1 + 0.01, op.get("z0", 0), op.get("z1", 2.1), wall, coll)
        cut.hide_render = True; cut.display_type = "WIRE"
        md = w.modifiers.new(f"Opening{i}", "BOOLEAN"); md.object = cut; md.operation = "DIFFERENCE"
    if spec.get("cove"):
        b, d = spec["cove"]["band"], spec["cove"]["drop"]
        z0 = H - d
        for n, ext in {"N": (0, L, W - b, W), "S": (0, L, 0, b), "W": (0, b, b, W - b), "E": (L - b, L, b, W - b)}.items():
            objs[f"Cove_{n}"] = box(f"{prefix}Cove_{n}", dx + ext[0], dx + ext[1], ext[2], ext[3], z0, H, wall, coll)
    return objs

# ------------------------------------------------------------------ geometry helpers
def toe_in(speaker_xy, listener_xy):
    """Z rotation (radians) so a front-at-local-minus-Y object faces the listener."""
    dx, dy = listener_xy[0] - speaker_xy[0], listener_xy[1] - speaker_xy[1]
    return math.atan2(dx, -dy)

def bookshelf_speaker(name, loc, listener_xy, coll, dims=(0.18, 0.23, 0.29), mats=None, parent=None):
    """Simple box speaker (W, D, H) with woofer + tweeter, front aimed at the listener.
    Prefer a real model (e.g. BlendKit) for renders; this is for layout checks."""
    mats = mats or {"cab": material("Spk_Black", (0.025, 0.025, 0.027), 0.35),
                    "drv": material("Spk_Driver", (0.04, 0.04, 0.045), 0.5, 0.3),
                    "tw": material("Spk_Tweeter", (0.35, 0.35, 0.37), 0.2, 0.9)}
    W, D, H = dims
    e = empty(name, loc, coll, (0, 0, toe_in(loc[:2], listener_xy)))
    if parent: e.parent = parent
    box(name + "_Cab", -W / 2, W / 2, -D / 2, D / 2, 0, H, mats["cab"], coll, 0.006, e)
    cylinder(name + "_Woofer", min(W, H) * 0.34, 0.012, (0, -D / 2 - 0.006, H * 0.35), mats["drv"], coll, "Y", e)
    cylinder(name + "_Tweeter", 0.016, 0.012, (0, -D / 2 - 0.006, H * 0.78), mats["tw"], coll, "Y", e)
    return e

def speaker_stand(name, x, y, height, coll, mat=None, base=0.26):
    mat = mat or material("Stand_Steel", (0.03, 0.03, 0.03), 0.3, 0.85)
    e = empty(name, (x, y, 0), coll)   # unrotated so the base fits tight gaps
    box(name + "_Base", -base / 2, base / 2, -base / 2, base / 2, 0, 0.02, mat, coll, 0.004, e)
    box(name + "_Column", -0.03, 0.03, -0.03, 0.03, 0.02, height - 0.02, mat, coll, 0.004, e)
    box(name + "_Top", -0.09, 0.09, -0.1, 0.1, height - 0.02, height, mat, coll, 0.003, e)
    return e

def ceiling_speaker(name, x, y, ceiling_z, coll, dia=0.23, mat=None):
    mat = mat or material("Ceiling_Grille", (0.8, 0.8, 0.78), 0.45, 0.6)
    return cylinder(name, dia / 2, 0.012, (x, y, ceiling_z - 0.006), mat, coll, "Z")

def projection_screen(prefix, centre_x, bottom_z, view_w, view_h, wall_y, coll, border=0.06, depth=0.04, mats=None):
    """Fixed-frame screen on the north wall. Returns (surface, surface_y)."""
    mats = mats or {"frame": material("Screen_Frame_Velvet", (0.006, 0.006, 0.007), 1.0, sheen=0.6),
                    "surf": material("Screen_Surface", (0.85, 0.85, 0.85), 0.9)}
    x0, x1, z0, z1 = centre_x - view_w / 2, centre_x + view_w / 2, bottom_z, bottom_z + view_h
    yb = wall_y - depth
    box(prefix + "Screen_Frame_Top", x0 - border, x1 + border, yb, wall_y, z1, z1 + border, mats["frame"], coll, 0.004)
    box(prefix + "Screen_Frame_Bottom", x0 - border, x1 + border, yb, wall_y, z0 - border, z0, mats["frame"], coll, 0.004)
    box(prefix + "Screen_Frame_L", x0 - border, x0, yb, wall_y, z0, z1, mats["frame"], coll, 0.004)
    box(prefix + "Screen_Frame_R", x1, x1 + border, yb, wall_y, z0, z1, mats["frame"], coll, 0.004)
    s = box(prefix + "Screen_Surface", x0, x1, yb + 0.006, yb + 0.008, z0, z1, mats["surf"], coll)
    return s, yb + 0.006

def projector_beam(name, lens, screen_x0, screen_x1, screen_z0, screen_z1, screen_y, coll):
    """Translucent pyramid from the lens to the screen corners - for clearance checks (hidden in renders)."""
    mat = material("Proj_Beam", (0.8, 0.85, 1.0), 0.5, emit=(0.8, 0.85, 1.0), strength=0.3)
    if hasattr(mat, "blend_method"): mat.blend_method = "BLEND"
    bm = bmesh.new()
    vs = [bm.verts.new(Vector(lens))] + [bm.verts.new(Vector(c)) for c in
          ((screen_x0, screen_y, screen_z0), (screen_x1, screen_y, screen_z0), (screen_x1, screen_y, screen_z1), (screen_x0, screen_y, screen_z1))]
    for i in range(4): bm.faces.new((vs[0], vs[1 + i], vs[1 + (i + 1) % 4]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); me.materials.append(mat); coll.objects.link(o); o.hide_render = True
    return o

def inverted_projector_on_pole(prefix, lens_xyz, body_whd, lens_local_xz, ceiling_z, coll, mats=None):
    """
    Generic ceiling-mounted projector, upside down on a drop pole.
    body_whd: (W, H, D) from the spec sheet; lens_local_xz: lens centre (x from body centre, z from body bottom)
    measured on the UPRIGHT unit. Returns the parent empty.
    Use av_calc.py offset to choose lens_xyz[2] first.
    """
    mats = mats or {"body": material("Proj_Body", (0.8, 0.8, 0.79), 0.42), "front": material("Proj_Front", (0.06, 0.06, 0.065), 0.35),
                    "glass": material("Lens_Glass", (0, 0, 0.01), 0.02), "pole": material("Mount_Black", (0.02, 0.02, 0.02), 0.4, 0.7)}
    W, H, D = body_whd; lx, lz = lens_local_xz
    # rotate 180 deg about Y: local x flips, local z flips; front stays +Y
    P = empty(prefix + "Projector", (lens_xyz[0] + lx, lens_xyz[1] - D / 2 - 0.012, lens_xyz[2] + lz), coll, (0, math.pi, 0))
    box(prefix + "Proj_Body", -W / 2, W / 2, -D / 2, D / 2, 0.0, H, mats["body"], coll, 0.014, P)
    box(prefix + "Proj_FrontBand", -W / 2 + 0.006, W / 2 - 0.006, D / 2 - 0.004, D / 2 + 0.002, 0.02, H - 0.008, mats["front"], coll, 0.008, P)
    cylinder(prefix + "Proj_Lens", 0.03, 0.02, (lx, D / 2 + 0.008, lz), mats["front"], coll, "Y", P)
    cylinder(prefix + "Proj_LensGlass", 0.026, 0.004, (lx, D / 2 + 0.018, lz), mats["glass"], coll, "Y", P)
    top = P.location.z
    box(prefix + "Mount_Plate", P.location.x - 0.1, P.location.x + 0.1, P.location.y - 0.08, P.location.y + 0.08, top, top + 0.01, mats["pole"], coll, 0.003)
    cylinder(prefix + "Mount_Pole", 0.02, ceiling_z - (top + 0.01), (P.location.x, P.location.y, (ceiling_z + top + 0.01) / 2), mats["pole"], coll, "Z")
    cylinder(prefix + "Mount_CeilingPlate", 0.06, 0.008, (P.location.x, P.location.y, ceiling_z - 0.004), mats["pole"], coll, "Z")
    return P

# ------------------------------------------------------------------ variants
def duplicate_tree(root, coll, prefix, offset):
    """Copy an object hierarchy into another collection with a name prefix and x offset (mesh data shared)."""
    m = {}
    for o in [root] + list(root.children_recursive):
        n = o.copy(); n.name = prefix + o.name; coll.objects.link(n); m[o] = n
    for o, n in m.items():
        if o.parent in m:
            n.parent = m[o.parent]; n.matrix_parent_inverse = o.matrix_parent_inverse.copy()
    m[root].location = root.location + Vector(offset)
    return m[root]

def remap_materials(coll, mapping, uv=True):
    """Swap materials by name inside a collection (e.g. placeholder -> BlendKit PBR) and box-UV what changed."""
    changed = 0
    for o in coll.all_objects:
        if o.type != "MESH": continue
        hit = False
        if any(s.material and s.material.name in mapping for s in o.material_slots) and o.data.users > 1:
            o.data = o.data.copy()   # duplicates share mesh data: copy first or the original changes too
        for s in o.material_slots:
            if s.material and s.material.name in mapping:
                s.material = mapping[s.material.name]; hit = True
        if hit:
            changed += 1
            if uv: box_uv(o)
    return changed
