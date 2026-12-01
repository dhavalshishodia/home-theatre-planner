"""
blendkit_tools.py - search BlendKit's public API and pull assets into Blender
through the BlendKit add-on (must be installed and logged in for downloads).

Search works from plain Python (no Blender needed):
    python3 blendkit_tools.py "bookshelf speaker" --type model
    python3 blendkit_tools.py "grey carpet" --type material

Inside Blender:
    exec(open('blendkit_tools.py').read())
    results = search("polk speaker", "model")
    download_model(results[0]["id"], location=(0, -16, 0))   # park it off-stage, inspect, then move
    download_material("f091ee26-...", target_object="Carpet")  # replaces slot 0 on that object

Notes learned the hard way:
  * Downloads are asynchronous - wait 20-60 s, then look for the new objects.
  * Models arrive as an EMPTY with children inside their own collection. Check
    which way the front faces before placing (one speaker model faced +Y).
  * To reuse a model several times, set collection.instance_offset to the
    download location, exclude that collection from the view layer, and add
    collection-instance empties.
  * BlendKit materials map textures by UV: run ht_blender.box_uv() on targets.
  * Check that a material's base colour suits the brief: a "painted plaster"
    texture was mid-grey and had to be lifted to off-white with a map-range +
    multiply node.
  * Free assets only by default (is_free:true); respect each asset's licence
    and never commit downloaded assets to a public repo.
"""
import json, sys, urllib.parse, urllib.request

API = "https://www.blenderkit.com/api/v1/search/"

def search(text, asset_type="model", n=8, free_only=True):
    q = f"{text} asset_type:{asset_type}" + (" is_free:true" if free_only else "") + " order:-score"
    url = API + "?query=" + urllib.parse.quote(q) + f"&page_size={n}"
    data = json.load(urllib.request.urlopen(url, timeout=20))
    out = []
    for a in data.get("results", []):
        d = a.get("dictParameters", {}) or {}
        out.append({"id": a["assetBaseId"], "name": a["name"],
                    "dims_m": [round(d.get(k, 0) or 0, 3) for k in ("dimensionX", "dimensionY", "dimensionZ")],
                    "faces": d.get("faceCount"), "free": a.get("isFree")})
    return out

def download_model(asset_base_id, location=(0, -16, 0), rotation=(0, 0, 0)):
    import bpy
    return bpy.ops.scene.blenderkit_download(asset_index=-1, asset_base_id=asset_base_id,
                                             model_location=location, model_rotation=rotation)

def download_material(asset_base_id, target_object, slot=0):
    import bpy
    return bpy.ops.scene.blenderkit_download(asset_index=-1, asset_base_id=asset_base_id,
                                             target_object=target_object, material_target_slot=slot)

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(); p.add_argument("query"); p.add_argument("--type", default="model"); p.add_argument("-n", type=int, default=8)
    a = p.parse_args()
    for r in search(a.query, a.type, a.n): print(json.dumps(r))
