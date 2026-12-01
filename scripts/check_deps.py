#!/usr/bin/env python3
"""
check_deps.py - report which optional tools are available for each part of the skill.

    python3 scripts/check_deps.py

Nothing here is required for the core advice; the calculators need only Python 3.8+.
"""
import importlib.util, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))

def have_cmd(*names):
    return next((n for n in names if shutil.which(n)), None)

def node_has_docx():
    if not shutil.which("node"): return False
    for d in (os.path.join(HERE, "proposal"), os.getcwd()):
        r = subprocess.run(["node", "-e", "require('docx')"], cwd=d, capture_output=True)
        if r.returncode == 0: return True
    return False

def main():
    rows = []
    ok_py = sys.version_info >= (3, 8)
    rows.append(("Calculators (av_calc.py)", "Python 3.8+", ok_py, f"Python {sys.version.split()[0]}"))
    rows.append(("Unit tests", "Python unittest", ok_py, "python3 -m unittest discover -s tests"))
    mpl = importlib.util.find_spec("matplotlib") is not None
    rows.append(("Floor/ceiling plans (draw_plans.py)", "matplotlib", mpl, "pip install matplotlib"))
    rows.append(("REW export reader (rew_import.py)", "Python only", ok_py, ""))
    node = have_cmd("node")
    rows.append(("Proposal builder", "Node.js", bool(node), "https://nodejs.org"))
    rows.append(("Proposal builder", "npm package docx", node_has_docx(), "cd scripts/proposal && npm install"))
    so = have_cmd("soffice", "libreoffice")
    rows.append(("Proposal PDF export", "LibreOffice (soffice)", bool(so), "install LibreOffice"))
    pp = have_cmd("pdftoppm")
    rows.append(("Proposal page preview", "poppler (pdftoppm)", bool(pp), "install poppler-utils"))
    rows.append(("3D model / renders", "Blender 4.x/5.x + a Blender MCP server", None, "check from the chat: ask for scene info"))
    rows.append(("Real assets / materials", "BlendKit add-on (logged in)", None, "install inside Blender"))
    w = max(len(r[0]) for r in rows); w2 = max(len(r[1]) for r in rows)
    for part, need, ok, hint in rows:
        mark = "OK " if ok else ("?  " if ok is None else "-- ")
        print(f"{mark} {part:<{w}}  {need:<{w2}}  {'' if ok else hint}")
    print("\nOK = available, -- = missing (only that feature is affected), ? = check inside Blender")

if __name__ == "__main__":
    main()
