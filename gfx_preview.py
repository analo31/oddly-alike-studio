# Проверка графиков: рисует каждый график выпуска и сохраняет последний кадр (для проверки до полного запуска)
import os, sys, glob, shutil
os.environ.setdefault("WORK_DIR", "/tmp/gfxw"); os.makedirs(os.environ["WORK_DIR"], exist_ok=True)
src = open("studio.py", encoding="utf-8").read()
cut = src.index("PLAN, SEC_END, HUDH = [], set(), []")
ns = {"__name__": "gfx"}; exec(compile(src[:cut] + "\nPLAN = []\n", "studio_head", "exec"), ns)
TPL = ns["TPL"]; RAW = [x for x in ns["_RAW"] if x != "---" and x[4][0] not in ("b3d", "real")]
from manim import Scene, tempconfig
os.makedirs("previews", exist_ok=True); seen = set()
for k, x in enumerate(RAW):
    kind, params = x[4]; key = kind + str(sorted(params.items()))
    if key in seen: continue
    seen.add(key)
    class S(Scene):
        def construct(self):
            TPL[kind](self, ns["LEFT_ZONE"], 6.2, **params); self.wait(0.3)
    name = f"g{k:02d}_{kind}"
    try:
        with tempconfig({"quality": "low_quality", "save_last_frame": True, "output_file": name, "media_dir": "/tmp/gfxmedia", "disable_caching": True}):
            S().render()
        f = (glob.glob(f"/tmp/gfxmedia/images/**/{name}*.png", recursive=True) or [None])[0]
        if f: shutil.copy(f, f"previews/{name}.png"); print("ok", name, flush=True)
    except Exception as e:
        print("FAIL", name, type(e).__name__, str(e)[:300], flush=True)
