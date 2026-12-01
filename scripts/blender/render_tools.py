"""
render_tools.py - photoreal render setup and a non-blocking render queue.

    exec(open('render_tools.py').read())
    setup_cycles(samples=512)
    evening_lighting(["Cove_LED_N", "Cove_LED_S"], sconces=["Sconce_Up"])
    cam = level_camera("Render_1", (2.5, 0.4, 1.3), look_at_xy=(2.52, 3.6), lens=20, shift_y=0.02, focus_m=3.2)
    film_frame_on_screen("Screen_Surface", "/path/to/still.png")   # or make_placeholder_frame()
    queue_renders([("Render_1", "/out/1.png"), ("Render_2", "/out/2.png")],
                  show=["A_Variant"], hide=["B_Variant", "C_Variant"])

Why a queue: a 1080p, 512-sample Cycles frame takes ~1-2 min on an Apple
M-series GPU, longer elsewhere. Calling bpy.ops.render.render directly from a
remote "execute code" tool can exceed its timeout. queue_renders() runs one
frame per Blender timer tick, writes a _done.txt marker at the end, and
restores collection visibility. Poll for the marker instead of blocking.

Recipe that read as photographic in testing (see references/rendering.md):
  * lights ON (warm 2700 K cove + sconce) with the film playing - a dark
    "movie mode" room looks like CGI
  * level cameras (pitch 90 deg, roll 0) with lens shift for framing - vertical
    lines stay vertical, like interior photography
  * focus by DISTANCE, not by object - generated meshes often have their origin
    at the world origin, which throws focus off
  * AgX view transform, exposure 0, f/4 depth of field
  * real PBR materials (BlendKit), bevels on every hard edge, skirting boards,
    closed doors (open doorways show black voids), a rug and a coffee table
"""
import bpy, math, os
from mathutils import Vector

def setup_cycles(samples=512, res=(1920, 1080), device="GPU"):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    try: s.cycles.device = device
    except Exception: pass
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = 0.008
    s.cycles.use_denoising = True
    try: s.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception: pass
    s.cycles.max_bounces = 12; s.cycles.diffuse_bounces = 6; s.cycles.glossy_bounces = 6
    s.render.resolution_x, s.render.resolution_y = res; s.render.resolution_percentage = 100
    s.view_settings.view_transform = "AgX"
    try: s.view_settings.look = "AgX - Medium High Contrast"
    except Exception: pass
    s.view_settings.exposure = 0.0

def evening_lighting(coves, sconces=(), cove_w=45.0, sconce_w=(25.0, 15.0), warm=(1.0, 0.74, 0.48), world=0.3):
    for n in coves:
        L = bpy.data.objects[n].data; L.energy = cove_w; L.color = warm
    for i, n in enumerate(sconces):
        L = bpy.data.objects[n].data; L.energy = sconce_w[min(i, len(sconce_w) - 1)]; L.color = warm
    w = bpy.context.scene.world
    if w and w.use_nodes:
        bg = w.node_tree.nodes.get("Background")
        if bg: bg.inputs["Color"].default_value = (0.01, 0.012, 0.02, 1); bg.inputs["Strength"].default_value = world

def level_camera(name, loc, look_at_xy, lens=18, shift_y=0.0, focus_m=None, fstop=4.0, coll=None):
    cam = bpy.data.objects.get(name)
    if not cam:
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        (coll or bpy.context.scene.collection).objects.link(cam)
    cam.location = loc
    yaw = math.atan2(look_at_xy[1] - loc[1], look_at_xy[0] - loc[0]) - math.pi / 2
    cam.rotation_euler = (math.radians(90), 0, yaw)
    cam.data.lens = lens; cam.data.sensor_width = 36; cam.data.shift_y = shift_y
    cam.data.dof.use_dof = focus_m is not None
    if focus_m: cam.data.dof.focus_object = None; cam.data.dof.focus_distance = focus_m; cam.data.dof.aperture_fstop = fstop
    return cam

def film_frame_on_screen(surface_name, image_path, strength=3.0):
    """Make a screen surface emit an image (needs 0-1 UVs: ht_blender.planar_uv_xz)."""
    o = bpy.data.objects[surface_name]
    m = bpy.data.materials.new(surface_name + "_Playing"); m.use_nodes = True
    t = m.node_tree; t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial"); em = t.nodes.new("ShaderNodeEmission")
    tex = t.nodes.new("ShaderNodeTexImage"); uv = t.nodes.new("ShaderNodeTexCoord")
    tex.image = bpy.data.images.load(image_path) if isinstance(image_path, str) else image_path
    em.inputs["Strength"].default_value = strength
    t.links.new(uv.outputs["UV"], tex.inputs["Vector"]); t.links.new(tex.outputs["Color"], em.inputs["Color"])
    t.links.new(em.outputs["Emission"], out.inputs["Surface"])
    o.data.materials.clear(); o.data.materials.append(m)
    return m

def make_placeholder_frame(name="Screen_Film_Frame", w=1920, h=1080):
    """Copyright-free sunset-over-mountains frame (a drawing - a real film still looks more photographic)."""
    import numpy as np
    y = np.linspace(0, 1, h)[:, None]; x = np.linspace(0, 1, w)[None, :]
    hor, mid, top = np.array([1.0, .72, .38]), np.array([.85, .38, .18]), np.array([.05, .09, .25])
    c1 = np.clip((y - .42) / .18, 0, 1); c2 = np.clip((y - .6) / .4, 0, 1)
    col = (hor * (1 - c1)[..., None] + mid * c1[..., None]) * (1 - c2)[..., None] + top * c2[..., None]
    col = np.broadcast_to(col, (h, w, 3)).copy()
    d = np.sqrt(((x - .62) * 1.78) ** 2 + (y - .47) ** 2)
    col += np.array([1, .8, .5]) * np.exp(-(d / .05) ** 2)[..., None] * 1.5
    xs = np.linspace(0, 1, w)
    for base, amp, fr, lc in [(.50, .05, (1.3, 3.1), (.35, .2, .25)), (.46, .06, (.9, 2.7), (.18, .1, .15)), (.42, .05, (1.7, 4.3), (.06, .04, .07))]:
        r = (base + amp * (np.sin(2 * np.pi * fr[0] * xs) + .5 * np.sin(2 * np.pi * fr[1] * xs + 1)))[None, :]
        m = (y < r) & (y > .3); col[np.broadcast_to(m, (h, w))] = np.array(lc)
    yy = np.arange(h); ref = (0.6 * h - yy).astype(int).clip(0, h - 1); lake = yy < int(.3 * h)
    col[lake] = col[ref[lake]] * .55
    img = np.ones((h, w, 4), np.float32); img[..., :3] = np.clip(col, 0, 4) ** 2.2   # sRGB-ish -> linear
    im = bpy.data.images.get(name) or bpy.data.images.new(name, w, h, float_buffer=True)
    im.pixels.foreach_set(img.ravel()); im.pack(); return im

def queue_renders(jobs, show=(), hide=(), done_marker=None):
    """jobs: [(camera_name, output_path), ...]. Non-blocking; writes <outdir>/_done.txt when finished."""
    s = bpy.context.scene
    saved = {c.name: c.hide_render for c in bpy.data.collections}
    for n in show: bpy.data.collections[n].hide_render = False
    for n in hide: bpy.data.collections[n].hide_render = True
    outdir = os.path.dirname(jobs[0][1]); os.makedirs(outdir, exist_ok=True)
    marker = done_marker or os.path.join(outdir, "_done.txt")
    if os.path.exists(marker): os.remove(marker)
    state = {"i": 0}
    def tick():
        i = state["i"]
        if i >= len(jobs):
            for n, v in saved.items():
                if n in bpy.data.collections: bpy.data.collections[n].hide_render = v
            open(marker, "w").write("done"); return None
        cam, path = jobs[i]; s.camera = bpy.data.objects[cam]; s.render.filepath = path
        bpy.ops.render.render(write_still=True); state["i"] += 1; return 0.5
    bpy.app.timers.register(tick, first_interval=1.0)
    return marker
