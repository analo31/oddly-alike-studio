# ================= СТУДИЯ: ВЫПУСК 7 «What Happens to Your Body When You Don't Sleep for 7 Days» — версия «ДЖОН v2» (10 минут) =================
# Стиль: анимированные бумажные силуэты (сцены-истории, один акцентный цвет) + графика Manim на тёплой бумажной стене + немного Pixabay + ведущий (хромакей FFmpeg) + голос Orpheus «leo».
# Контроль качества: нейросеть Qwen2.5-VL смотрит каждую вставку стока, каждую 3D-сцену и каждый кадр лица ведущего; плохое заменяется. Отчёт: qa_report.csv
# Kaggle: Accelerator → GPU T4 x2, Internet On. Input: host-voxel (кадры ведущего A0.png…). Ключ Pixabay — в Add-ons → Secrets (PIXABAY_KEY).
# Музыка: 2–3 трека с "music" в имени файла в Input (или код сыграет тихий фон).
SECONDS = None        # None = всё видео. Для пробы поставь 120 (проба сохранится как episode7_test.mp4)
import os
PIXABAY_KEY = os.environ.get("PIXABAY_KEY", "")   # ключ Pixabay берётся из секрета GitHub (в коде его нет)
FPS     = 60          # итоговое видео 60 кадров/с
MUSIC_DB = -24        # громкость фоновой музыки (−20 громче, −28 тише)
# =====================================================================================================

# =====================================================================================================
import os, re, sys, json, glob, math, random, subprocess, urllib.request
try: import cv2
except Exception: cv2 = None
import numpy as np
from PIL import Image, ImageFilter, ImageDraw
from scipy import ndimage
from scipy.io import wavfile
INDIR = os.environ.get("IN_DIR", "/kaggle/input")
WORK = os.environ.get("WORK_DIR", "/kaggle/working")
VERT = json.loads(os.environ.get("EP_VERT") or "null")   # вертикальный шортс 9:16: заново рендерим выбранный кусок (задаёт ячейка шортсов)
CLIPDIR = ("clips_v_" + VERT["name"]) if VERT else ("clips_test" if SECONDS else "clips_john")
os.makedirs(WORK, exist_ok=True)
_DRV = "/content/drive/MyDrive/oddly_alike/john"                        # Colab: запасная копия на Google Диске
if os.path.isdir("/content/drive/MyDrive"):
    import shutil as _sh, threading as _th, time
    os.makedirs(_DRV, exist_ok=True); os.makedirs(WORK, exist_ok=True)
    def _cp(src, dst):
        for root, _, fs in os.walk(src):
            for f_ in fs:
                a_ = os.path.join(root, f_); b_ = os.path.join(dst, os.path.relpath(a_, src))
                if os.path.exists(b_) and os.path.getsize(b_) == os.path.getsize(a_): continue
                os.makedirs(os.path.dirname(b_), exist_ok=True)
                try: _sh.copy(a_, b_ + ".part"); os.replace(b_ + ".part", b_)
                except Exception: pass
    _cp(_DRV, WORK); print("Google Диск: продолжаю с сохранённого (папка oddly_alike/john)", flush=True)
    def _bk():
        while True:
            time.sleep(60)
            for n_ in ("narration_john.wav", "shots_john.json"):
                if os.path.exists(os.path.join(WORK, n_)): _cp_one = os.path.join(WORK, n_); _sh.copy(_cp_one, os.path.join(_DRV, n_))
            for d_ in ("voice_john", "clips_john"):
                if os.path.isdir(os.path.join(WORK, d_)): _cp(os.path.join(WORK, d_), os.path.join(_DRV, d_))
            for n_ in ("episode7_full.mp4",):
                p_ = os.path.join(WORK, n_)
                if os.path.exists(p_) and time.time() - os.path.getmtime(p_) > 90: _sh.copy(p_, os.path.join(_DRV, n_))
    _th.Thread(target=_bk, daemon=True).start()
def files(*pats):
    out = []
    for p in pats: out += glob.glob(os.path.join(INDIR, "**", p), recursive=True)
    return sorted(set(out))

MANIM_STUB = r'''
import numpy as np
class Anim:
    def __init__(self, *a, **k): pass
class Mob:
    def __init__(self, *a, **k):
        self.children = [x for x in a if isinstance(x, Mob)]; self.width = 1.0; self.height = 1.0; self._c = np.zeros(3)
    def __getattr__(self, n):
        if n.startswith("__"): raise AttributeError(n)
        if n == "animate": return AnimProxy()
        if n.startswith("get_") : return lambda *a, **k: np.zeros(3)
        return lambda *a, **k: self
    @property
    def animate(self): return AnimProxy()
    def __iter__(self): return iter(self.children or [Mob(), Mob()])
    def __len__(self): return max(2, len(self.children))
    def __getitem__(self, i):
        ch = self.children or [Mob() for _ in range(20)]
        r = ch[i]; return r if not isinstance(i, slice) else Mob(*r)
    def add(self, *a): self.children += list(a); return self
    def get_value(self): return 0.5
class AnimProxy:
    def __call__(self, *a, **k): return self
    def __getattr__(self, n): return lambda *a, **k: self
UP, DOWN, LEFT, RIGHT, ORIGIN = np.array([0,1.,0]), np.array([0,-1.,0]), np.array([-1.,0,0]), np.array([1.,0,0]), np.zeros(3)
UL, UR, DL, DR = UP+LEFT, UP+RIGHT, DOWN+LEFT, DOWN+RIGHT
OUT = IN = np.array([0,0,1.])
PI = np.pi; TAU = 2*np.pi; DEGREES = PI/180
WHITE = "#FFFFFF"; BLACK = "#000"; GREY_B = GREY_D = GREY = YELLOW = RED = BLUE = GREEN = "#888"
BOLD = "BOLD"; MEDIUM = "MEDIUM"; NORMAL = "NORMAL"
class _RF:
    def __getattr__(self, n): return lambda t: t
rate_functions = _RF(); linear = there_and_back = smooth = lambda t: t
class config: pass
class Scene:
    def __init__(self): pass
    def play(self, *a, **k):
        for x in a: assert isinstance(x, (Anim, AnimProxy, Mob)) or x is None, type(x)
    def add(self, *a): pass
    def remove(self, *a): pass
    def wait(self, *a): pass
    def clear(self): pass
    def bring_to_front(self, *a): pass
def always_redraw(f): f(); return Mob()
def interpolate_color(*a): return "#888"
def __getattr__(n):
    if n[0].isupper(): 
        return type(n, (Mob,), {}) if not any(x in n for x in ("Fade","Create","Grow","Rotate","Move","Write","Flash","Indicate","Lagged","Animation","Succession","Wait","Transform","Uncreate","Spin","Circumscribe","Shrink","DrawBorder","Wiggle","ApplyWave","Homotopy","Restore","Unwrite","Count")) else Anim
    raise AttributeError(n)

__all__ = [k for k in dir() if not k.startswith('_') and k not in ('np',)]
'''
# ---------- 1. ставим Manim (один раз за сессию, 2–4 минуты) ----------
_READY = [] if VERT else [d for d in glob.glob(os.path.join(INDIR, "**", "clips_john"), recursive=True) if len(glob.glob(os.path.join(d, "*.mp4"))) >= 100]
try:
    import manim
except Exception:
    if _READY:                     # все сцены уже готовы во входных данных → нужна только склейка, Manim не ставим
        print("Сцены уже готовы во входных данных — Manim не нужен, сразу к сборке", flush=True)
        import types
        _stub = types.ModuleType("manim"); exec(MANIM_STUB, _stub.__dict__); sys.modules["manim"] = _stub
        sys.modules["manimpango"] = types.ModuleType("manimpango")
    else:
        print("Ставлю Manim (5–10 минут)…", flush=True)
        _env = dict(os.environ, DEBIAN_FRONTEND="noninteractive")
        r = subprocess.run("timeout 600 apt-get -qq update; timeout 900 apt-get -qq install -y --no-install-recommends libcairo2-dev libpango1.0-dev pkg-config ffmpeg",
                           shell=True, env=_env, capture_output=True, text=True)
        print("  системные пакеты:", "ок" if r.returncode == 0 else "код " + str(r.returncode) + " " + r.stderr[-300:], flush=True)
        r = subprocess.run(f"timeout 1200 {sys.executable} -m pip install -q --progress-bar off manim", shell=True, capture_output=True, text=True)
        print("  manim:", "ок" if r.returncode == 0 else "код " + str(r.returncode) + " " + (r.stderr or r.stdout)[-400:], flush=True)
from manim import *
import manimpango
FONT = "Montserrat"
HUDF = os.path.join(WORK, "Bungee.ttf")                                  # фирменный шрифт канала: шкала и подписи
if not os.path.exists(HUDF):
    if files("Bungee*.ttf"):
        import shutil; shutil.copy(files("Bungee*.ttf")[0], HUDF)
    else:
        try: urllib.request.urlretrieve("https://github.com/google/fonts/raw/main/ofl/bungee/Bungee-Regular.ttf", HUDF)
        except Exception as _e: print("шрифт Bungee не скачался — будет Montserrat:", str(_e)[:80])
fp = os.path.join(WORK, "Montserrat.ttf")
if not os.path.exists(fp) and files("Montserrat*.ttf"):
    import shutil; shutil.copy(files("Montserrat*.ttf")[0], fp)      # шрифт из входных данных — интернет не нужен
if not os.path.exists(fp):
    try: urllib.request.urlretrieve("https://github.com/google/fonts/raw/main/ofl/montserrat/Montserrat%5Bwght%5D.ttf", fp)
    except Exception as e: print("шрифт не скачался:", e)
try: manimpango.register_font(fp)
except Exception: FONT = "Sans"
config.pixel_width, config.pixel_height, config.frame_rate = (1080, 1920, 60) if VERT else (1920, 1080, 60)
if VERT: config.frame_height, config.frame_width = 14.222, 8.0
config.background_color = "#000000"   # графика рисуется на чёрном и потом ложится «мелом» на доску
config.media_dir = os.path.join(WORK, "manim"); config.disable_caching = True; config.verbosity = "ERROR"
config.progress_bar = "none"

# ---------- 3. стиль канала ----------
TEAL, CORAL, PURP, YEL, CREAM, OUTL = "#3FB6B0", "#EF6F5E", "#7B68C8", "#F2C14E", "#F6ECDA", "#1B1F2E"
ANTC, SOIL1, SOIL2, SOIL3 = "#C8553D", "#6B4430", "#553422", "#3E2618"
RIGHT_ZONE = RIGHT*3.3          # герой слева → графика справа
LEFT_ZONE = LEFT*3.1 + DOWN*0.65 # герой справа → графика слева (ниже, чтобы заголовок не уходил под шкалу в углу)
def T(s, size=44, color=WHITE, w=BOLD):
    return Text(s, font=FONT, weight=w, font_size=size, color=color)
def fmt(n): return f"{int(round(n)):,}".replace(",", " ")
def make_ant(s=1.0, col=ANTC, dirn=1, crown=False):
    g = VGroup()
    kw = dict(fill_color=col, fill_opacity=1, stroke_color=OUTL, stroke_width=4*s)
    abd = Ellipse(width=1.0*s, height=0.72*s, **kw).move_to([-0.62*s*dirn, 0.06*s, 0])
    pet = Ellipse(width=0.17*s, height=0.13*s, **kw).move_to([-0.11*s*dirn, 0.0, 0])
    tho = Ellipse(width=0.46*s, height=0.32*s, **kw).move_to([0.13*s*dirn, 0.0, 0])
    head = Circle(radius=0.27*s, **kw).move_to([0.58*s*dirn, 0.14*s, 0])
    shine = Ellipse(width=0.42*s, height=0.16*s, fill_color=WHITE, fill_opacity=0.25, stroke_width=0).move_to(abd.get_center() + [0.05*s*dirn, 0.16*s, 0])
    eye = Circle(radius=0.085*s, fill_color=WHITE, fill_opacity=1, stroke_color=OUTL, stroke_width=2*s).move_to([0.67*s*dirn, 0.2*s, 0])
    pup = Dot([0.7*s*dirn, 0.2*s, 0], radius=0.045*s, color=OUTL)
    ants = VGroup(*[VMobject(stroke_color=OUTL, stroke_width=4*s).set_points_smoothly(
        [[(0.55+dx)*s*dirn, 0.38*s, 0], [(0.72+dx)*s*dirn, 0.78*s, 0], [(1.02+dx)*s*dirn, 0.82*s, 0]]) for dx in (0, 0.1)])
    legs_far, legs_near = VGroup(), VGroup()
    g.legs = []
    for far in (True, False):
        for i, (hx, bx) in enumerate(((-0.02, -0.42), (0.13, 0.12), (0.26, 0.62))):
            m = VMobject(stroke_color=("#55303A" if far else OUTL), stroke_width=(4 if far else 5)*s)
            ph = (i % 2)*math.pi + (math.pi if far else 0)
            g.legs.append((m, hx, bx, ph)); (legs_far if far else legs_near).add(m)
    if crown:
        cr = Polygon([-0.2, 0, 0], [-0.24, 0.26, 0], [-0.1, 0.12, 0], [0, 0.3, 0], [0.1, 0.12, 0], [0.24, 0.26, 0], [0.2, 0, 0],
                     fill_color=YEL, fill_opacity=1, stroke_color=OUTL, stroke_width=3*s).scale(s).move_to(head.get_top() + UP*0.12*s)
    else: cr = VGroup()
    g.add(legs_far, ants, abd, pet, tho, head, shine, eye, pup, cr, legs_near)
    g.tho, g.s, g.dirn, g.t, g.speed = tho, s, dirn, 0.0, 0.0
    def legs_upd(mob, dt):
        mob.t += dt*mob.speed
        c = mob.tho.get_center(); s_ = mob.s; d_ = mob.dirn
        for (m, hx, bx, ph) in mob.legs:
            a = mob.t*9 + ph
            hip = c + np.array([hx*s_*d_, -0.08*s_, 0])
            lift = 0.08*s_*max(0, math.cos(a)) if mob.speed > 0 else 0
            foot = c + np.array([(bx + 0.13*math.sin(a)*(1 if mob.speed > 0 else 0))*s_*d_, -0.58*s_ + lift, 0])
            knee = (hip + foot)/2 + np.array([0.06*s_*d_*(1 if bx > 0 else -1), 0.20*s_, 0])
            m.set_points_as_corners([hip, knee, foot])
    g.add_updater(legs_upd); legs_upd(g, 0)
    return g
def walk_anim(ant, path, speed=1.3):
    """анимация ходьбы по пути: двигается трекер, а муравей следует за ним — лапки шагают"""
    tr = ValueTracker(0); lift = UP*0.30*ant.s
    def follow(m): m.move_to(path.point_from_proportion(min(1, max(0, tr.get_value()))) + lift)
    ant.add_updater(follow); ant.speed = speed; follow(ant)
    return tr
def blob(c, r, seed, color, n=9):
    rr = random.Random(seed); pts = []
    for i in range(n):
        a = i/n*TAU; k = r*rr.uniform(0.7, 1.15); pts.append(c + np.array([k*math.cos(a), k*math.sin(a)*0.8, 0]))
    v = VMobject(fill_color=color, fill_opacity=1, stroke_width=0); v.set_points_smoothly(pts + [pts[0]]); return v
def galaxy(n=420, r=2.2, seed=3):
    rr = random.Random(seed); g = VGroup()
    for i in range(n):
        arm = i % 2; q = rr.random()**0.8; a = arm*PI + q*4.6 + rr.gauss(0, 0.25); d = 0.15 + r*q
        col = rr.choice([WHITE, YEL, CREAM, "#9FD8FF", PURP])
        g.add(Dot([d*math.cos(a), d*math.sin(a)*0.62, 0], radius=rr.uniform(0.012, 0.04), color=col).set_opacity(rr.uniform(0.5, 1)))
    core = Dot(radius=0.32, color="#FFF3C4").set_opacity(0.9)
    return VGroup(core, g)
def stars_bg(n=120, seed=1):
    rr = random.Random(seed)
    return VGroup(*[Dot([rr.uniform(-7.2, 7.2), rr.uniform(-4.1, 4.1), 0], radius=rr.uniform(0.008, 0.025), color=WHITE).set_opacity(rr.uniform(0.2, 0.7)) for _ in range(n)])
def tag(s, color=TEAL):
    t = T(s, 26, OUTL); box = RoundedRectangle(corner_radius=0.12, width=t.width+0.5, height=t.height+0.32, fill_color=color, fill_opacity=1, stroke_width=0)
    return VGroup(box, t.move_to(box))
def strike(m, color=CORAL):
    return Line(m.get_left()+LEFT*0.15, m.get_right()+RIGHT*0.15, color=color, stroke_width=8)
def colony():
    g = VGroup()
    sky = Rectangle(width=14.4, height=1.6, fill_color="#8FD3E8", fill_opacity=1, stroke_width=0).move_to(UP*3.3)
    grass = Rectangle(width=14.4, height=0.28, fill_color="#5FAE5A", fill_opacity=1, stroke_width=0).move_to(UP*2.42)
    soil = VGroup(*[Rectangle(width=14.4, height=h, fill_color=c, fill_opacity=1, stroke_width=0).move_to(UP*y)
                   for (y, h, c) in ((1.3, 2.0, SOIL1), (-0.9, 2.4, SOIL2), (-3.0, 1.9, SOIL3))])
    path = [[-0.4, 2.3, 0], [-0.2, 1.2, 0], [0, 0.2, 0], [-2.6, -0.4, 0], [-4.4, -1.6, 0]]
    tun1 = VMobject(stroke_color="#2A170E", stroke_width=34).set_points_smoothly(path)
    tun2 = VMobject(stroke_color="#2A170E", stroke_width=30).set_points_smoothly([[0, 0.2, 0], [2.2, -0.8, 0], [4.3, -1.3, 0]])
    tun3 = VMobject(stroke_color="#2A170E", stroke_width=26).set_points_smoothly([[0, 0.2, 0], [1.2, 1.3, 0], [3.4, 1.0, 0]])
    ch = {}
    for name, (x, y, w, h) in {"QUEEN": (0, -0.1, 2.6, 1.3), "NURSERY": (-4.6, -1.8, 2.4, 1.1), "FOOD": (4.5, -1.5, 2.3, 1.1), "WORKERS": (3.6, 1.0, 2.0, 0.9)}.items():
        ch[name] = Ellipse(width=w, height=h, fill_color="#2A170E", fill_opacity=1, stroke_color="#8A5A3C", stroke_width=3).move_to([x, y, 0])
    g.add(sky, soil, grass, tun1, tun2, tun3, *ch.values()); g.ch = ch
    return g

SLOW = 1.3                 # все анимации графики на 30% спокойнее
class Base(Scene):
    IDX = 0
    def play(self, *a, **k):
        k["run_time"] = k.get("run_time", 1.0)*SLOW
        super().play(*a, **k)
    def finish(self):
        rest = DUR[self.IDX] - self.renderer.time
        if rest > 0.04: self.wait(rest)

def fit(m, w, h=6.6):
    if m.width > w: m.scale_to_fit_width(w)
    if m.height > h: m.scale_to_fit_height(h)
    return m
def label_at(z, w, text, y=2.75, size=40, color=WHITE):
    t = fit(T(text, size, color), w); t.move_to(z + UP*y); return t
def sub_at(z, w, text, y=-2.75, size=28, color=TEAL):
    t = fit(T(text, size, color, MEDIUM), w); t.move_to(z + UP*y); return t
def star_shape(r=0.5, color=YEL):
    return Star(n=5, outer_radius=r, inner_radius=r*0.45, fill_color=color, fill_opacity=1, stroke_color=OUTL, stroke_width=4)
def blackhole_icon(r=1.0, ring=False):
    glow = Annulus(inner_radius=r*1.02, outer_radius=r*(1.55 if ring else 1.35), fill_color="#FF9A3C", fill_opacity=0.85 if ring else 0.55, stroke_width=0)
    glow2 = Annulus(inner_radius=r*1.02, outer_radius=r*1.15, fill_color="#FFE3A3", fill_opacity=0.9, stroke_width=0)
    hole = Circle(radius=r, fill_color=BLACK, fill_opacity=1, stroke_width=0)
    return VGroup(glow, glow2, hole)
def mini_colony(s=1.0):
    box = RoundedRectangle(corner_radius=0.2, width=2.6, height=1.8, fill_color=SOIL2, fill_opacity=1, stroke_color=OUTL, stroke_width=4)
    grass = Rectangle(width=2.6, height=0.18, fill_color="#5FAE5A", fill_opacity=1, stroke_width=0).move_to(box.get_top()+DOWN*0.09)
    ch = VGroup(*[Ellipse(width=0.8, height=0.4, fill_color="#2A170E", fill_opacity=1, stroke_width=0).move_to(p) for p in ([-0.7, -0.4, 0], [0.6, -0.5, 0], [0, 0.2, 0])])
    tun = VMobject(stroke_color="#2A170E", stroke_width=10).set_points_smoothly([[0, 0.85, 0], [0, 0.2, 0], [-0.7, -0.4, 0], [0.6, -0.5, 0]])
    return VGroup(box, grass, tun, ch).scale(s)
def person_icon(s=1.0, color=CREAM):
    return VGroup(Circle(radius=0.32, fill_color=color, fill_opacity=1, stroke_width=0).move_to(UP*0.75),
                  RoundedRectangle(corner_radius=0.3, width=0.95, height=1.2, fill_color=color, fill_opacity=1, stroke_width=0).move_to(DOWN*0.2)).scale(s)
def icon(name, s=1.0):
    if name == "ant": return make_ant(0.8*s)
    if name == "queen": return make_ant(0.8*s, crown=True)
    if name == "galaxy": return galaxy(220, 1.15*s)
    if name == "star": return star_shape(0.75*s)
    if name == "sun": return Circle(radius=0.7*s, fill_color=YEL, fill_opacity=1, stroke_color=OUTL, stroke_width=4)
    if name == "colony": return mini_colony(s)
    if name == "blackhole": return blackhole_icon(0.7*s)
    if name == "person": return person_icon(1.1*s)
    return T(name.upper(), 40)
def dots_cloud(n, center, rx, ry, color, r=0.04, seed=1):
    rr = random.Random(seed)
    return VGroup(*[Dot(center + np.array([rr.gauss(0, rx), rr.gauss(0, ry), 0]), radius=r, color=color) for _ in range(n)])

def tpl_big(sc, z, w, text="", sub=None, color=WHITE):
    t = fit(T(text, 72, color), w); t.move_to(z + UP*(0.35 if sub else 0))
    sc.play(FadeIn(t, scale=1.25), run_time=0.45)
    if sub:
        s = fit(T(sub, 32, TEAL, MEDIUM), w).next_to(t, DOWN, buff=0.35)
        sc.play(FadeIn(s, shift=UP*0.2), run_time=0.35)
def tpl_title(sc, z, w, lines=(), tag_text=None):
    g = VGroup(*[T(l, 76, WHITE if i == 0 else CORAL) for i, l in enumerate(lines)]).arrange(DOWN, buff=0.12)
    fit(g, w).move_to(z + UP*0.3)
    for m in g: sc.play(FadeIn(m, shift=DOWN*0.3), run_time=0.3)
    if tag_text:
        tg = fit(tag(tag_text, YEL), w).next_to(g, DOWN, buff=0.45); sc.play(FadeIn(tg, scale=1.3), run_time=0.3)
def tpl_list(sc, z, w, items=(), strike_n=0):
    g = VGroup(*[T(s, 50) for s in items]).arrange(DOWN, buff=0.42, aligned_edge=LEFT)
    fit(g, w).move_to(z)
    for i, it in enumerate(g):
        sc.play(FadeIn(it, shift=LEFT*0.4), run_time=0.32)
        if i < strike_n: sc.play(Create(strike(it)), run_time=0.22)
def tpl_question(sc, z, w, text="", sub=None):
    q = T("?", 200, YEL).move_to(z + UP*1.1)
    t = fit(T(text, 46), w).move_to(z + DOWN*1.2)
    sc.play(FadeIn(q, scale=2), run_time=0.4); sc.play(Write(t), run_time=0.6)
    if sub: sc.play(FadeIn(fit(T(sub, 28, TEAL, MEDIUM), w).next_to(t, DOWN, buff=0.3)), run_time=0.3)
def tpl_count(sc, z, w, num=0, label="", prefix="", suffix="", icon_name=None, then=None):
    if icon_name:
        ic = icon(icon_name, 1.0).move_to(z + UP*1.4); sc.play(FadeIn(ic, scale=0.6), run_time=0.45); y = -0.6
    else: y = 0.3
    tr = ValueTracker(0)
    num_m = always_redraw(lambda: fit(T(prefix + fmt(tr.get_value()) + suffix, 66, YEL), w).move_to(z + UP*y))
    lab = fit(T(label, 30, WHITE, MEDIUM), w).move_to(z + UP*(y-1.0))
    sc.add(num_m); sc.play(FadeIn(lab, shift=UP*0.2), run_time=0.3)
    sc.play(tr.animate.set_value(num), run_time=1.8, rate_func=rate_functions.ease_out_cubic)
    if then: sc.play(FadeIn(fit(T(then, 30, TEAL, MEDIUM), w).move_to(z + UP*(y-1.8)), shift=UP*0.2), run_time=0.4)
def tpl_galaxy(sc, z, w, label=None, here=False, glow=False, companion=False, streams=False, question=False):
    sc.add(stars_bg(140))
    g = galaxy(380, 2.1).move_to(z + UP*0.25); fit(g, w*0.95, 5.0)
    g.add_updater(lambda m, dt: m.rotate(dt*0.1, about_point=m[0].get_center()))
    sc.play(FadeIn(g[0], scale=0.3), LaggedStart(*[FadeIn(d) for d in g[1]], lag_ratio=0.003), run_time=1.3)
    c = g[0].get_center(); R = g.width/2
    if glow:
        arms = VGroup(*[VMobject(stroke_color="#7FD6FF", stroke_width=18, stroke_opacity=0.35).set_points_smoothly(
            [c + np.array([(0.2+R*q)*math.cos(a0 + q*4.4), (0.2+R*q)*math.sin(a0 + q*4.4)*0.62, 0]) for q in np.linspace(0.05, 0.95, 20)]) for a0 in (0, PI)])
        sc.play(Create(arms), run_time=0.9)
    if here or question:
        p = c + np.array([R*0.55, -R*0.18, 0])
        mk = VGroup(Dot(p, radius=0.09, color=CORAL), Circle(radius=0.25, color=CORAL, stroke_width=5).move_to(p))
        sc.play(FadeIn(mk, scale=2), run_time=0.4)
        if here:
            arr = DoubleArrow(c, p, buff=0.1, color=WHITE, stroke_width=4, tip_length=0.2)
            sc.play(GrowFromCenter(arr), run_time=0.4)
            sc.play(FadeIn(fit(T("YOU ARE HERE", 24, CORAL), w*0.5).next_to(mk, DOWN, buff=0.15)), run_time=0.3)
        else: sc.play(FadeIn(T("?", 64, YEL).next_to(mk, UP, buff=0.1)), run_time=0.3)
    if companion:
        lmc = galaxy(60, 0.45, 9).move_to(c + np.array([R*0.85, -R*0.55, 0]))
        sc.play(FadeIn(lmc, scale=0.3), run_time=0.5)
        sc.play(Indicate(lmc, color=CORAL), run_time=0.6)
    if streams:
        st = VGroup(*[Dot(c + np.array([R*0.7*math.cos(a), R*0.42*math.sin(a), 0]), radius=0.05, color=CORAL) for a in np.linspace(0, TAU, 40)])
        st.add_updater(lambda m, dt: m.rotate(-dt*0.25, about_point=c))
        sc.play(LaggedStart(*[FadeIn(d, scale=3) for d in st], lag_ratio=0.02), run_time=1.0)
    if label: sc.play(FadeIn(label_at(z, w, label, -2.95, 34, WHITE), shift=UP*0.2), run_time=0.35)
def tpl_equal(sc, z, w, left="ant", right="galaxy", caption=None):
    a = icon(left).move_to(z + LEFT*w*0.28 + UP*0.5); b = icon(right).move_to(z + RIGHT*w*0.28 + UP*0.5)
    fit(a, w*0.36, 3); fit(b, w*0.36, 3)
    eq = T("=", 90).move_to(z + UP*0.5)
    sc.play(FadeIn(a, shift=RIGHT*0.4), run_time=0.45); sc.play(FadeIn(eq, scale=2), run_time=0.3); sc.play(FadeIn(b, shift=LEFT*0.4), run_time=0.45)
    if caption: sc.play(FadeIn(fit(tag(caption, YEL), w).move_to(z + DOWN*2.1), scale=1.3), run_time=0.4)
def tpl_colony(sc, z, w, highlight=None, queen=True, stamp=None, label=None, here=None):
    col = colony(); s = w/14.4; col.scale(s).move_to(z + DOWN*0.3*s)
    sc.play(FadeIn(col), run_time=0.5)
    labs = VGroup(*[T(n, 18, CREAM, MEDIUM).scale(max(0.6, s)).move_to(col.ch[n].get_bottom()+DOWN*0.2*s) for n in col.ch])
    sc.play(LaggedStart(*[FadeIn(l) for l in labs], lag_ratio=0.12), run_time=0.5)
    if queen:
        q = make_ant(0.7*s, crown=True).move_to(col.ch["QUEEN"].get_center()+UP*0.05*s); sc.play(FadeIn(q, scale=0.5), run_time=0.35)
    if highlight:
        hl = col.ch[highlight].copy().set_fill(opacity=0).set_stroke(YEL, 8); sc.play(Create(hl), run_time=0.5)
        sc.play(Indicate(col.ch[highlight], color=YEL), run_time=0.6)
    if here:
        p = col.ch[here].get_center(); wk = make_ant(0.3*s).move_to(p); sc.play(FadeIn(wk, scale=0.4), run_time=0.3)
        sc.play(FadeIn(fit(T("YOU ARE HERE", 24, CORAL), w*0.5).next_to(col.ch[here], UP, buff=0.12)), run_time=0.3)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.0, 34)), run_time=0.35)
    if stamp:
        st = tag(stamp, CORAL).scale(1.4*max(0.6, s)).rotate(0.12).move_to(z + UP*1.7 + RIGHT*w*0.22)
        sc.play(FadeIn(st, scale=2.2), run_time=0.3)
def tpl_jam(sc, z, w, label=None, cars=False, highlight=False, n=36):
    y0 = z[1] - 0.2; L = w*0.95; x_left = z[0] - L/2; xj = z[0]
    road = Rectangle(width=L+0.3, height=0.9, fill_color=SOIL2 if not cars else "#3A4256", fill_opacity=1, stroke_width=0).move_to([z[0], y0, 0])
    sc.add(road)
    rr = random.Random(4); xs = [x_left + rr.uniform(0, L) for _ in range(n)]
    mobs = VGroup()
    for i in range(n):
        if cars: m = RoundedRectangle(corner_radius=0.05, width=0.32, height=0.16, fill_color=rr.choice([CORAL, TEAL, YEL, CREAM]), fill_opacity=1, stroke_width=0)
        else: m = VGroup(Ellipse(width=0.2, height=0.12, fill_color=ANTC, fill_opacity=1, stroke_width=0), Dot(radius=0.05, color=ANTC).shift(RIGHT*0.14), Dot(radius=0.06, color=ANTC).shift(LEFT*0.15))
        m.move_to([xs[i], y0 + rr.uniform(-0.3, 0.3), 0]); mobs.add(m)
    state = {"x": xs}
    def upd(g, dt):
        for k, m in enumerate(g):
            x = state["x"][k]; v = 1.7*(1 - 0.82*math.exp(-((x - xj)/0.9)**2))
            x += v*dt
            if x > x_left + L: x -= L
            state["x"][k] = x; m.move_to([x, m.get_center()[1], 0])
    mobs.add_updater(upd); sc.add(mobs)
    sc.wait(0.6)
    if highlight or label:
        ring = Ellipse(width=2.3, height=1.6, stroke_color=YEL, stroke_width=6).move_to([xj, y0, 0])
        sc.play(Create(ring), run_time=0.4)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.0, 36)), run_time=0.35)
def tpl_spiraljam(sc, z, w, label=None):
    sc.add(stars_bg(140))
    g = galaxy(420, 2.1).move_to(z + UP*0.2); fit(g, w*0.95, 4.8); c = g[0].get_center(); R = g.width/2
    g.add_updater(lambda m, dt: m.rotate(dt*0.35, about_point=c))
    sc.play(FadeIn(g), run_time=0.7)
    arms = VGroup(*[VMobject(stroke_color=YEL, stroke_width=26, stroke_opacity=0.3).set_points_smoothly(
        [c + np.array([(0.2+R*q)*math.cos(a0 + q*4.4), (0.2+R*q)*math.sin(a0 + q*4.4)*0.62, 0]) for q in np.linspace(0.05, 0.95, 20)]) for a0 in (0.5, 0.5+PI)])
    sc.play(Create(arms), run_time=0.8)
    if label: sc.play(FadeIn(label_at(z, w, label, -2.95, 34)), run_time=0.35)
def tpl_nebula(sc, z, w, label=None, sub=None, blue=False):
    rr = random.Random(3); cl = VGroup()
    for i in range(16):
        cl.add(Circle(radius=rr.uniform(0.6, 1.4), fill_color=rr.choice([PURP, "#C66BB0", TEAL, CORAL]), fill_opacity=0.18, stroke_width=0).move_to(z + np.array([rr.uniform(-w*0.3, w*0.3), rr.uniform(-1.2, 1.4), 0])))
    sc.play(LaggedStart(*[FadeIn(c, scale=0.6) for c in cl], lag_ratio=0.06), run_time=1.0)
    stars = VGroup(*[Dot(z + np.array([rr.uniform(-w*0.3, w*0.3), rr.uniform(-1.2, 1.4), 0]), radius=rr.uniform(0.04, 0.09), color="#9FD8FF" if blue or i % 2 else WHITE) for i in range(22)])
    sc.play(LaggedStart(*[FadeIn(s, scale=4) for s in stars], lag_ratio=0.08), run_time=1.2)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.8, 50, WHITE)), run_time=0.35)
    if sub: sc.play(FadeIn(sub_at(z, w, sub)), run_time=0.3)
def tpl_gravity(sc, z, w, label=None, heavy=False):
    a = Circle(radius=1.0 if heavy else 0.6, fill_color=PURP, fill_opacity=1, stroke_color=OUTL, stroke_width=4).move_to(z + LEFT*w*0.25)
    b = Circle(radius=0.4 if heavy else 0.6, fill_color=TEAL, fill_opacity=1, stroke_color=OUTL, stroke_width=4).move_to(z + RIGHT*w*0.25)
    sc.play(FadeIn(a, scale=0.5), FadeIn(b, scale=0.5), run_time=0.5)
    ar1 = Arrow(b.get_left(), b.get_left()+LEFT*1.2, buff=0.05, color=YEL, stroke_width=(14 if heavy else 7))
    ar2 = Arrow(a.get_right(), a.get_right()+RIGHT*1.2, buff=0.05, color=YEL, stroke_width=(5 if heavy else 7))
    sc.play(GrowArrow(ar1), GrowArrow(ar2), run_time=0.5)
    sc.play(VGroup(b, ar1).animate.shift(LEFT*0.5), VGroup(a, ar2).animate.shift(RIGHT*(0.15 if heavy else 0.5)), run_time=0.8)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.4, 40)), run_time=0.35)
def tpl_lightyear(sc, z, w, label=None):
    a, b = z + LEFT*w*0.45 + DOWN*0.2, z + RIGHT*w*0.45 + DOWN*0.2
    sc.add(Line(a, b, color=GREY_D, stroke_width=3))
    tr = ValueTracker(0)
    beam = always_redraw(lambda: Line(a, a + (b-a)*max(0.001, tr.get_value()), color=YEL, stroke_width=10))
    head = always_redraw(lambda: Dot(a + (b-a)*tr.get_value(), radius=0.13, color=WHITE))
    yr = always_redraw(lambda: T(f"{tr.get_value()*12:.0f} MONTHS", 30, CREAM, MEDIUM).move_to(z + UP*0.9))
    sc.add(beam, head, yr); sc.play(tr.animate.set_value(1), run_time=2.4, rate_func=linear)
    if label: sc.play(FadeIn(label_at(z, w, label, -1.4, 32, TEAL)), run_time=0.35)
def tpl_field(sc, z, w, label=None, tiny=False):
    f = Rectangle(width=w*0.85, height=w*0.5, fill_color="#3F9B4F", fill_opacity=1, stroke_color=WHITE, stroke_width=5).move_to(z + DOWN*0.1)
    lines = VGroup(Line(f.get_top(), f.get_bottom(), color=WHITE, stroke_width=4), Circle(radius=f.height*0.18, color=WHITE, stroke_width=4).move_to(f))
    sc.play(FadeIn(f), Create(lines), run_time=0.6)
    g = galaxy(260, 1.0).move_to(f); g.scale_to_fit_height(f.height*0.9).set_opacity(0.9)
    sc.play(FadeIn(g, scale=3), run_time=0.8)
    if tiny:
        p = f.get_center() + np.array([f.width*0.18, -f.height*0.1, 0])
        dot = Dot(p, radius=0.02, color=YEL); ring = Circle(radius=0.35, color=CORAL, stroke_width=6).move_to(p)
        sc.play(FadeIn(dot), Create(ring), run_time=0.5)
    if label: sc.play(FadeIn(label_at(z, w, label, -2.95, 32)), run_time=0.35)
def tpl_lighttravel(sc, z, w, years=26000, label=None):
    sc.add(stars_bg(80))
    g = galaxy(160, 0.9).move_to(z + LEFT*w*0.36); e = Circle(radius=0.28, fill_color="#2E7FB8", fill_opacity=1, stroke_color=WHITE, stroke_width=3).move_to(z + RIGHT*w*0.38)
    sc.play(FadeIn(g), FadeIn(e), run_time=0.5)
    tr = ValueTracker(0); a, b = g.get_center(), e.get_center()
    ph = always_redraw(lambda: Dot(a + (b-a)*tr.get_value(), radius=0.1, color=YEL))
    tl = always_redraw(lambda: Line(a, a + (b-a)*max(0.001, tr.get_value()), color=YEL, stroke_width=4, stroke_opacity=0.5))
    cnt = always_redraw(lambda: T(fmt(tr.get_value()*years) + " YEARS", 48, YEL).move_to(z + UP*1.8))
    sc.add(tl, ph, cnt); sc.play(tr.animate.set_value(1), run_time=2.6, rate_func=linear)
    if label: sc.play(FadeIn(label_at(z, w, label, -2.4, 30, TEAL)), run_time=0.35)
def tpl_orbit(sc, z, w, label=None, laps=None):
    sc.add(stars_bg(80))
    g = galaxy(260, 1.4).move_to(z + UP*0.2); c = g[0].get_center()
    orb = DashedVMobject(Ellipse(width=3.6, height=2.2).move_to(c), num_dashes=40).set_stroke(GREY_B, 2)
    sc.play(FadeIn(g), Create(orb), run_time=0.6)
    tr = ValueTracker(0)
    sun = always_redraw(lambda: Dot(c + np.array([1.8*math.cos(tr.get_value()), 1.1*math.sin(tr.get_value()), 0]), radius=0.12, color=YEL))
    sc.add(sun)
    if laps:
        cnt = always_redraw(lambda: T(f"LAP {min(laps, int(tr.get_value()/TAU)+1)}", 34, YEL).move_to(z + DOWN*2.0))
        sc.add(cnt); sc.play(tr.animate.set_value(TAU*laps - 0.01), run_time=2.6, rate_func=rate_functions.ease_in_out_sine)
    else: sc.play(tr.animate.set_value(TAU*0.8), run_time=2.0, rate_func=linear)
    if label: sc.play(FadeIn(label_at(z, w, label, -2.95, 32)), run_time=0.35)
def tpl_travel(sc, z, w, a_label="EARTH", b_label="MOON", time_text="", minutes=28):
    e = Circle(radius=0.7, fill_color="#2E7FB8", fill_opacity=1, stroke_color=WHITE, stroke_width=3).move_to(z + LEFT*w*0.36)
    m = Circle(radius=0.3, fill_color=GREY_B, fill_opacity=1, stroke_color=WHITE, stroke_width=3).move_to(z + RIGHT*w*0.38)
    sc.play(FadeIn(e), FadeIn(m), FadeIn(T(a_label, 22, CREAM).next_to(e, DOWN)), FadeIn(T(b_label, 22, CREAM).next_to(m, DOWN)), run_time=0.5)
    tr = ValueTracker(0); a, b = e.get_right(), m.get_left()
    sh = always_redraw(lambda: Dot(a + (b-a)*tr.get_value(), radius=0.09, color=YEL))
    cnt = always_redraw(lambda: T(f"{int(tr.get_value()*minutes)} MIN", 56, YEL).move_to(z + UP*1.8))
    sc.add(sh, cnt); sc.play(tr.animate.set_value(1), run_time=2.0, rate_func=rate_functions.ease_in_out_sine)
    if time_text: sc.play(FadeIn(label_at(z, w, time_text, -2.3, 30, TEAL)), run_time=0.3)
def tpl_timeline(sc, z, w, value=230, unit="MILLION YEARS", marks=(), label=None):
    a, b = z + LEFT*w*0.46 + DOWN*0.8, z + RIGHT*w*0.46 + DOWN*0.8
    sc.play(Create(Line(a, b, color=GREY_B, stroke_width=4)), run_time=0.3)
    tr = ValueTracker(0)
    fill = always_redraw(lambda: Line(a, a + (b-a)*max(0.001, tr.get_value()/value), color=YEL, stroke_width=16))
    num = always_redraw(lambda: fit(T(fmt(tr.get_value()) + " " + unit, 44, YEL), w).move_to(z + UP*0.4))
    sc.add(fill, num)
    an = []
    for (v, txt, cc) in marks:
        p = a + (b-a)*v/value
        an.append(Succession(Wait(2.4*v/value), AnimationGroup(Create(Line(p+UP*0.25, p+DOWN*0.25, color=cc, stroke_width=5)), FadeIn(fit(T(txt, 22, cc, MEDIUM), w*0.4).move_to(p+DOWN*0.7)))))
    sc.play(tr.animate.set_value(value), *an, run_time=2.6, rate_func=rate_functions.ease_in_out_sine)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.4, 38)), run_time=0.35)
def tpl_rotation(sc, z, w, mode="both", label=None):
    o = z + LEFT*w*0.42 + DOWN*1.8; X = w*0.84; Y = 3.6
    ax = VGroup(Arrow(o, o+RIGHT*X, buff=0, color=WHITE, stroke_width=4), Arrow(o, o+UP*Y, buff=0, color=WHITE, stroke_width=4))
    sc.play(Create(ax), FadeIn(T("DISTANCE FROM CENTER", 18, GREY_B).next_to(ax[0], DOWN, buff=0.1)), FadeIn(T("SPEED", 18, GREY_B).next_to(ax[1], UP, buff=0.1)), run_time=0.5)
    pts = lambda f: [o + np.array([X*q, Y*f(q), 0]) for q in np.linspace(0.04, 0.96, 24)]
    exp_c = DashedVMobject(VMobject().set_points_smoothly(pts(lambda q: 0.9*math.sqrt(0.08/q) if q > 0.08 else 0.9*q/0.08)), num_dashes=30).set_stroke(TEAL, 6)
    obs = VMobject(stroke_color=CORAL, stroke_width=8).set_points_smoothly(pts(lambda q: 0.78*(1-math.exp(-q/0.07))))
    if mode in ("expected", "both", "observed"):
        sc.play(Create(exp_c), run_time=0.9); sc.play(FadeIn(T("EXPECTED", 22, TEAL).move_to(o + np.array([X*0.8, Y*0.42, 0]))), run_time=0.25)
    if mode in ("observed", "both"):
        sc.play(Create(obs), run_time=0.9); sc.play(FadeIn(T("OBSERVED", 22, CORAL).move_to(o + np.array([X*0.8, Y*0.9, 0]))), run_time=0.25)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.9, 34)), run_time=0.3)
def tpl_anthill(sc, z, w, stage=1, label=None):
    gy = z[1] + 0.9
    ground = Rectangle(width=w*1.05, height=3.6, fill_color=SOIL1, fill_opacity=1, stroke_width=0).move_to([z[0], gy-1.8, 0])
    grass = Rectangle(width=w*1.05, height=0.16, fill_color="#5FAE5A", fill_opacity=1, stroke_width=0).move_to([z[0], gy, 0])
    mound = Ellipse(width=2.4, height=1.0, fill_color="#8A5A3C", fill_opacity=1, stroke_width=0).move_to([z[0], gy, 0])
    sc.add(ground, grass, mound)
    if stage == 1 or stage == 3:
        surf = dots_cloud(30, np.array([z[0], gy+0.35, 0]), w*0.22, 0.12, ANTC, 0.05, 2); sc.play(LaggedStart(*[FadeIn(d, scale=3) for d in surf], lag_ratio=0.04), run_time=0.9)
    if stage >= 2:
        under = VGroup(*[Ellipse(width=1.3, height=0.6, fill_color="#2A170E", fill_opacity=1, stroke_width=0).move_to([z[0]+dx, gy+dy, 0]) for dx, dy in ((-w*0.28, -1.0), (0, -1.6), (w*0.28, -1.1), (-w*0.15, -2.6), (w*0.2, -2.7))])
        many = VGroup(*[dots_cloud(25, c.get_center(), 0.35, 0.12, "#3A2A30" if stage == 3 else ANTC, 0.04, k) for k, c in enumerate(under)])
        sc.play(FadeIn(under, scale=0.8), run_time=0.5); sc.play(LaggedStart(*[FadeIn(m) for m in many], lag_ratio=0.15), run_time=0.9)
        if stage == 3: sc.play(FadeIn(T("DARK MATTER", 28, PURP).move_to([z[0], gy-3.2, 0])), run_time=0.3)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.9, 36)), run_time=0.35)
def tpl_scale(sc, z, w, left="VISIBLE", right="REAL WEIGHT", label=None):
    base = Polygon([-0.5, -2, 0], [0.5, -2, 0], [0, 0, 0], fill_color=GREY_B, fill_opacity=1, stroke_width=0).move_to(z + DOWN*1.0)
    beam = Line(z + LEFT*2.6 + UP*0.1, z + RIGHT*2.6 + UP*0.1, color=WHITE, stroke_width=8)
    pl = VGroup(Line(beam.get_start(), beam.get_start()+DOWN*0.8, color=WHITE), Arc(radius=0.7, start_angle=PI, angle=PI, color=WHITE, stroke_width=6).move_to(beam.get_start()+DOWN*1.0))
    pr = VGroup(Line(beam.get_end(), beam.get_end()+DOWN*0.8, color=WHITE), Arc(radius=0.7, start_angle=PI, angle=PI, color=WHITE, stroke_width=6).move_to(beam.get_end()+DOWN*1.0))
    g = VGroup(base, beam, pl, pr); fit(g, w)
    sc.play(FadeIn(g), run_time=0.4)
    la = T(left, 22, ANTC).next_to(pl, DOWN, buff=0.2); lb = T(right, 22, PURP).next_to(pr, DOWN, buff=0.2)
    sc.play(FadeIn(la), FadeIn(lb), run_time=0.3)
    piv = beam.get_center()
    sc.play(Rotate(VGroup(beam, pl, pr, la, lb), angle=-0.28, about_point=piv), run_time=1.0, rate_func=rate_functions.ease_out_back)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.6, 36)), run_time=0.3)
def tpl_darkhalo(sc, z, w, label=None):
    sc.add(stars_bg(80))
    g = galaxy(240, 1.3).move_to(z); c = g[0].get_center(); sc.play(FadeIn(g), run_time=0.5)
    halo = DashedVMobject(Circle(radius=2.6).move_to(c), num_dashes=50).set_stroke(PURP, 5)
    fill_ = Circle(radius=2.6, fill_color=PURP, fill_opacity=0.12, stroke_width=0).move_to(c)
    sc.play(Create(halo), FadeIn(fill_), run_time=0.8)
    arrs = VGroup(*[Arrow(c + 2.5*np.array([math.cos(a), math.sin(a), 0]), c + 1.6*np.array([math.cos(a), math.sin(a), 0]), buff=0, color=PURP, stroke_width=5) for a in np.linspace(0, TAU, 8, endpoint=False)])
    sc.play(LaggedStart(*[GrowArrow(a) for a in arrs], lag_ratio=0.1), run_time=0.8)
    if label: sc.play(FadeIn(label_at(z, w, label, -3.0, 32)), run_time=0.3)
def tpl_blocks(sc, z, w, dark=5, normal=1, label=None):
    bs = VGroup(*[RoundedRectangle(corner_radius=0.12, width=0.9, height=0.9, fill_color=(PURP if i < dark else YEL), fill_opacity=(0.55 if i < dark else 1), stroke_width=0) for i in range(dark+normal)]).arrange(RIGHT, buff=0.18)
    fit(bs, w).move_to(z + UP*0.3)
    sc.play(LaggedStart(*[FadeIn(b, scale=0.3) for b in bs], lag_ratio=0.15), run_time=1.0)
    sc.play(FadeIn(T("DARK", 22, PURP).next_to(bs[:dark], DOWN)), FadeIn(T("NORMAL", 22, YEL).next_to(bs[dark:], DOWN)), run_time=0.3)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.2, 46, WHITE)), run_time=0.35)
def tpl_blackhole(sc, z, w, label=None, ring=False):
    sc.add(stars_bg(100))
    bh = blackhole_icon(1.2, ring).move_to(z + UP*0.3)
    sw = VGroup(*[Dot(z + UP*0.3 + 1.8*np.array([math.cos(a), 0.45*math.sin(a), 0]), radius=0.05, color="#FFB35C") for a in np.linspace(0, TAU, 36, endpoint=False)])
    sw.add_updater(lambda m, dt: m.rotate(dt*1.2, about_point=z + UP*0.3))
    sc.play(FadeIn(bh, scale=0.4), FadeIn(sw), run_time=0.7)
    sc.play(bh[0].animate.set_opacity(1.0), run_time=0.5, rate_func=rate_functions.there_and_back)
    if label: sc.play(FadeIn(label_at(z, w, label, -2.7, 38)), run_time=0.35)
def tpl_percent(sc, z, w, text="", label=None):
    big = Circle(radius=2.1, fill_color=PURP, fill_opacity=0.35, stroke_color=PURP, stroke_width=4).move_to(z + UP*0.2)
    dot = Dot(big.get_center(), radius=0.03, color=YEL)
    sc.play(FadeIn(big, scale=0.6), run_time=0.5); sc.play(FadeIn(dot), Circumscribe(dot, color=YEL, shape=Circle), run_time=0.8)
    sc.play(FadeIn(fit(T(text, 64, YEL), w).move_to(z + UP*2.7)), run_time=0.35)
    if label: sc.play(FadeIn(sub_at(z, w, label, -2.75, 28)), run_time=0.3)
def tpl_merge(sc, z, w, kind="galaxy", mode="approach", label=None, a_label=None, b_label=None):
    if kind == "galaxy":
        a = galaxy(200, 1.2, 2).move_to(z + LEFT*w*0.3); b = galaxy(140, 0.8, 5).move_to(z + RIGHT*w*0.32)
    else:
        a = dots_cloud(60, z + LEFT*w*0.3, 0.6, 0.6, ANTC, 0.05, 1); b = dots_cloud(60, z + RIGHT*w*0.3, 0.6, 0.6, "#3A6FD8", 0.05, 2)
    sc.play(FadeIn(a), FadeIn(b), run_time=0.5)
    if a_label: sc.add(T(a_label, 22, CREAM).next_to(a, DOWN))
    if b_label: sc.add(T(b_label, 22, CREAM).next_to(b, DOWN))
    if mode == "approach":
        sc.play(a.animate.shift(RIGHT*w*0.12), b.animate.shift(LEFT*w*0.12), run_time=1.6, rate_func=rate_functions.ease_in_quad)
    elif mode == "swallow":
        sc.play(b.animate.move_to(a.get_center()).scale(0.2).set_opacity(0.3), run_time=1.6, rate_func=rate_functions.ease_in_cubic)
        sc.play(Indicate(a, color=YEL, scale_factor=1.06), run_time=0.5)
    elif mode == "fight":
        sc.play(a.animate.shift(RIGHT*w*0.18), b.animate.shift(LEFT*w*0.18), run_time=1.0, rate_func=rate_functions.ease_in_quad)
        sc.play(Wiggle(VGroup(a, b), scale_value=1.05), run_time=0.7)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.6, 36)), run_time=0.35)
def tpl_map(sc, z, w, a="ITALY", b="SPAIN", dist="6 000 KM", label=None):
    pts = [z + np.array([x, 0.5*math.sin(x*1.3) - 0.4, 0]) for x in np.linspace(-w*0.45, w*0.45, 30)]
    coast = VMobject(stroke_color=TEAL, stroke_width=8).set_points_smoothly(pts)
    sea = VMobject(fill_color="#1F3A66", fill_opacity=1, stroke_width=0).set_points_as_corners(pts + [z + np.array([w*0.45, -3, 0]), z + np.array([-w*0.45, -3, 0])])
    sc.play(FadeIn(sea), Create(coast), run_time=0.6)
    pa, pb = pts[-3], pts[2]
    sc.play(FadeIn(Dot(pa, radius=0.12, color=YEL)), FadeIn(T(a, 24, YEL).next_to(pa, UP)), FadeIn(Dot(pb, radius=0.12, color=YEL)), FadeIn(T(b, 24, YEL).next_to(pb, UP)), run_time=0.4)
    ants = VGroup(*[Dot(p + UP*0.1, radius=0.045, color=ANTC) for p in pts[2:-2]])
    sc.play(LaggedStart(*[FadeIn(d, scale=3) for d in ants], lag_ratio=0.04), run_time=0.9)
    arc = ArcBetweenPoints(pa + UP*0.6, pb + UP*0.6, angle=-0.6, color=WHITE, stroke_width=4)
    sc.play(Create(arc), FadeIn(T(dist, 44, WHITE).move_to(z + UP*2.2)), run_time=0.6)
    if label: sc.play(FadeIn(sub_at(z, w, label, -2.6, 30)), run_time=0.3)
def tpl_swarm(sc, z, w, label=None):
    rr = random.Random(8); ants = []
    for i in range(9):
        a = make_ant(0.28, dirn=rr.choice([1, -1])).move_to(z + np.array([rr.uniform(-w*0.42, w*0.42), rr.uniform(-2.2, 1.4), 0])); ants.append(a)
    sc.play(LaggedStart(*[FadeIn(a, scale=0.5) for a in ants], lag_ratio=0.08), run_time=1.0)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.7, 44)), run_time=0.35)
def tpl_sims(sc, z, w, n=100, label=None, hits=2):
    g = VGroup(*[Circle(radius=0.11, color=GREY_B, stroke_width=3) for _ in range(n)]).arrange_in_grid(rows=10, buff=0.12)
    fit(g, w*0.7, 4.2).move_to(z + DOWN*0.3)
    sc.play(LaggedStart(*[Create(c) for c in g], lag_ratio=0.01), run_time=1.2)
    rr = random.Random(1); idx = rr.sample(range(n), hits)
    sc.play(*[g[i].animate.set_fill(CORAL, 1).set_stroke(CORAL) for i in idx], run_time=0.5)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.8, 32)), run_time=0.3)
def tpl_coin(sc, z, w, label="50 / 50"):
    c = VGroup(Circle(radius=1.3, fill_color=YEL, fill_opacity=1, stroke_color=OUTL, stroke_width=6), T("?", 90, OUTL)).move_to(z + UP*0.3)
    sc.play(FadeIn(c, scale=0.5), run_time=0.4)
    for _ in range(3): sc.play(c.animate.stretch(0.05, 0), run_time=0.15); sc.play(c.animate.stretch(20, 0), run_time=0.15)
    sc.play(FadeIn(fit(T(label, 72, YEL), w).move_to(z + DOWN*2.2)), run_time=0.35)
def tpl_ghost(sc, z, w, label=None):
    a = dots_cloud(70, z + LEFT*w*0.3, 0.7, 0.9, "#9FD8FF", 0.05, 1); b = dots_cloud(70, z + RIGHT*w*0.3, 0.7, 0.9, YEL, 0.05, 2)
    sc.play(FadeIn(a), FadeIn(b), run_time=0.4)
    sc.play(a.animate.shift(RIGHT*w*0.6), b.animate.shift(LEFT*w*0.6), run_time=2.4, rate_func=linear)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.7, 36)), run_time=0.35)
def tpl_elements(sc, z, w, items=("Fe",), label=None, from_star=False):
    p = person_icon(1.6).move_to(z + RIGHT*w*0.28 + DOWN*0.2)
    sc.play(FadeIn(p, shift=UP*0.3), run_time=0.4)
    src = z + LEFT*w*0.34 + UP*0.3
    if from_star:
        st = star_shape(0.9).move_to(src); sc.play(FadeIn(st, scale=0.4), run_time=0.4); sc.play(st.animate.scale(1.4).set_opacity(0.2), run_time=0.4)
    cols = {"Fe": CORAL, "Ca": CREAM, "O": TEAL}
    atoms = [VGroup(Circle(radius=0.42, fill_color=cols.get(s, PURP), fill_opacity=1, stroke_color=OUTL, stroke_width=4), T(s, 30, OUTL)).move_to(src + DOWN*0.9*k) for k, s in enumerate(items)]
    sc.play(LaggedStart(*[FadeIn(a, scale=0.4) for a in atoms], lag_ratio=0.25), run_time=0.7)
    sc.play(*[a.animate.move_to(p.get_center() + UP*0.3*(k-1)).scale(0.6) for k, a in enumerate(atoms)], run_time=1.0)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.7, 36)), run_time=0.35)
def tpl_web(sc, z, w, label=None, connect=True):
    rr = random.Random(5); pts = [z + np.array([rr.uniform(-w*0.46, w*0.46), rr.uniform(-2.6, 2.4), 0]) for _ in range(40)]
    nodes = VGroup(*[Dot(p, radius=rr.uniform(0.05, 0.12), color=rr.choice([WHITE, "#9FD8FF", YEL])) for p in pts])
    sc.play(LaggedStart(*[FadeIn(n, scale=3) for n in nodes], lag_ratio=0.02), run_time=0.8)
    if connect:
        edges = VGroup()
        for i, p in enumerate(pts):
            d = sorted(range(len(pts)), key=lambda j: np.linalg.norm(pts[j]-p))[1:3]
            for j in d: edges.add(Line(p, pts[j], color="#9FD8FF", stroke_width=3, stroke_opacity=0.6))
        sc.play(LaggedStart(*[Create(e) for e in edges], lag_ratio=0.01), run_time=1.2)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.9, 34)), run_time=0.35)
def tpl_highway(sc, z, w, label=None, sub=None):
    rr = random.Random(2); n = 40
    target = [z + np.array([-w*0.45 + w*0.9*i/n, 0.3*math.sin(i/4) - 0.4, 0]) for i in range(n)]
    ds = VGroup(*[Dot(z + np.array([rr.uniform(-w*0.45, w*0.45), rr.uniform(-2.4, 1.8), 0]), radius=0.06, color=ANTC) for _ in range(n)])
    sc.play(FadeIn(ds), run_time=0.3)
    sc.play(*[d.animate.move_to(p) for d, p in zip(ds, target)], run_time=1.4, rate_func=rate_functions.ease_in_out_cubic)
    sc.play(Create(VMobject(stroke_color=TEAL, stroke_width=14, stroke_opacity=0.35).set_points_smoothly(target)), run_time=0.5)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.2, 54)), run_time=0.35)
    if sub: sc.play(FadeIn(sub_at(z, w, sub, -2.2, 28)), run_time=0.3)


# ======================= НОВЫЕ ШАБЛОНЫ ДЛЯ ВЫПУСКА 2 (мозг) =======================
PINK, PINK2, NAVY2 = "#E8A0B4", "#C97890", "#1E2A4A"
def brain_side(s=1.0):
    body = blob(ORIGIN, 2.0, 11, PINK, n=14).set_stroke(OUTL, 5)
    cer = Ellipse(width=1.4, height=0.85, fill_color=PINK2, fill_opacity=1, stroke_color=OUTL, stroke_width=5).move_to([1.15, -1.25, 0])
    stem = RoundedRectangle(corner_radius=0.15, width=0.45, height=1.1, fill_color=PINK2, fill_opacity=1, stroke_color=OUTL, stroke_width=5).move_to([0.45, -1.75, 0])
    rr = random.Random(4); gy = VGroup()
    for _ in range(9):
        c = np.array([rr.uniform(-1.3, 1.3), rr.uniform(-0.6, 0.9), 0])
        gy.add(VMobject(stroke_color=PINK2, stroke_width=5).set_points_smoothly([c + np.array([k*0.25, 0.12*math.sin(k*2 + rr.random()*3), 0]) for k in range(-2, 3)]))
    g = VGroup(stem, cer, body, gy).scale(s); g.body = body; return g
def thought(text, s=1.0):
    b = VGroup(Ellipse(width=2.0, height=1.1, fill_color=CREAM, fill_opacity=1, stroke_color=OUTL, stroke_width=4),
               Circle(radius=0.12, fill_color=CREAM, fill_opacity=1, stroke_color=OUTL, stroke_width=3).move_to([-0.5, -0.75, 0]),
               Circle(radius=0.07, fill_color=CREAM, fill_opacity=1, stroke_color=OUTL, stroke_width=3).move_to([-0.7, -1.0, 0]))
    t = fit(T(text, 30, OUTL), 1.7).move_to(b[0]); return VGroup(b, t).scale(s)
def moon(r=0.5):
    return Difference(Circle(radius=r), Circle(radius=r).shift(RIGHT*r*0.45 + UP*r*0.2), fill_color=YEL, fill_opacity=1, stroke_width=0)
_icon_old = icon
def icon(name, s=1.0):
    if name == "brain": return brain_side(0.6*s)
    if name == "city":
        return VGroup(*[Rectangle(width=0.35, height=h, fill_color=NAVY2, fill_opacity=1, stroke_color=YEL, stroke_width=2).move_to([x, h/2, 0])
                        for x, h in ((-0.6, 1.2), (-0.2, 1.8), (0.2, 1.0), (0.6, 1.5))]).scale(s)
    return _icon_old(name, s)

def tpl_brain(sc, z, w, mode="glow", label=None, labels=("SIGHT", "SOUND", "MOVEMENT", "FEAR", "WORDS", "PLANS")):
    b = brain_side(); fit(b, w*0.78, 4.4).move_to(z + DOWN*0.15)
    sc.play(FadeIn(b, scale=0.85), run_time=0.5)
    c = b.body.get_center(); rx, ry = b.body.width*0.4, b.body.height*0.36
    rr = random.Random(7)
    if mode in ("glow", "night"):
        pts = []
        while len(pts) < 60:
            p = np.array([rr.uniform(-1, 1), rr.uniform(-1, 1), 0])
            if p[0]**2 + p[1]**2 < 1: pts.append(c + p*np.array([rx, ry, 0]))
        sc.play(b.animate.set_opacity(0.35), run_time=0.3)
        dots = VGroup(*[Dot(p, radius=0.045, color=YEL) for p in pts])
        sc.play(LaggedStart(*[FadeIn(d, scale=3) for d in dots], lag_ratio=0.02), run_time=0.9)
        ed = VGroup(*[Line(pts[i], pts[j], color="#9FD8FF", stroke_width=2, stroke_opacity=0.5) for i in range(len(pts))
                      for j in sorted(range(len(pts)), key=lambda k: np.linalg.norm(pts[k]-pts[i]))[1:3]])
        sc.play(Create(ed), run_time=0.8)
        sp = [Dot(radius=0.07, color=WHITE).move_to(e.get_start()) for e in ed[:14]]
        sc.play(*[MoveAlongPath(d, e) for d, e in zip(sp, ed[:14])], run_time=1.0)
        sc.remove(*sp)
        if mode == "night":
            mn = moon(0.45).move_to(z + RIGHT*w*0.32 + UP*2.3)
            sc.play(FadeIn(mn, shift=DOWN*0.3), dots.animate.set_color("#7FB8FF"), run_time=0.6)
            zz = VGroup(*[T("z", 30 + 10*k, CREAM).move_to(mn.get_center() + LEFT*(0.6 + 0.35*k) + DOWN*(0.1 - 0.3*k)) for k in range(3)])
            sc.play(LaggedStart(*[FadeIn(q, shift=UP*0.2) for q in zz], lag_ratio=0.3), run_time=0.8)
    elif mode == "regions":
        cols = [TEAL, YEL, CORAL, PURP, "#9FD8FF", "#7ED67E"]
        spots = [c + np.array([rx*x, ry*y, 0]) for x, y in ((0.75, 0.1), (0.1, -0.45), (-0.05, 0.6), (-0.15, -0.05), (-0.6, -0.2), (-0.75, 0.45))]
        rg = VGroup(*[Circle(radius=min(rx, ry)*0.38, fill_color=cc, fill_opacity=0.55, stroke_width=0).move_to(p) for p, cc in zip(spots, cols)])
        sc.play(LaggedStart(*[FadeIn(r, scale=0.5) for r in rg], lag_ratio=0.15), run_time=1.0)
        lb = VGroup(*[fit(T(t, 20, WHITE), min(rx, ry)*0.9).move_to(p) for t, p in zip(labels, spots)])
        sc.play(LaggedStart(*[FadeIn(l) for l in lb], lag_ratio=0.12), run_time=0.7)
        sc.play(*[Indicate(r, scale_factor=1.15, color=r.get_fill_color()) for r in rg[::2]], run_time=0.7)
    elif mode in ("hippo", "grow"):
        p = c + np.array([rx*0.05, -ry*0.35, 0])
        hp = VMobject(stroke_color=YEL, stroke_width=10).set_points_smoothly([p + 0.22*np.array([math.cos(a)*(1 - a/9), math.sin(a)*(1 - a/9)*1.3, 0]) for a in np.linspace(0, 7, 18)])
        sc.play(b.animate.set_opacity(0.55), Create(hp), run_time=0.8)
        sc.play(Circumscribe(hp, color=YEL, shape=Circle), run_time=0.7)
        if mode == "grow": sc.play(hp.animate.scale(1.7).set_stroke(width=16), run_time=1.0)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.95, 36)), run_time=0.35)

def tpl_city(sc, z, w, label=None, dim=False):
    rr = random.Random(3); bl = VGroup(); wins = VGroup(); x = -6.6
    while x < 6.6:
        bw, bh = rr.uniform(0.6, 1.3), rr.uniform(1.2, 4.2)
        bd = Rectangle(width=bw, height=bh, fill_color=NAVY2, fill_opacity=1, stroke_color="#2C3D66", stroke_width=2).move_to([x + bw/2, -2.6 + bh/2, 0]); bl.add(bd)
        for wx in np.arange(x + 0.18, x + bw - 0.12, 0.28):
            for wy in np.arange(-2.3, -2.6 + bh - 0.2, 0.36):
                wins.add(Square(0.12, fill_color=YEL, fill_opacity=1, stroke_width=0).move_to([wx, wy, 0]).set_opacity(0))
        x += bw + 0.05
    road = Line([-7, -2.75, 0], [7, -2.75, 0], color="#55607A", stroke_width=10)
    g = VGroup(bl, wins, road); s = w/13.6; g.scale(s).move_to(z + DOWN*0.2)
    sc.add(stars_bg(70)); sc.play(FadeIn(bl, shift=UP*0.3), Create(road), run_time=0.6)
    on = [m for m in wins if rr.random() < 0.55]
    sc.play(LaggedStart(*[m.animate.set_opacity(rr.uniform(0.6, 1)) for m in on], lag_ratio=0.004), run_time=1.3)
    cars = VGroup(*[Dot(road.point_from_proportion(rr.random()*0.2), radius=0.06*s*2, color=rr.choice([WHITE, CORAL, YEL])) for _ in range(8)])
    sc.play(*[d.animate.move_to(road.point_from_proportion(rr.uniform(0.6, 1))) for d in cars], run_time=1.2, rate_func=linear)
    if dim:
        mn = moon(0.5).move_to(z + RIGHT*w*0.34 + UP*2.4)
        sc.play(*[m.animate.set_opacity(0.12) for m in on[::2]], FadeIn(mn, shift=DOWN*0.3), run_time=0.9)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.95, 40)), run_time=0.35)

def tpl_neuron(sc, z, w, label=None, links=0, spark=True):
    soma = Circle(radius=0.45, fill_color=PURP, fill_opacity=1, stroke_color=OUTL, stroke_width=5)
    rr = random.Random(2); den = VGroup()
    for a in np.linspace(1.2, 5.1, 6):
        e = np.array([math.cos(a), math.sin(a), 0])*1.4
        den.add(Line(e*0.3, e, color=PURP, stroke_width=7))
        for k in (-0.5, 0.5): den.add(Line(e, e + np.array([math.cos(a+k), math.sin(a+k), 0])*0.5, color=PURP, stroke_width=4))
    ax = VMobject(stroke_color=PURP, stroke_width=8).set_points_smoothly([[0.4, 0, 0], [1.6, 0.25, 0], [2.8, -0.2, 0], [3.8, 0.05, 0]])
    term = VGroup(*[Dot([3.8 + 0.35*math.cos(a), 0.05 + 0.35*math.sin(a), 0], radius=0.09, color=PURP) for a in (-0.8, 0, 0.8)])
    g = VGroup(den, ax, term, soma).move_to(ORIGIN + LEFT*0.6); fit(g, w*0.8, 4.0).move_to(z)
    sc.play(GrowFromCenter(soma), Create(den), run_time=0.6); sc.play(Create(ax), FadeIn(term), run_time=0.5)
    if spark:
        sp = Dot(radius=0.12, color=YEL).move_to(ax.get_start())
        sc.play(MoveAlongPath(sp, ax), run_time=0.8, rate_func=rate_functions.ease_in_quad)
        sc.play(Flash(term[1], color=YEL, line_length=0.3), FadeOut(sp), run_time=0.4)
    if links:
        R = g.width*0.62; others = VGroup(); ln = VGroup()
        for k in range(links):
            a = k/links*TAU + 0.3; p = soma.get_center() + np.array([R*math.cos(a), R*0.55*math.sin(a), 0])
            others.add(Dot(p, radius=0.09, color=rr.choice([TEAL, YEL, CORAL]))); ln.add(Line(soma.get_center(), p, color=GREY_B, stroke_width=2, stroke_opacity=0.6))
        sc.play(LaggedStart(*[AnimationGroup(Create(l), FadeIn(o, scale=2)) for l, o in zip(ln, others)], lag_ratio=0.08), run_time=1.0)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.8, 38)), run_time=0.35)

def tpl_bars(sc, z, w, a=2, b=20, la="WEIGHT", lb="ENERGY", label=None, unit="%"):
    base = z + DOWN*2.0; mx = max(a, b)
    for k, (v, l, cc) in enumerate(((a, la, TEAL), (b, lb, YEL))):
        x = z[0] + (-1 if k == 0 else 1)*w*0.2
        bar = Rectangle(width=w*0.18, height=max(0.12, 3.8*v/mx), fill_color=cc, fill_opacity=1, stroke_width=0).move_to([x, base[1], 0], aligned_edge=DOWN)
        sc.play(GrowFromEdge(bar, DOWN), run_time=0.7)
        sc.play(FadeIn(T(f"{v}{unit}", 54, cc).next_to(bar, UP, buff=0.15)), FadeIn(fit(T(l, 26, WHITE, MEDIUM), w*0.36).next_to([x, base[1], 0], DOWN, buff=0.25)), run_time=0.35)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.0, 36)), run_time=0.35)

def tpl_door(sc, z, w, label=None, idea="MILK", back=False):
    s = w/12.8 if w < 12 else 1.0
    floor = Line(LEFT*6, RIGHT*6, color=GREY_B, stroke_width=4).shift(DOWN*2.2)
    frame = Rectangle(width=1.7, height=3.3, stroke_color=CREAM, stroke_width=8).move_to([0.5, -0.55, 0])
    panel = Rectangle(width=1.6, height=3.2, fill_color="#8A5A3C", fill_opacity=1, stroke_color=OUTL, stroke_width=4).move_to(frame)
    wall = VGroup(Rectangle(width=5.6, height=4.6, fill_color="#26324F", fill_opacity=1, stroke_width=0).move_to([-2.65, 0.1, 0]),
                  Rectangle(width=5.6, height=4.6, fill_color="#2F2A4F", fill_opacity=1, stroke_width=0).move_to([3.65, 0.1, 0]))
    pers = person_icon(1.4).move_to([-3.4, -1.25, 0]); tb = thought(idea).move_to([-2.6, 1.6, 0])
    g = VGroup(wall, floor, frame, panel, pers, tb).scale(s).move_to(z)
    sc.play(FadeIn(VGroup(wall, floor, frame, panel)), run_time=0.4)
    sc.play(FadeIn(pers, shift=RIGHT*0.4), FadeIn(tb, scale=0.6), run_time=0.5)
    sc.play(panel.animate.stretch(0.12, 0, about_edge=LEFT), run_time=0.4)
    dx = RIGHT*4.0*s
    sc.play(pers.animate.shift(dx), tb.animate.shift(dx), run_time=1.1, rate_func=rate_functions.ease_in_out_sine)
    q = T("?", 60, OUTL).move_to(tb[0][0])
    sc.play(FadeOut(tb[1], scale=0.2), FadeIn(q, scale=1.6), Flash(tb[0][0], color=CORAL, line_length=0.3), run_time=0.6)
    if back:
        sc.play(pers.animate.shift(-dx), tb[0].animate.shift(-dx), q.animate.shift(-dx), run_time=1.0)
        idea2 = fit(T(idea, 30, OUTL), 1.7*s).move_to(tb[0][0]); sc.play(FadeOut(q), FadeIn(idea2, scale=1.5), run_time=0.4)
        sc.play(Indicate(tb[0][0], color=YEL), run_time=0.5)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.95, 40)), run_time=0.35)

def tpl_film(sc, z, w, items=("SCENE 1", "SCENE 2", "SCENE 3"), cut=False, label=None):
    cards = VGroup()
    for k, t in enumerate(items):
        card = RoundedRectangle(corner_radius=0.15, width=3.0, height=2.0, fill_color=[NAVY2, "#2B2450", "#20403F"][k % 3], fill_opacity=1, stroke_color=CREAM, stroke_width=4)
        holes = VGroup(*[Square(0.16, fill_color=CREAM, fill_opacity=0.8, stroke_width=0).move_to(card.get_corner(UL) + RIGHT*(0.35 + 0.46*h) + DOWN*0.18) for h in range(6)])
        holes2 = holes.copy().shift(DOWN*1.64)
        cards.add(VGroup(card, holes, holes2, fit(T(t, 28, WHITE), 2.6).move_to(card)))
    cards.arrange(RIGHT, buff=0.12); fit(cards, w*0.95, 3.0).move_to(z)
    sc.play(LaggedStart(*[FadeIn(c, shift=LEFT*0.5) for c in cards], lag_ratio=0.25), run_time=0.9)
    if cut and len(cards) > 1:
        p = (cards[0].get_right() + cards[1].get_left())/2
        door = Rectangle(width=0.5, height=1.0, fill_color="#8A5A3C", fill_opacity=1, stroke_color=CREAM, stroke_width=3).move_to(p + UP*1.9)
        sc.play(FadeIn(door, shift=DOWN*0.4), run_time=0.35)
        ln = DashedLine(p + UP*1.3, p + DOWN*1.3, color=CORAL, stroke_width=6)
        sc.play(Create(ln), *[c.animate.shift(RIGHT*0.5) for c in cards[1:]], cards[0].animate.shift(LEFT*0.3).set_opacity(0.45), run_time=0.6)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.7, 38)), run_time=0.35)

def tpl_post(sc, z, w, label=None, out_text="LONG-TERM"):
    box = RoundedRectangle(corner_radius=0.2, width=3.2, height=1.8, fill_color=PURP, fill_opacity=1, stroke_color=OUTL, stroke_width=5)
    bt = T("HIPPOCAMPUS", 26, WHITE).move_to(box)
    g = VGroup(box, bt); fit(g, w*0.4, 2).move_to(z)
    def env():
        r = Rectangle(width=0.55, height=0.36, fill_color=CREAM, fill_opacity=1, stroke_color=OUTL, stroke_width=3)
        return VGroup(r, VMobject(stroke_color=OUTL, stroke_width=3).set_points_as_corners([r.get_corner(UL), r.get_center() + DOWN*0.05, r.get_corner(UR)]))
    rr = random.Random(1)
    ins = VGroup(*[env().move_to(z + np.array([-w*0.46, rr.uniform(-2, 2), 0])) for _ in range(6)])
    sc.play(FadeIn(g, scale=0.7), FadeIn(ins), run_time=0.5)
    sc.play(LaggedStart(*[e.animate.move_to(box.get_center()).scale(0.4).set_opacity(0) for e in ins], lag_ratio=0.12), run_time=1.2)
    sc.play(Indicate(box, color=YEL), run_time=0.4)
    tg = [z + np.array([w*0.42, y, 0]) for y in (1.8, 0.6, -0.6, -1.8)]
    outs = VGroup(*[env().move_to(box.get_center()).scale(0.4) for _ in tg])
    sc.add(outs); sc.play(*[e.animate.move_to(p).scale(2.5) for e, p in zip(outs, tg)], run_time=0.9)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.95, 36)), run_time=0.35)

def tpl_clean(sc, z, w, mode="wash", label=None):
    rr = random.Random(6); cells = VGroup(); waste = VGroup()
    for i in range(7):
        for j in range(4):
            cells.add(Circle(radius=0.5, fill_color=PINK, fill_opacity=1, stroke_color=OUTL, stroke_width=3).move_to([-3.6 + i*1.2 + (0.6 if j % 2 else 0), -1.8 + j*1.2, 0]))
    for _ in range(40):
        waste.add(Dot([rr.uniform(-4, 4), rr.uniform(-2.3, 2.0), 0], radius=0.07, color="#8C8C8C"))
    g = VGroup(cells, waste); fit(g, w*0.92, 5.0).move_to(z + DOWN*0.1)
    sc.play(FadeIn(cells, scale=0.9), run_time=0.5); sc.play(LaggedStart(*[FadeIn(d, scale=2) for d in waste], lag_ratio=0.02), run_time=0.7)
    if mode == "dirty":
        more = VGroup(*[Dot(z + np.array([rr.uniform(-w*0.42, w*0.42), rr.uniform(-2.3, 2.0), 0]), radius=0.07, color="#8C8C8C") for _ in range(50)])
        sc.play(LaggedStart(*[FadeIn(d, scale=2) for d in more], lag_ratio=0.02), cells.animate.set_fill(PINK2), run_time=1.2)
    if mode in ("open", "wash"):
        sc.play(*[c.animate.scale(0.72) for c in cells], run_time=0.8)
        if mode == "open": sc.play(FadeIn(T("+60%", 80, YEL).move_to(z + UP*0.2), scale=1.6), run_time=0.4)
    if mode == "wash":
        fl = VGroup(*[Dot(z + np.array([-w*0.5 - rr.uniform(0, 2), rr.uniform(-2.4, 2.1), 0]), radius=0.09, color="#7FD6FF") for _ in range(45)])
        sc.add(fl)
        sc.play(fl.animate.shift(RIGHT*(w + 2.5)), LaggedStart(*[FadeOut(d, shift=RIGHT*0.8) for d in sorted(waste, key=lambda m: m.get_x())], lag_ratio=0.03),
                run_time=1.6, rate_func=linear)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.95, 38)), run_time=0.35)

def tpl_maze(sc, z, w, label=None, replay=False):
    walls = [((-3, -2), (3, -2)), ((3, -2), (3, 2)), ((3, 2), (-3, 2)), ((-3, 2), (-3, -2)),
             ((-2, 2), (-2, -1)), ((-1, -2), (-1, 1)), ((0, 2), (0, -1)), ((1, -2), (1, 1)), ((2, 2), (2, -1))]
    mz = VGroup(*[Line([a[0], a[1], 0], [b[0], b[1], 0], color=CREAM, stroke_width=7) for a, b in walls])
    path = VMobject().set_points_as_corners([[-2.5, 1.5, 0], [-2.5, -1.5, 0], [-1.5, -1.5, 0], [-1.5, 1.5, 0], [-0.5, 1.5, 0], [-0.5, -1.5, 0],
                                             [0.5, -1.5, 0], [0.5, 1.5, 0], [1.5, 1.5, 0], [1.5, -1.5, 0], [2.5, -1.5, 0], [2.5, 1.5, 0]])
    cheese = Triangle(fill_color=YEL, fill_opacity=1, stroke_color=OUTL, stroke_width=3).scale(0.3).move_to([2.5, 1.5, 0])
    cells = VGroup(*[Circle(radius=0.28, fill_color=GREY_D, fill_opacity=1, stroke_color=WHITE, stroke_width=3) for _ in range(6)]).arrange(RIGHT, buff=0.3).move_to(UP*2.8)
    g = VGroup(mz, path, cheese, cells); fit(g, w*0.92, 5.6).move_to(z + DOWN*0.1)
    order = [2, 0, 4, 1, 5, 3]
    night = None
    if replay:
        night = Rectangle(width=16, height=9, fill_color="#0A1030", fill_opacity=0.55, stroke_width=0)
    sc.play(Create(mz), FadeIn(cheese), FadeIn(cells), run_time=0.6)
    if night: sc.add(night); sc.bring_to_front(mz, cheese, cells); sc.play(FadeIn(moon(0.4).move_to(z + RIGHT*w*0.38 + UP*2.6)), run_time=0.3)
    rat = Dot(path.get_start(), radius=0.16, color=CORAL if not replay else "#9FD8FF")
    rt = 1.0 if replay else 2.6
    flashes = [Succession(Wait(rt*k/6 + 0.01), cells[o].animate(run_time=rt/8).set_fill(YEL)) for k, o in enumerate(order)]
    sc.play(MoveAlongPath(rat, path), *flashes, run_time=rt, rate_func=linear)
    if label: sc.play(FadeIn(label_at(z, w, label, -3.05, 34)), run_time=0.35)

def tpl_roads(sc, z, w, label=None):
    grid = VGroup(*[Line([-5, y, 0], [5, y, 0], color=GREY_B, stroke_width=5) for y in (-2, -1, 0, 1, 2)],
                  *[Line([x, -2, 0], [x, 2, 0], color=GREY_B, stroke_width=5) for x in (-4, -2, 0, 2, 4)])
    route = VMobject(stroke_color=YEL, stroke_width=6).set_points_as_corners([[-5, -1, 0], [-2, -1, 0], [-2, 1, 0], [2, 1, 0], [2, 0, 0], [5, 0, 0]])
    g = VGroup(grid, route); fit(g, w*0.92, 4.6).move_to(z + DOWN*0.2)
    sc.play(Create(grid), run_time=0.6); sc.play(Create(route), run_time=0.8)
    sc.play(route.animate.set_stroke(width=22), grid.animate.set_opacity(0.25), run_time=1.1)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.95, 40)), run_time=0.35)

def tpl_control(sc, z, w, label=None, empty=False):
    mons = VGroup(*[RoundedRectangle(corner_radius=0.1, width=2.0, height=1.3, fill_color="#173A4A", fill_opacity=1, stroke_color=TEAL, stroke_width=4) for _ in range(3)]).arrange(RIGHT, buff=0.25).move_to(UP*1.2)
    desk = Rectangle(width=7.0, height=0.35, fill_color="#3A3F55", fill_opacity=1, stroke_width=0).move_to(DOWN*0.4)
    lev = VGroup(*[VGroup(Line([x, -0.25, 0], [x + 0.2, 0.35, 0], color=GREY_B, stroke_width=6), Dot([x + 0.2, 0.35, 0], radius=0.1, color=CORAL)) for x in (-2.6, -2.1, 2.1, 2.6)])
    chair = VGroup(RoundedRectangle(corner_radius=0.15, width=1.3, height=1.4, fill_color="#55304A", fill_opacity=1, stroke_width=0).move_to(DOWN*1.1),
                   Rectangle(width=1.5, height=0.3, fill_color="#55304A", fill_opacity=1, stroke_width=0).move_to(DOWN*1.9),
                   Line(DOWN*2.05, DOWN*2.6, color=GREY_B, stroke_width=8))
    g = VGroup(mons, desk, lev, chair); fit(g, w*0.85, 4.6).move_to(z + DOWN*0.1)
    sc.play(FadeIn(desk), LaggedStart(*[FadeIn(m, shift=UP*0.2) for m in mons], lag_ratio=0.2), FadeIn(lev), run_time=0.7)
    sc.play(FadeIn(chair, shift=UP*0.3), *[m.animate.set_fill("#2E7F9A") for m in mons], run_time=0.5)
    if empty:
        q = T("?", 110, YEL).move_to(chair[0]); sc.play(FadeIn(q, scale=2), run_time=0.4)
        sc.play(*[m.animate.set_fill("#222") for m in mons], run_time=0.5)
    else:
        boss = person_icon(0.8, CREAM).move_to(chair[0].get_center() + UP*0.4); sc.play(FadeIn(boss, shift=DOWN*0.3), run_time=0.4)
        sc.play(*[Indicate(l) for l in lev], run_time=0.6)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.95, 40)), run_time=0.35)

def tpl_split(sc, z, w, label=None, word=None):
    L = Ellipse(width=2.0, height=3.2, fill_color=PINK, fill_opacity=1, stroke_color=OUTL, stroke_width=5).shift(LEFT*1.05)
    R = Ellipse(width=2.0, height=3.2, fill_color=PINK, fill_opacity=1, stroke_color=OUTL, stroke_width=5).shift(RIGHT*1.05)
    br = Rectangle(width=0.7, height=1.1, fill_color=YEL, fill_opacity=1, stroke_color=OUTL, stroke_width=3)
    g = VGroup(L, R, br); fit(g, w*0.6, 3.8).move_to(z)
    sc.play(FadeIn(L, shift=RIGHT*0.3), FadeIn(R, shift=LEFT*0.3), run_time=0.5); sc.play(GrowFromCenter(br), run_time=0.3)
    cut = Line(br.get_top() + UP*0.3, br.get_bottom() + DOWN*0.3, color=CORAL, stroke_width=10)
    sc.play(Create(cut), run_time=0.3)
    sc.play(FadeOut(br, scale=0.3), FadeOut(cut), L.animate.shift(LEFT*0.35), R.animate.shift(RIGHT*0.35), run_time=0.6)
    if word:
        wt = tag(word, YEL).move_to(R.get_top() + UP*0.6); sc.play(FadeIn(wt, shift=DOWN*0.2), Indicate(R, color=YEL), run_time=0.6)
        q = T("?", 70, WHITE).move_to(L); sc.play(FadeIn(q, scale=1.6), run_time=0.35)
        sc.play(FadeIn(fit(T("SPEAKS", 24, CREAM), L.width).next_to(L, DOWN, buff=0.2)), FadeIn(fit(T("SEES", 24, CREAM), R.width).next_to(R, DOWN, buff=0.2)), run_time=0.35)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.95, 38)), run_time=0.35)

def tpl_tug(sc, z, w, left="EAT IT!", right="DON'T!", label=None):
    cake = VGroup(Rectangle(width=1.8, height=0.6, fill_color="#B5651D", fill_opacity=1, stroke_color=OUTL, stroke_width=4).move_to(DOWN*0.3),
                  Rectangle(width=1.8, height=0.25, fill_color=CREAM, fill_opacity=1, stroke_color=OUTL, stroke_width=4).move_to(UP*0.12),
                  Rectangle(width=1.8, height=0.5, fill_color="#8B4513", fill_opacity=1, stroke_color=OUTL, stroke_width=4).move_to(UP*0.5),
                  Dot(UP*0.95, radius=0.16, color=CORAL))
    bl = VGroup(RoundedRectangle(corner_radius=0.3, width=2.6, height=1.1, fill_color=TEAL, fill_opacity=1, stroke_width=0), T(left, 34, OUTL)).move_to(LEFT*3.2 + UP*1.3)
    brr = VGroup(RoundedRectangle(corner_radius=0.3, width=2.6, height=1.1, fill_color=CORAL, fill_opacity=1, stroke_width=0), T(right, 34, OUTL)).move_to(RIGHT*3.2 + UP*1.3)
    for b_ in (bl, brr): fit(b_[1], 2.3)
    g = VGroup(cake, bl, brr); fit(g, w*0.95, 4).move_to(z)
    sc.play(FadeIn(cake, scale=0.7), run_time=0.4)
    sc.play(FadeIn(bl, shift=RIGHT*0.3), run_time=0.3); sc.play(FadeIn(brr, shift=LEFT*0.3), run_time=0.3)
    for _ in range(2): sc.play(Indicate(bl, scale_factor=1.15), run_time=0.35); sc.play(Indicate(brr, scale_factor=1.15), run_time=0.35)
    if label: sc.play(FadeIn(label_at(z, w, label, -2.8, 36)), run_time=0.35)

def tpl_traffic(sc, z, w, label=None):
    rr = random.Random(9)
    ds = VGroup(*[Dot(z + np.array([rr.uniform(-w*0.46, w*0.46), rr.uniform(-2.5, 2.3), 0]), radius=rr.uniform(0.04, 0.1), color=rr.choice([YEL, WHITE, "#9FD8FF", CORAL])) for _ in range(160)])
    ds.t = 0.0
    def upd(m, dt):
        m.t += dt
        for d in m: d.set_opacity(0.12 + 0.88*max(0.0, math.sin(m.t*2.6 - (d.get_x() - z[0])*0.9 + 0.6*math.sin(d.get_y()))))
    sc.add(ds); ds.add_updater(upd)
    sc.wait(1.2)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.95, 40)), run_time=0.35)
    sc.wait(0.8)

# ======================= ШАБЛОНЫ ВЫПУСКА 3 (небо) =======================
SKYC = {"day": ["#1E5FAE", "#4F95DA", "#9CCBF0"], "sunset": ["#2B2B6B", "#C2477A", "#F28C38", "#FFD27A"],
        "mars_day": ["#8A6A45", "#C49A6C", "#E7C9A0"], "mars_sunset": ["#4A3A2A", "#5C7FA8", "#A9D6FF"], "space": ["#000000", "#050814", "#0B1530"]}
def sky_bg(mode, w, h=8.2, z=ORIGIN, n=24):
    cols = SKYC[mode]; g = VGroup()
    for k in range(n):
        t = k/(n - 1); seg = min(len(cols) - 2, int(t*(len(cols) - 1))); u = t*(len(cols) - 1) - seg
        g.add(Rectangle(width=w, height=h/n + 0.02, fill_color=interpolate_color(ManimColor(cols[seg]), ManimColor(cols[seg + 1]), u),
                        fill_opacity=1, stroke_width=0).move_to(z + UP*(h/2 - (k + 0.5)*h/n)))
    return g
def hills(w, z, color="#1C2B3A", y=-2.6):
    pts = [[z[0] - w/2, -4.2, 0]] + [[z[0] - w/2 + w*k/10, y + 0.35*math.sin(k*1.7) + 0.2*math.cos(k*3.1), 0] for k in range(11)] + [[z[0] + w/2, -4.2, 0]]
    return Polygon(*pts, fill_color=color, fill_opacity=1, stroke_width=0)
def sun(r=0.55, color=YEL):
    return VGroup(*[Circle(radius=r*(1 + 0.35*k), fill_color=color, fill_opacity=0.18/(k + 1), stroke_width=0) for k in range(3, 0, -1)],
                  Circle(radius=r, fill_color=color, fill_opacity=1, stroke_width=0))
RAINBOW = ["#FF4B4B", "#FF9F3B", "#FFE14B", "#5CD65C", "#3B8BFF", "#9B5BFF"]
def wave(color, wl, amp=0.35, x0=-3, x1=3, y=0, phase=0):
    return ParametricFunction(lambda t: np.array([t, y + amp*math.sin(TAU*t/wl + phase), 0]), t_range=[x0, x1, 0.02], color=color, stroke_width=6)

def tpl_sky(sc, z, w, mode="day", label=None):
    sc.add(sky_bg(mode, w + 0.1, z=z))
    low = mode in ("sunset", "mars_sunset")
    s = sun(0.5, {"space": "#FFFFFF", "sunset": "#FFB347", "mars_sunset": "#CFE8FF", "mars_day": "#FFF0D0"}.get(mode, "#FFF2D0")).move_to(z + (UP*2.2 + RIGHT*w*0.25 if not low else DOWN*1.6 + RIGHT*w*0.15))
    gr = hills(w + 0.1, z, "#5A2E1E" if mode.startswith("mars") else ("#142030" if mode != "day" else "#2E6B3A"))
    if mode == "space": gr = VGroup(*[Dot(z + np.array([random.uniform(-w/2, w/2), random.uniform(-3.8, 3.8), 0]), radius=0.02, color=WHITE) for _ in range(80)])
    sc.play(FadeIn(s, shift=(UP if low else DOWN)*0.3), FadeIn(gr), run_time=0.6)
    sc.play(s.animate.shift((DOWN*0.35) if low else (UP*0.15 + LEFT*0.2)), run_time=1.6, rate_func=linear)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.0, 40)), run_time=0.35)

def tpl_prism(sc, z, w, label=None):
    pr = Triangle(fill_color="#BFE7FF", fill_opacity=0.35, stroke_color=WHITE, stroke_width=5).scale(1.2).move_to(z + LEFT*0.4)
    beam = Line(z + LEFT*w*0.48 + UP*0.25, pr.get_center() + LEFT*0.3, color=WHITE, stroke_width=10)
    sc.play(FadeIn(pr), run_time=0.4); sc.play(Create(beam), run_time=0.6)
    out = VGroup(*[Line(pr.get_center() + RIGHT*0.35, z + RIGHT*w*0.46 + UP*(0.9 - k*0.4), color=c, stroke_width=9) for k, c in enumerate(RAINBOW)])
    sc.play(LaggedStart(*[Create(l) for l in out], lag_ratio=0.12), run_time=1.0)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.9, 40)), run_time=0.35)

def tpl_waves(sc, z, w, label=None, violet=False):
    s = w/12.8 if w < 12 else 1.0
    ph = ValueTracker(0)
    specs = [(RAINBOW[0], 2.4, 1.2, "LONG · LAZY"), (RAINBOW[4], 0.8, -1.0, "SHORT · FAST")]
    if violet: specs = [(RAINBOW[4], 0.8, 1.2, "BLUE"), (RAINBOW[5], 0.55, -1.0, "VIOLET · EVEN SHORTER")]
    ws = [always_redraw(lambda c=c, wl=wl, y=y: wave(c, wl, 0.4, z[0] - w*0.42, z[0] + w*0.3, z[1] + y*s*1.4, ph.get_value()*TAU/wl)) for c, wl, y, _ in specs]
    lbs = [fit(T(t_, 26, c), w*0.22).move_to(z + RIGHT*w*0.38 + UP*y*s*1.4) for c, wl, y, t_ in specs]
    sc.add(*ws); sc.play(*[FadeIn(l) for l in lbs], run_time=0.4)
    sc.play(ph.animate.set_value(-3), run_time=2.4, rate_func=linear)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.0, 38)), run_time=0.35)

def molecules(z, w, n=36, seed=5, h=4.6):
    rr = random.Random(seed); g = VGroup()
    for _ in range(n):
        p = z + np.array([rr.uniform(-w*0.42, w*0.42), rr.uniform(-h/2, h/2), 0]); a = rr.uniform(0, PI)
        d = np.array([math.cos(a), math.sin(a), 0])*0.09
        g.add(VGroup(Dot(p - d, radius=0.07, color="#CFE3FF"), Dot(p + d, radius=0.07, color="#CFE3FF")))
    return g
def tpl_pinball(sc, z, w, label=None, only=None):
    m = molecules(z, w); sc.play(LaggedStart(*[FadeIn(x, scale=2) for x in m], lag_ratio=0.02), run_time=0.7)
    anims = []
    if only != "blue":
        red = Dot(z + LEFT*w*0.47 + UP*0.8, radius=0.13, color=RAINBOW[0])
        anims.append(red.animate.move_to(z + RIGHT*w*0.47 + UP*0.6)); sc.add(red)
    if only != "red":
        rr = random.Random(8); pts = [z + LEFT*w*0.47 + DOWN*0.6]
        for k in range(7): pts.append(z + np.array([-w*0.36 + k*w*0.1, rr.uniform(-2, 2), 0]))
        path = VMobject().set_points_as_corners(pts); blue = Dot(pts[0], radius=0.13, color=RAINBOW[4]); sc.add(blue)
        trail = TracedPath(blue.get_center, stroke_color=RAINBOW[4], stroke_width=3, stroke_opacity=0.6); sc.add(trail)
        anims.append(MoveAlongPath(blue, path))
    sc.play(*anims, run_time=2.0, rate_func=linear)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.95, 40)), run_time=0.35)

def tpl_scatter(sc, z, w, label=None):
    sc.add(sky_bg("day", w + 0.1, z=z)); gr = hills(w + 0.1, z, "#2E6B3A"); sc.add(gr)
    pers = person_icon(0.9, OUTL).move_to(z + DOWN*2.3); sc.play(FadeIn(pers, shift=UP*0.2), run_time=0.3)
    rr = random.Random(2)
    arrows = VGroup(*[Arrow(z + np.array([rr.uniform(-w*0.45, w*0.45), rr.uniform(0, 3.4), 0]), pers.get_top(), buff=0.25, color="#E8F4FF",
                            stroke_width=4, max_tip_length_to_length_ratio=0.08) for _ in range(14)])
    sc.play(LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=0.08), run_time=1.6)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.0, 40)), run_time=0.35)

def tpl_spectrum(sc, z, w, label=None, mark=None):
    bar = VGroup(*[Rectangle(width=w*0.13, height=0.9, fill_color=c, fill_opacity=1, stroke_width=0) for c in RAINBOW]).arrange(RIGHT, buff=0).move_to(z)
    nm = VGroup(*[T(t_, 24, WHITE).next_to(b, DOWN, buff=0.2) for t_, b in zip(["RED", "ORANGE", "YELLOW", "GREEN", "BLUE", "VIOLET"], bar)])
    for x in nm: fit(x, w*0.12)
    sc.play(LaggedStart(*[GrowFromEdge(b, LEFT) for b in bar], lag_ratio=0.1), run_time=0.8); sc.play(FadeIn(nm), run_time=0.3)
    if mark is not None:
        sc.play(Circumscribe(bar[mark], color=WHITE, buff=0.12), bar[mark].animate.scale(1.15), run_time=0.9)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.6, 40)), run_time=0.35)

def tpl_eye(sc, z, w, label=None, result="= BLUE"):
    eye = VGroup(Ellipse(width=3.2, height=1.7, fill_color=WHITE, fill_opacity=1, stroke_color=OUTL, stroke_width=6),
                 Circle(radius=0.62, fill_color="#3B8BFF", fill_opacity=1, stroke_width=0), Circle(radius=0.28, fill_color=OUTL, fill_opacity=1, stroke_width=0))
    eye.move_to(z + LEFT*w*0.24); fit(eye, w*0.38, 2.2)
    bars = VGroup(*[Rectangle(width=0.55, height=hh, fill_color=c, fill_opacity=1, stroke_width=0) for c, hh in (("#FF4B4B", 0.9), ("#5CD65C", 1.4), ("#3B8BFF", 2.4))])
    bars.arrange(RIGHT, buff=0.25, aligned_edge=DOWN).move_to(z + RIGHT*w*0.12 + DOWN*0.2)
    sc.play(FadeIn(eye, scale=0.8), run_time=0.4)
    sc.play(LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.2), run_time=0.9)
    res = T(result, 52, "#8FC4FF").move_to(z + RIGHT*w*0.36); fit(res, w*0.26)
    sc.play(FadeIn(res, shift=LEFT*0.3), run_time=0.4)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.9, 38)), run_time=0.35)

def tpl_path(sc, z, w, label=None, sunset=True):
    R = 9.0; c = z + DOWN*(R + 2.0)
    earth = Arc(radius=R, start_angle=PI/2 - 0.55, angle=1.1, arc_center=c, color="#2E6B3A", stroke_width=18)
    atm = Arc(radius=R + 1.1, start_angle=PI/2 - 0.6, angle=1.2, arc_center=c, color="#7FB8FF", stroke_width=40, stroke_opacity=0.35)
    pers = Dot(c + UP*R, radius=0.12, color=WHITE)
    sc.play(Create(earth), FadeIn(atm), FadeIn(pers), run_time=0.6)
    noon = Arrow(c + UP*(R + 2.4), pers.get_center(), buff=0.15, color=YEL, stroke_width=7)
    sc.play(GrowArrow(noon), run_time=0.5)
    if sunset:
        st = c + UP*(R + 0.25) + LEFT*w*0.46
        lng = Arrow(st, pers.get_center(), buff=0.15, color="#FF9F3B", stroke_width=7)
        sc.play(noon.animate.set_opacity(0.3), GrowArrow(lng), run_time=0.8)
        drops = VGroup(*[Dot(st + (pers.get_center() - st)*k/9, radius=0.07, color=RAINBOW[4]) for k in range(1, 9)])
        sc.play(LaggedStart(*[d.animate.shift(UP*random.uniform(0.6, 1.4)).set_opacity(0) for d in drops], lag_ratio=0.1), run_time=1.0)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.0, 38)), run_time=0.35)

def tpl_glass(sc, z, w, label=None, through=False):
    gl = VGroup(Rectangle(width=1.6, height=2.6, fill_color="#DCEBFF", fill_opacity=0.5, stroke_color=WHITE, stroke_width=5),
                Line(LEFT*0.8 + UP*0.9, RIGHT*0.8 + UP*0.9, color=WHITE, stroke_width=3)).move_to(z + DOWN*0.3)
    torch = VGroup(RoundedRectangle(corner_radius=0.08, width=1.1, height=0.45, fill_color=GREY_D, fill_opacity=1, stroke_width=0)).move_to(z + LEFT*w*0.36 + DOWN*0.3)
    sc.play(FadeIn(gl), FadeIn(torch), run_time=0.4)
    beam = Polygon(torch.get_right() + UP*0.1, torch.get_right() + DOWN*0.1, gl.get_left() + DOWN*0.45, gl.get_left() + UP*0.45,
                   fill_color=WHITE, fill_opacity=0.55, stroke_width=0)
    sc.play(FadeIn(beam), run_time=0.4)
    sc.play(gl[0].animate.set_fill("#A9CDFF", 0.85), run_time=0.6)
    if through:
        spot = Circle(radius=0.55, fill_color="#FF9F3B", fill_opacity=0.9, stroke_width=0).move_to(gl.get_right() + RIGHT*w*0.16)
        out = Polygon(gl.get_right() + UP*0.3, gl.get_right() + DOWN*0.3, spot.get_bottom(), spot.get_top(), fill_color="#FFB347", fill_opacity=0.6, stroke_width=0)
        sc.play(FadeIn(out), GrowFromCenter(spot), run_time=0.6)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.9, 38)), run_time=0.35)

def tpl_cloudscatter(sc, z, w, label=None):
    drop = Circle(radius=1.3, fill_color="#DDEEFF", fill_opacity=0.7, stroke_color=WHITE, stroke_width=4).move_to(z)
    mol = VGroup(Dot(z + LEFT*w*0.32 + DOWN*1.8, radius=0.06, color="#CFE3FF"), Dot(z + LEFT*w*0.32 + RIGHT*0.14 + DOWN*1.8, radius=0.06, color="#CFE3FF"))
    sc.play(GrowFromCenter(drop), FadeIn(mol), run_time=0.5)
    sc.play(FadeIn(fit(T("DROPLET", 24, WHITE), 1.8).next_to(drop, DOWN, buff=0.15)), FadeIn(fit(T("MOLECULE", 20, WHITE), 1.6).next_to(mol, DOWN, buff=0.15)), run_time=0.3)
    ins = VGroup(*[Line(z + LEFT*w*0.45 + UP*(0.5 - k*0.2), drop.get_left() + UP*(0.5 - k*0.2), color=c, stroke_width=6) for k, c in enumerate(RAINBOW)])
    sc.play(LaggedStart(*[Create(l) for l in ins], lag_ratio=0.08), run_time=0.6)
    outs = VGroup(*[Line(drop.get_center(), drop.get_center() + 2.6*np.array([math.cos(a), math.sin(a), 0]), color=RAINBOW[k % 6], stroke_width=5)
                    for k, a in enumerate(np.linspace(-1.2, 1.2, 12))])
    sc.play(LaggedStart(*[Create(l) for l in outs], lag_ratio=0.05), run_time=0.8)
    sc.play(*[l.animate.set_color(WHITE) for l in outs], run_time=0.5)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.9, 38)), run_time=0.35)

def tpl_ascent(sc, z, w, label=None):
    km = ValueTracker(0)
    bg = always_redraw(lambda: Rectangle(width=w + 0.1, height=8.3, stroke_width=0, fill_opacity=1,
                                         fill_color=interpolate_color(ManimColor("#4F95DA"), ManimColor("#000000"), min(1, km.get_value()/100))).move_to(z))
    num = always_redraw(lambda: T(f"{int(km.get_value())} KM", 64, WHITE).move_to(z + RIGHT*w*0.25))
    stars = VGroup(*[Dot(z + np.array([random.uniform(-w/2, w/2), random.uniform(-3.8, 3.8), 0]), radius=0.025, color=WHITE) for _ in range(60)]).set_opacity(0)
    sc.add(bg, stars, num)
    sc.play(km.animate.set_value(100), stars.animate.set_opacity(1), run_time=3.0, rate_func=rate_functions.ease_in_quad)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.0, 40)), run_time=0.35)

def tpl_thinline(sc, z, w, label=None, apple=False):
    if not apple:
        R = 6.0; c = z + DOWN*(R + 0.6)
        earth = Circle(radius=R, fill_color="#1D4E89", fill_opacity=1, stroke_width=0).move_to(c)
        glow = Circle(radius=R + 0.12, stroke_color="#7FC8FF", stroke_width=10, stroke_opacity=0.9).move_to(c)
        sc.add(VGroup(*[Dot(z + np.array([random.uniform(-w/2, w/2), random.uniform(0, 3.8), 0]), radius=0.02, color=WHITE) for _ in range(60)]))
        sc.play(FadeIn(earth, shift=UP*0.3), run_time=0.6); sc.play(Create(glow), run_time=1.0)
        sc.play(Indicate(glow, color="#BFE6FF", scale_factor=1.0), run_time=0.6)
    else:
        ap = VGroup(Circle(radius=1.5, fill_color="#D93A3A", fill_opacity=1, stroke_width=0), Circle(radius=1.5, stroke_color="#FF8A8A", stroke_width=4),
                    Line(UP*1.5, UP*2.0, color="#6B3E1E", stroke_width=8)).move_to(z + LEFT*w*0.2)
        er = VGroup(Circle(radius=1.5, fill_color="#1D4E89", fill_opacity=1, stroke_width=0), Circle(radius=1.52, stroke_color="#7FC8FF", stroke_width=4)).move_to(z + RIGHT*w*0.2)
        sc.play(FadeIn(ap), FadeIn(er), run_time=0.5); sc.play(Write(T("≈", 90, WHITE).move_to(z)), run_time=0.4)
        sc.play(Indicate(ap[1]), Indicate(er[1]), run_time=0.8)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.0, 40)), run_time=0.35)

def tpl_words(sc, z, w, label=None):
    order = [("BLACK", "#222222"), ("WHITE", "#F2F2F2"), ("RED", "#FF4B4B"), ("GREEN", "#5CD65C"), ("YELLOW", "#FFE14B"), ("BLUE", "#3B8BFF")]
    chips = VGroup(*[VGroup(RoundedRectangle(corner_radius=0.2, width=1.7, height=0.7, fill_color=c, fill_opacity=1, stroke_color=WHITE, stroke_width=2),
                            T(t_, 24, OUTL if t_ in ("WHITE", "YELLOW") else WHITE)) for t_, c in order]).arrange(RIGHT, buff=0.15)
    fit(chips, w*0.92).move_to(z)
    sc.play(LaggedStart(*[FadeIn(ch, shift=UP*0.3) for ch in chips[:-1]], lag_ratio=0.25), run_time=1.4)
    sc.play(FadeIn(chips[-1], scale=1.4), run_time=0.5); sc.play(Circumscribe(chips[-1], color=YEL), run_time=0.7)
    if label: sc.play(FadeIn(label_at(z, w, label, 2.4, 38)), run_time=0.35)

def tpl_qcard(sc, z, w, n="1/3", text="WHY IS IT BLUE?"):
    tg = tag(f"QUESTION {n}" if "/" in n else n, YEL).move_to(z + UP*0.9)
    tx = fit(T(text, 78, WHITE), w*0.88).move_to(z + DOWN*0.4)
    sc.play(FadeIn(tg, shift=DOWN*0.3), run_time=0.35); sc.play(Write(tx), run_time=0.8)
    sc.play(Indicate(tx, color=YEL, scale_factor=1.05), run_time=0.6)

# ======================= ШАБЛОНЫ ВЫПУСКА 4 (холодный воздух) =======================
ICE, FROST, WARM, BLOOD, AIRP = "#9FD8FF", "#E8F6FF", "#FF9F3B", "#E0485A", "#F3A6A0"
def ccol(u, c0=ICE, c1=WARM): return interpolate_color(ManimColor(c0), ManimColor(c1), max(0.0, min(1.0, float(u))))
def P(z, x, y): return np.array([z[0] + x, z[1] + y, 0.0])
def winter_bg(w, z=ORIGIN, h=8.2, n=20):
    return VGroup(*[Rectangle(width=w, height=h/n + 0.02, fill_color=ccol(k/(n - 1), "#0B1A33", "#2C5A8C"), fill_opacity=1, stroke_width=0)
                    .move_to(z + UP*(h/2 - (k + 0.5)*h/n)) for k in range(n)])
def snow(z, w, n=46, seed=4):
    rr = random.Random(seed)
    return VGroup(*[Dot(P(z, rr.uniform(-w/2, w/2), rr.uniform(-3.6, 4.4)), radius=rr.uniform(0.02, 0.06), color=FROST).set_opacity(rr.uniform(0.4, 1)) for _ in range(n)])
def snowflake(r=0.4, color=FROST, sw=5):
    g = VGroup()
    for k in range(6):
        a = k*PI/3; d = np.array([math.cos(a), math.sin(a), 0]); g.add(Line(ORIGIN, d*r, color=color, stroke_width=sw))
        for sg in (1, -1):
            b = np.array([math.cos(a + sg*PI/4), math.sin(a + sg*PI/4), 0]); g.add(Line(d*r*0.55, d*r*0.55 + b*r*0.3, color=color, stroke_width=sw*0.8))
    return g
def flow(sc, pts, n=9, c0=ICE, c1=WARM, rt=2.0, r=0.09, keep=False):
    """поток частичек воздуха по пути; цвет плавно меняется (холодный → тёплый)"""
    path = VMobject().set_points_smoothly([np.array(p, dtype=float) for p in pts])
    dots = VGroup(*[Dot(np.array(pts[0], dtype=float), radius=r, color=c0) for _ in range(n)]); sc.add(dots); s = 0.7
    def upd(m, a):
        for k, d in enumerate(m):
            u = a*(1 + s) - k*s/max(1, n - 1); uu = min(1.0, max(0.0, u))
            d.move_to(path.point_from_proportion(uu)); d.set_color(ccol(uu, c0, c1))
            d.set_opacity(1 if (0 < u < 1 or (keep and u >= 1)) else 0)
    sc.play(UpdateFromAlphaFunc(dots, upd), run_time=rt, rate_func=linear)
    return dots
def head_profile(color=CREAM):
    pts = [[-1.2, -1.9], [-1.35, -0.4], [-1.1, 0.9], [-0.4, 1.6], [0.5, 1.6], [1.05, 1.05], [1.2, 0.35], [1.75, -0.3],
           [1.25, -0.5], [1.3, -0.85], [1.1, -1.15], [1.0, -1.55], [0.3, -1.9], [-1.2, -1.9]]
    head = VMobject(fill_color=color, fill_opacity=1, stroke_color=OUTL, stroke_width=5).set_points_smoothly([np.array([x, y, 0.0]) for x, y in pts])
    eye = Dot([0.7, 0.55, 0], radius=0.09, color=OUTL)
    anc = VGroup(*[Dot([x, y, 0], radius=0.01).set_opacity(0) for x, y in ((1.45, -0.42), (1.25, -0.85), (0.4, -1.6), (1.72, -0.3))])  # ноздря, рот, горло, кончик носа
    return VGroup(head, eye, anc)
def hp(g, k): return g[2][k].get_center()
def item_icon(kind):
    if kind == "ice":
        return VGroup(RoundedRectangle(corner_radius=0.12, width=0.8, height=0.8, fill_color=ICE, fill_opacity=0.85, stroke_color=WHITE, stroke_width=3),
                      Line([-0.22, 0.12, 0], [0.05, 0.28, 0], color=WHITE, stroke_width=4)).rotate(0.3)
    if kind == "mint":
        leaf = Ellipse(width=1.0, height=0.5, fill_color="#3FBF6A", fill_opacity=1, stroke_color=OUTL, stroke_width=3)
        return VGroup(leaf, Line([-0.4, 0, 0], [0.4, 0, 0], color="#1F7A40", stroke_width=3)).rotate(0.5)
    return VGroup(ArcBetweenPoints(LEFT*0.5, RIGHT*0.5, angle=-1.0, color=BLOOD, stroke_width=22),
                  Line(RIGHT*0.5, RIGHT*0.65 + UP*0.22, color="#3FBF6A", stroke_width=8))

def tpl_frost(sc, z, w, text="", sub=None):
    sc.add(winter_bg(w + 0.1, z)); fl = snow(z, w); sc.add(fl)
    fk = VGroup(*[snowflake(0.35).move_to(P(z, a*w*0.4, b*2.6)) for a, b in ((-1, 1), (1, -1), (1, 1))]).set_opacity(0.5)
    t = fit(T(text, 84, WHITE), w*0.9).move_to(z + UP*(0.3 if sub else 0))
    sc.play(FadeIn(t, scale=1.2), FadeIn(fk), fl.animate.shift(DOWN*0.6), run_time=0.6)
    if sub: sc.play(FadeIn(fit(T(sub, 34, ICE, MEDIUM), w*0.9).next_to(t, DOWN, buff=0.35)), fl.animate.shift(DOWN*0.4), run_time=0.4)
    sc.play(fl.animate.shift(DOWN*1.2), Rotate(fk, 0.4), run_time=1.6, rate_func=linear)

def tpl_breath(sc, z, w, label=None, mode="in", fog=True, dry=False):
    hd = head_profile(); fit(hd, w*0.42, 4.6).move_to(z + LEFT*w*0.16 + DOWN*0.1)
    sc.play(FadeIn(hd, shift=RIGHT*0.3), run_time=0.4)
    out_pt = P(z, w*0.44, 0.1)
    if mode in ("in", "mouth"):
        src = hp(hd, 1 if mode == "mouth" else 0)
        flow(sc, [out_pt, (out_pt + src)/2 + UP*0.25, src, hp(hd, 2), hp(hd, 2) + DOWN*1.6], n=10, c0=ICE, c1=(CORAL if dry else WARM), rt=2.0)
        if dry:
            rr = random.Random(2); g = hp(hd, 2)
            drops = VGroup(*[Dot(g + np.array([rr.uniform(-0.3, 0.3), rr.uniform(-0.2, 0.6), 0]), radius=0.07, color="#5FB0FF") for _ in range(6)])
            sc.add(drops); sc.play(LaggedStart(*[d.animate.shift(RIGHT*1.3 + UP*0.7).set_opacity(0) for d in drops], lag_ratio=0.12), run_time=0.9)
    else:
        m0 = hp(hd, 1)
        flow(sc, [hp(hd, 2) + DOWN*1.2, hp(hd, 2), m0], n=7, c0=WARM, c1=WARM, rt=0.9)
        rr = random.Random(3)
        if fog:
            puffs = VGroup(*[Circle(radius=0.18, fill_color=FROST, fill_opacity=0.55, stroke_width=0).move_to(m0) for _ in range(10)]); sc.add(puffs)
            sc.play(LaggedStart(*[p.animate.move_to(m0 + RIGHT*(0.5 + 0.32*k) + UP*rr.uniform(-0.35, 0.55)).scale(1.8 + 0.25*k) for k, p in enumerate(puffs)], lag_ratio=0.06), run_time=1.3)
            sc.play(puffs.animate.shift(RIGHT*0.5 + UP*0.3).set_opacity(0), run_time=1.0)
        else:
            vap = VGroup(*[Dot(m0, radius=0.05, color=WARM).set_opacity(0.6) for _ in range(14)]); sc.add(vap)
            sc.play(LaggedStart(*[d.animate.move_to(m0 + RIGHT*rr.uniform(0.6, 2.4) + UP*rr.uniform(-0.8, 0.8)) for d in vap], lag_ratio=0.05), run_time=1.3)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.0, 38)), run_time=0.35)

def tpl_radiator(sc, z, w, label=None, blood=False, air=True):
    L = w*0.82; top, bot = 1.7, -1.7
    walls = VGroup(Line(P(z, -L/2, top), P(z, L/2, top), color=CREAM, stroke_width=8), Line(P(z, -L/2, bot), P(z, L/2, bot), color=CREAM, stroke_width=8))
    fins = VGroup(*[Ellipse(width=L*0.3, height=1.5, fill_color="#E58C8A", fill_opacity=1, stroke_color=OUTL, stroke_width=4)
                    .move_to(P(z, x*L, (top - 0.6) if up else (bot + 0.6))) for x, up in ((-0.27, True), (0.0, False), (0.27, True))])
    sc.play(Create(walls), run_time=0.4)
    sc.play(LaggedStart(*[GrowFromEdge(f, UP if f.get_y() > z[1] else DOWN) for f in fins], lag_ratio=0.15), run_time=0.7)
    if blood:
        ves = VGroup(*[ParametricFunction(lambda t, f=f, k=k: f.get_center() + np.array([t*f.width*0.36, 0.1*math.sin(t*9 + k) + (k - 1)*0.28, 0]),
                                          t_range=[-1, 1, 0.05], color=BLOOD, stroke_width=4) for f in fins for k in range(3)])
        sc.play(Create(ves), run_time=0.6)
    if air:
        flow(sc, [P(z, -L/2 - 0.2, 0.2), P(z, -0.27*L, -0.45), P(z, 0, 0.45), P(z, 0.27*L, -0.45), P(z, L/2 + 0.2, 0.1)], n=12, rt=2.2, r=0.1)
        sc.play(FadeIn(fit(T("COLD", 30, ICE), L*0.2).next_to(walls[0].get_start(), UP, buff=0.15)),
                FadeIn(fit(T("WARM", 30, WARM), L*0.2).next_to(walls[0].get_end(), UP, buff=0.15)), run_time=0.3)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.0, 38)), run_time=0.35)

def tpl_thermo(sc, z, w, a=-10, b=37, label=None):
    lo, hi = min(a, -20), max(b, 40)
    x = z + LEFT*min(w*0.2, 2.2)
    tube = RoundedRectangle(corner_radius=0.3, width=0.6, height=4.4, fill_color="#1B2A44", fill_opacity=1, stroke_color=WHITE, stroke_width=4).move_to(x + UP*0.3)
    bulb = Circle(radius=0.55, fill_color=ccol((a - lo)/(hi - lo)), fill_opacity=1, stroke_color=WHITE, stroke_width=4).move_to(tube.get_bottom() + DOWN*0.3)
    y0 = tube.get_bottom()[1] + 0.2; Hh = 4.0
    lvl = lambda v: max(0.1, Hh*(v - lo)/(hi - lo))
    tr = ValueTracker(a)
    fill = always_redraw(lambda: Rectangle(width=0.32, height=lvl(tr.get_value()), fill_color=ccol((tr.get_value() - lo)/(hi - lo)), fill_opacity=1,
                                           stroke_width=0).move_to([x[0], y0, 0], aligned_edge=DOWN))
    num = always_redraw(lambda: fit(T(f"{int(round(tr.get_value()))}°C", 84, ccol((tr.get_value() - lo)/(hi - lo))), w*0.5).move_to(z + RIGHT*min(w*0.18, 2.4) + UP*0.3))
    sc.play(FadeIn(tube), FadeIn(bulb), run_time=0.35); sc.add(fill, num)
    sc.play(tr.animate.set_value(b), bulb.animate.set_fill(ccol((b - lo)/(hi - lo))), run_time=1.8, rate_func=smooth)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.0, 38)), run_time=0.35)

def tpl_water(sc, z, w, label=None, only=None):
    show = [k for k in (0, 1) if only is None or (only == "cold" and k == 0) or (only == "warm" and k == 1)]
    s = min(1.0, w/9.0); side = 2.6*s
    for k in show:
        col = ICE if k == 0 else WARM
        cx = z + (RIGHT*(-1 if k == 0 else 1)*w*0.22 if len(show) == 2 else ORIGIN) + DOWN*0.2
        box = Square(side_length=side, fill_color=col, fill_opacity=0.12, stroke_color=col, stroke_width=5).move_to(cx)
        title = fit(T("-10°C AIR" if k == 0 else "37°C AIR", 34, col), w*0.42).next_to(box, UP, buff=0.25)
        n = 2 if k == 0 else 26; rr = random.Random(k + 3)
        drops = VGroup(*[Dot(cx + np.array([rr.uniform(-side*0.4, side*0.4), rr.uniform(-side*0.4, side*0.4), 0]), radius=0.09*s + 0.02, color="#5FB0FF") for _ in range(n)])
        grams = fit(T(("~2" if k == 0 else "~44") + " GRAMS OF WATER", 28, WHITE, MEDIUM), w*0.42).next_to(box, DOWN, buff=0.25)
        sc.play(FadeIn(box), FadeIn(title), run_time=0.35)
        sc.play(LaggedStart(*[FadeIn(d, scale=2) for d in drops], lag_ratio=0.03), run_time=0.8 if n > 5 else 0.4)
        sc.play(FadeIn(grams), run_time=0.25)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.15, 36)), run_time=0.35)

def tpl_sensor(sc, z, w, label=None, item="ice", word="COLD!", pain=False):
    L = w*0.9; gx = z[0] - L*0.22; gy = z[1] - 0.9
    mem = Line([z[0] - L/2, gy, 0], [z[0] + L*0.04, gy, 0], color=AIRP, stroke_width=12)
    def gate(x, col):
        return VGroup(*[RoundedRectangle(corner_radius=0.08, width=0.28, height=0.75, fill_color=col, fill_opacity=1, stroke_width=0).move_to([x + sg*0.16, gy, 0]) for sg in (-1, 1)])
    g1 = gate(gx, TEAL); g2 = gate(gx + L*0.16, CORAL) if pain else VGroup()
    br = brain_side(0.8); fit(br, L*0.32, 2.2).move_to(z + RIGHT*L*0.32 + UP*0.7)
    npts = [np.array([gx, gy - 0.45, 0]), np.array([gx + L*0.15, gy - 1.3, 0]), np.array([z[0] + L*0.14, z[1] - 0.5, 0]), br.get_center() + LEFT*0.5 + DOWN*0.3]
    nerve = VMobject(stroke_color=YEL, stroke_width=5, stroke_opacity=0.6).set_points_smoothly(npts)
    sc.play(Create(mem), FadeIn(g1), FadeIn(g2), FadeIn(br), Create(nerve), run_time=0.6)
    if item:
        ic = item_icon(item).move_to(P(z, gx - z[0], 2.2)); sc.play(FadeIn(ic, shift=DOWN*0.4), run_time=0.35)
        sc.play(ic.animate.move_to([gx + (L*0.08 if pain else 0), gy + 0.9, 0]), run_time=0.45)
        opens = [g1[0].animate.shift(LEFT*0.18), g1[1].animate.shift(RIGHT*0.18)]
        if pain: opens += [g2[0].animate.shift(LEFT*0.18), g2[1].animate.shift(RIGHT*0.18)]
        sc.play(*opens, run_time=0.3)
        flow(sc, npts, n=5, c0=YEL, c1=(CORAL if pain else YEL), rt=0.9, r=0.11)
        if word:
            wd = fit(T(word, 60, CORAL if (pain or item == "chili") else ICE), L*0.4).next_to(br, DOWN, buff=0.3)
            sc.play(FadeIn(wd, scale=1.5), Indicate(br, scale_factor=1.08), run_time=0.45)
    else:
        sc.play(Indicate(g1, color=YEL, scale_factor=1.3), run_time=0.8)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.0, 38)), run_time=0.35)

def tpl_lungs(sc, z, w, label=None, dry=False):
    s = min(1.0, w/8.0)
    tr = Line(P(z, 0, 2.3*s), P(z, 0, 0.6*s), color=AIRP, stroke_width=22)
    lobes = VGroup(*[Ellipse(width=2.2*s, height=3.4*s, fill_color="#E58C8A", fill_opacity=0.9, stroke_color=OUTL, stroke_width=5).rotate(sg*0.12)
                     .move_to(P(z, sg*1.35*s, -0.9*s)) for sg in (-1, 1)])
    brs = VGroup(*[Line(P(z, 0, 0.6*s), P(z, sg*1.2*s, -0.6*s), color=AIRP, stroke_width=12) for sg in (-1, 1)])
    sc.play(FadeIn(lobes, scale=0.9), Create(tr), Create(brs), run_time=0.6)
    for sg in (-1, 1):
        flow(sc, [P(z, 0, 3.4*s), P(z, 0, 0.6*s), P(z, sg*1.3*s, -1.1*s)], n=8, c0=ICE, c1=(CORAL if dry else WARM), rt=1.1)
    if dry:
        rr = random.Random(5)
        drops = VGroup(*[Dot(P(z, rr.uniform(-1.8, 1.8)*s, rr.uniform(-1.6, 0.2)*s), radius=0.07, color="#5FB0FF") for _ in range(9)]); sc.add(drops)
        sc.play(LaggedStart(*[d.animate.shift(UP*rr.uniform(1.5, 2.6)).set_opacity(0) for d in drops], lag_ratio=0.08), run_time=1.0)
    else:
        sc.play(FadeIn(fit(T("37°C", 50, WARM), w*0.3).move_to(P(z, 0, -3.0*s)), scale=1.4), run_time=0.35)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.1, 38)), run_time=0.35)

def tree_lines(p, ang, ln, depth, sw, out):
    q = p + np.array([math.cos(ang), math.sin(ang), 0])*ln
    out.add(Line(p, q, color=AIRP, stroke_width=sw))
    if depth > 0:
        for d in (-0.5, 0.5): tree_lines(q, ang + d, ln*0.68, depth - 1, sw*0.68, out)
def tpl_airway(sc, z, w, label=None, narrow=False):
    s = min(1.0, w/8.0); g = VGroup(); tree_lines(P(z, 0, 2.4*s), -PI/2, 1.5*s, 4, 26*s, g)
    sc.play(LaggedStart(*[Create(l) for l in g], lag_ratio=0.03), run_time=1.0)
    flow(sc, [P(z, 0, 3.4*s), P(z, 0, 2.4*s), P(z, 0, 0.9*s), P(z, -0.5*s, -0.3*s)], n=7, rt=1.0)
    if narrow:
        sc.play(*[l.animate.set_stroke(width=max(1.5, l.get_stroke_width()*0.35), color=CORAL) for l in g], run_time=0.9)
        sc.play(Indicate(g, color=CORAL, scale_factor=1.04), run_time=0.6)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.1, 38)), run_time=0.35)

def tpl_drip(sc, z, w, label=None, stage=None):
    s = min(1.0, w/8.0)
    pts = [(-3.2, 2.6), (-1.2, 1.9), (0.6, 0.4), (1.6, -0.9), (1.2, -1.4), (0.2, -1.2), (-0.6, -1.5), (-3.2, -1.5), (-3.2, 2.6)]
    nose = VMobject(fill_color=CREAM, fill_opacity=1, stroke_color=OUTL, stroke_width=6).set_points_smoothly([P(z, x*s, y*s) for x, y in pts])
    tip = P(z, 1.45*s, -1.25*s); nostril = P(z, 0.3*s, -1.3*s)
    fk = VGroup(*[snowflake(0.22).move_to(P(z, (2.4 + k*0.6)*s, (1.6 - k*0.9)*s)) for k in range(3)])
    sc.play(FadeIn(nose, shift=RIGHT*0.3), FadeIn(fk), run_time=0.45)
    sc.play(Create(Circle(radius=0.35*s, color=ICE, stroke_width=5).move_to(tip)), run_time=0.3)
    flow(sc, [nostril + LEFT*0.7*s + UP*0.25*s, nostril, tip + DOWN*0.15*s], n=8, c0=WARM, c1=ICE, rt=1.0)
    if stage != "tip":
        drop = Circle(radius=0.05, fill_color="#5FB0FF", fill_opacity=1, stroke_color=WHITE, stroke_width=2).move_to(tip + DOWN*0.2*s)
        sc.play(GrowFromCenter(drop), run_time=0.15)
        sc.play(drop.animate.scale(4).shift(DOWN*0.1*s), run_time=0.6)
        sc.play(drop.animate.shift(DOWN*2.2*s).stretch(1.3, 1), run_time=0.5, rate_func=rush_into)
        sc.play(FadeOut(drop), run_time=0.15)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.0, 38)), run_time=0.35)

def tpl_condense(sc, z, w, label=None, stage="vapor"):
    rr = random.Random(9); n = 42
    vap = VGroup(*[Dot(P(z, rr.uniform(-w*0.4, w*0.4), rr.uniform(-2.0, 2.0)), radius=0.05, color=WARM).set_opacity(0.55) for _ in range(n)])
    sc.play(FadeIn(vap), run_time=0.3)
    sc.play(*[d.animate.shift(np.array([rr.uniform(-0.5, 0.5), rr.uniform(-0.5, 0.5), 0])) for d in vap], run_time=0.8)
    if stage in ("drops", "cloud"):
        k_ = min(1.0, w/9.0)
        if stage == "cloud": cs = [P(z, x*k_, y) for x, y in ((-1.6, -0.2), (-0.7, 0.4), (0.3, 0.6), (1.2, 0.3), (1.9, -0.2), (0.2, -0.4), (-0.9, -0.5))]
        else: cs = [P(z, rr.uniform(-w*0.3, w*0.3), rr.uniform(-1.4, 1.4)) for _ in range(7)]
        sc.play(*[d.animate.move_to(cs[k % 7]).set_color(FROST).set_opacity(0.9) for k, d in enumerate(vap)], run_time=1.0)
        if stage == "cloud": end = VGroup(*[Circle(radius=0.75*k_, fill_color=FROST, fill_opacity=0.95, stroke_width=0).move_to(c) for c in cs])
        else: end = VGroup(*[Circle(radius=0.22, fill_color="#5FB0FF", fill_opacity=0.9, stroke_color=WHITE, stroke_width=2).move_to(c) for c in cs])
        sc.play(FadeIn(end, scale=0.4), FadeOut(vap), run_time=0.6)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.0, 38)), run_time=0.35)

def tpl_noses(sc, z, w, label=None, compare=False):
    s = min(1.0, w/9.0)
    def nose_bottom(wide):
        base = Ellipse(width=2.6*s, height=1.5*s, fill_color=CREAM, fill_opacity=1, stroke_color=OUTL, stroke_width=5)
        holes = VGroup(*[Ellipse(width=(0.75 if wide else 0.36)*s, height=(0.42 if wide else 0.58)*s, fill_color=OUTL, fill_opacity=1, stroke_width=0)
                         .move_to(RIGHT*sg*0.55*s + DOWN*0.15*s) for sg in (-1, 1)])
        return VGroup(base, holes)
    a, b = nose_bottom(True).move_to(z + LEFT*w*0.22), nose_bottom(False).move_to(z + RIGHT*w*0.22)
    sc.play(FadeIn(a, shift=UP*0.3), FadeIn(b, shift=UP*0.3), run_time=0.5)
    if compare:
        sc.play(FadeIn(fit(T("WARM · HUMID", 32, WARM), w*0.42).next_to(a, DOWN, buff=0.4)), FadeIn(fit(T("COLD · DRY", 32, ICE), w*0.42).next_to(b, DOWN, buff=0.4)),
                FadeIn(sun(0.32, WARM).next_to(a, UP, buff=0.45)), FadeIn(snowflake(0.4).next_to(b, UP, buff=0.45)), run_time=0.5)
        sc.play(Indicate(b[1], color=ICE, scale_factor=1.3), run_time=0.7)
    else:
        sc.play(a.animate.stretch(1.12, 0), b.animate.stretch(0.9, 0), run_time=0.8)
        sc.play(a.animate.stretch(1/1.12, 0), b.animate.stretch(1/0.9, 0), run_time=0.6)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.0, 38)), run_time=0.35)

def tpl_scarf(sc, z, w, label=None, mode="both"):
    hd = head_profile(); fit(hd, w*0.42, 4.6).move_to(z + LEFT*w*0.16 + DOWN*0.1)
    sc.play(FadeIn(hd), run_time=0.35)
    m0, n0, g0 = hp(hd, 1), hp(hd, 0), hp(hd, 2)
    sf_ = RoundedRectangle(corner_radius=0.2, width=1.0, height=1.3, fill_color=TEAL, fill_opacity=1, stroke_color=OUTL, stroke_width=4).move_to((m0 + n0)/2 + RIGHT*0.4 + DOWN*0.25)
    stripes = VGroup(*[Line(sf_.get_left() + UP*k*0.33 + RIGHT*0.05, sf_.get_right() + UP*k*0.33 + LEFT*0.05, color=CREAM, stroke_width=4) for k in (-1, 0, 1)])
    sc.play(FadeIn(sf_, shift=UP*0.3), FadeIn(stripes), run_time=0.4)
    if mode in ("out", "both"):
        flow(sc, [g0 + DOWN*1.0, g0, m0, sf_.get_center()], n=7, c0=WARM, c1=WARM, rt=1.0, keep=True)
        sc.play(sf_.animate.set_fill(ccol(0.45, TEAL, WARM)), run_time=0.4)
    if mode in ("in", "both"):
        flow(sc, [P(z, w*0.45, 0.1), sf_.get_center() + RIGHT*0.2, n0, g0, g0 + DOWN*1.2], n=9, c0=ICE, c1=WARM, rt=1.6)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.0, 38)), run_time=0.35)

def tpl_vessels(sc, z, w, label=None, mode="wave"):
    L = w*0.85
    skin = Rectangle(width=L, height=3.6, fill_color="#F2C9B0", fill_opacity=1, stroke_color=OUTL, stroke_width=4).move_to(z + DOWN*0.2)
    tubes = VGroup(*[RoundedRectangle(corner_radius=0.15, width=L*0.9, height=0.42, fill_color=BLOOD, fill_opacity=1, stroke_width=0)
                     .move_to(z + UP*(0.8 - k*1.0)) for k in range(3)])
    fk = snowflake(0.4).move_to(P(z, -L/2 + 0.5, 2.3))
    sc.play(FadeIn(skin), FadeIn(fk), LaggedStart(*[GrowFromEdge(t, LEFT) for t in tubes], lag_ratio=0.15), run_time=0.7)
    def close_(): sc.play(*[t.animate.stretch(0.25, 1) for t in tubes], skin.animate.set_fill("#E9E4DF"), run_time=0.7)
    def open_(k=4.0): sc.play(*[t.animate.stretch(k, 1) for t in tubes], skin.animate.set_fill("#F3A08F"), run_time=0.7)
    if mode == "close": close_()
    elif mode == "open": open_(1.6)
    else:
        close_(); open_(); close_(); open_()
    if label: sc.play(FadeIn(label_at(z, w, label, 3.0, 38)), run_time=0.35)

def tpl_tooth(sc, z, w, label=None, cold=True, tubes=True):
    s = min(1.0, w/8.0)*1.1
    out_pts = [(-1.3, 1.6), (-0.6, 1.9), (0, 1.7), (0.6, 1.9), (1.3, 1.6), (1.4, 0.6), (1.1, -0.4), (0.9, -2.2), (0.5, -2.4), (0.25, -0.9),
               (-0.25, -0.9), (-0.5, -2.4), (-0.9, -2.2), (-1.1, -0.4), (-1.4, 0.6), (-1.3, 1.6)]
    pulp_pts = [(-0.6, 0.9), (0, 1.05), (0.6, 0.9), (0.55, -0.2), (0.6, -2.0), (0.45, -2.0), (0.2, -0.6), (-0.2, -0.6), (-0.45, -2.0), (-0.6, -2.0), (-0.55, -0.2), (-0.6, 0.9)]
    tooth = VMobject(fill_color="#FFF6E3", fill_opacity=1, stroke_color=OUTL, stroke_width=5).set_points_smoothly([P(z, x*s, y*s) for x, y in out_pts])
    pulp = VMobject(fill_color="#F3A6A0", fill_opacity=1, stroke_color=CORAL, stroke_width=3).set_points_smoothly([P(z, x*s, y*s) for x, y in pulp_pts])
    nerve = VMobject(stroke_color=YEL, stroke_width=5).set_points_smoothly([P(z, 0, 0.8*s), P(z, -0.05*s, -0.3*s), P(z, -0.5*s, -2.3*s), P(z, -0.7*s, -3.2*s)])
    sc.play(FadeIn(tooth, scale=0.9), run_time=0.4); sc.play(FadeIn(pulp), Create(nerve), run_time=0.5)
    tb = VGroup(*[Line(P(z, x*0.55*s, 0.95*s), P(z, x*1.15*s, 1.6*s), color="#C9A46A", stroke_width=3) for x in np.linspace(-0.95, 0.95, 9)])
    if tubes or cold: sc.play(LaggedStart(*[Create(l) for l in tb], lag_ratio=0.08), run_time=0.6)
    if cold:
        ic = VGroup(*[Dot(P(z, rr_x*s, 3.0*s), radius=0.09, color=ICE) for rr_x in (-0.8, -0.3, 0.2, 0.7)])
        sc.play(FadeIn(ic), run_time=0.2); sc.play(ic.animate.shift(DOWN*1.2*s), run_time=0.45)
        sc.play(tb.animate.set_color(ICE), run_time=0.3)
        flow(sc, [P(z, 0, 0.8*s), P(z, -0.05*s, -0.3*s), P(z, -0.5*s, -2.3*s), P(z, -0.7*s, -3.2*s)], n=5, c0=YEL, c1=CORAL, rt=0.8, r=0.1)
        sc.play(FadeIn(fit(T("ZAP!", 70, CORAL), w*0.3).move_to(P(z, w*0.3, 0.6)), scale=1.6), Wiggle(tooth), run_time=0.6)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.1, 36)), run_time=0.35)

# ======================= ШАБЛОНЫ ВЫПУСКА 5 (время) — тёплая «вечерняя» гамма =======================
AMBER, DUSK, SAND, MUTE = "#F2B35A", "#4A3B63", "#E8C38A", "#8C84A0"
def tpl_lifebar(sc, z, w, label=None, ages=(5,)):
    L = w*0.82; hgt = 0.6
    for r, age in enumerate(ages):
        y = (0.9 - r*2.0) if len(ages) > 1 else 0.0
        segs = VGroup(*[Rectangle(width=L/age*0.9, height=hgt, fill_color=(DUSK if k < age - 1 else AMBER), fill_opacity=1, stroke_width=0)
                        .move_to(P(z, -L/2 + (k + 0.5)*L/age, y)) for k in range(age)])
        sc.play(LaggedStart(*[FadeIn(s_) for s_ in segs], lag_ratio=min(0.08, 1.5/age)), run_time=0.8)
        tx = fit(T(f"AGE {age}:  1 YEAR = {round(100/age)}%", 40, AMBER), L).next_to(segs, UP, buff=0.25)
        sc.play(FadeIn(tx), Indicate(segs[-1], color=YEL, scale_factor=1.35), run_time=0.5)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.1, 38)), run_time=0.35)

def tpl_clock(sc, z, w, label=None, speed=1.0):
    R = min(2.2, w*0.3)
    face = Circle(radius=R, fill_color=CREAM, fill_opacity=1, stroke_color=OUTL, stroke_width=8).move_to(z)
    ticks = VGroup(*[Line(z + R*0.84*np.array([math.cos(k*PI/6), math.sin(k*PI/6), 0]), z + R*0.96*np.array([math.cos(k*PI/6), math.sin(k*PI/6), 0]),
                          color=OUTL, stroke_width=6 if k % 3 == 0 else 3) for k in range(12)])
    hh = Line(z, z + UP*R*0.5, color=OUTL, stroke_width=11); mh = Line(z, z + UP*R*0.8, color=CORAL, stroke_width=7)
    pin = Dot(z, radius=0.1, color=OUTL)
    sc.play(FadeIn(face, scale=0.9), Create(ticks), FadeIn(hh), FadeIn(mh), FadeIn(pin), run_time=0.5)
    sc.play(Rotate(mh, -TAU*speed*2, about_point=z), Rotate(hh, -TAU*speed/6, about_point=z), run_time=2.2, rate_func=linear)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.0, 38)), run_time=0.35)

def tpl_calendar(sc, z, w, label=None, upto=11):
    s = min(1.0, w/7.0)
    names = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
    pad = RoundedRectangle(corner_radius=0.15, width=2.8*s, height=3.1*s, fill_color=CREAM, fill_opacity=1, stroke_color=OUTL, stroke_width=6).move_to(z + DOWN*0.2)
    top = Rectangle(width=2.8*s, height=0.6*s, fill_color=CORAL, fill_opacity=1, stroke_width=0).move_to(pad.get_top() + DOWN*0.3*s)
    pages = []
    for k in range(upto, -1, -1):
        pg = VGroup(Rectangle(width=2.6*s, height=2.3*s, fill_color="#FFF6E3", fill_opacity=1, stroke_color=OUTL, stroke_width=3),
                    T(names[k], 70, OUTL).scale(s)).move_to(pad.get_center() + DOWN*0.25*s)
        pages.append(pg)
    sc.play(FadeIn(pad), FadeIn(top), run_time=0.3); sc.add(*pages)
    rr = random.Random(7); fly = pages[::-1][:-1]                 # улетают все, кроме последнего месяца
    sc.play(LaggedStart(*[p.animate.shift(UP*rr.uniform(2.5, 3.5) + RIGHT*rr.uniform(-2.5, 2.5)).rotate(rr.uniform(-1, 1)).set_opacity(0) for p in fly], lag_ratio=0.12), run_time=2.0)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.0, 38)), run_time=0.35)

def tpl_hourglass(sc, z, w, label=None):
    s = min(1.0, w/8.0)
    glass = VGroup(Polygon(P(z, -1.2*s, 2.0*s), P(z, 1.2*s, 2.0*s), P(z, 0.12*s, 0.05*s), P(z, -0.12*s, 0.05*s)),
                   Polygon(P(z, -0.12*s, -0.05*s), P(z, 0.12*s, -0.05*s), P(z, 1.2*s, -2.0*s), P(z, -1.2*s, -2.0*s))).set_stroke(CREAM, 5).set_fill(opacity=0)
    caps = VGroup(*[RoundedRectangle(corner_radius=0.08, width=3.0*s, height=0.3*s, fill_color="#8A5A3B", fill_opacity=1, stroke_width=0).move_to(P(z, 0, y*s)) for y in (2.15, -2.15)])
    sandT = Polygon(P(z, -0.95*s, 1.6*s), P(z, 0.95*s, 1.6*s), P(z, 0, 0.15*s), fill_color=SAND, fill_opacity=1, stroke_width=0)
    base = P(z, 0, -1.95*s)
    sandB = Polygon(P(z, -1.0*s, -1.95*s), P(z, 1.0*s, -1.95*s), P(z, 0, -1.0*s), fill_color=SAND, fill_opacity=1, stroke_width=0).scale(0.05, about_point=base)
    stream = Line(P(z, 0, 0.1*s), base, color=SAND, stroke_width=4)
    sc.play(Create(glass), FadeIn(caps), FadeIn(sandT), run_time=0.5); sc.add(sandB, stream)
    sc.play(sandT.animate.scale(0.35, about_point=P(z, 0, 0.15*s)), sandB.animate.scale(12, about_point=base), run_time=2.0, rate_func=linear)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.0, 38)), run_time=0.35)

def tpl_frames(sc, z, w, label=None, mode="new"):
    n = 5; fw = min(1.5, w*0.85/n - 0.15); gap = fw + 0.15; y0 = 0.3
    strip = Rectangle(width=gap*n + 0.3, height=fw*0.75 + 0.8, fill_color="#1B1426", fill_opacity=1, stroke_width=0).move_to(P(z, 0, y0))
    holes = VGroup(*[Square(0.12, fill_color=CREAM, fill_opacity=0.7, stroke_width=0).move_to(P(z, -gap*n/2 + 0.25 + k*0.4, y0 + sg*(fw*0.375 + 0.25)))
                     for k in range(int((gap*n - 0.2)/0.4)) for sg in (-1, 1)])
    cols = [YEL, TEAL, CORAL, PURP, "#7CC4FF"]; frames = VGroup()
    for k in range(n):
        fr = RoundedRectangle(corner_radius=0.08, width=fw, height=fw*0.75, fill_color=("#3A3346" if mode == "routine" else "#2A2238"), fill_opacity=1,
                              stroke_color=CREAM, stroke_width=2).move_to(P(z, -gap*(n - 1)/2 + k*gap, y0))
        if mode == "routine": ic = Square(fw*0.3, fill_color=MUTE, fill_opacity=1, stroke_width=0)
        else: ic = [Circle(radius=fw*0.18), Star(n=5, outer_radius=fw*0.22), Triangle().scale(fw*0.2), Square(fw*0.32), RegularPolygon(n=6).scale(fw*0.2)][k]
        ic.set_fill(MUTE if mode == "routine" else cols[k], 1).set_stroke(width=0).move_to(fr)
        frames.add(VGroup(fr, ic))
    sc.play(FadeIn(strip), FadeIn(holes), run_time=0.3)
    sc.play(LaggedStart(*[FadeIn(f, shift=LEFT*0.3) for f in frames], lag_ratio=0.15), run_time=1.0)
    if mode == "routine":
        sc.play(*[f.animate.move_to(frames[0].get_center()).set_opacity(0.25) for f in frames[1:]], run_time=0.8)
        tag = fit(T("SAME AS BEFORE  →  SAVED: ALMOST NOTHING", 30, MUTE, MEDIUM), w*0.9)
    else:
        sc.play(*[Indicate(f[1], scale_factor=1.3) for f in frames], run_time=0.6)
        tag = fit(T("ALL NEW  →  SAVED IN DETAIL", 30, AMBER, MEDIUM), w*0.9)
    sc.play(FadeIn(tag.next_to(strip, DOWN, buff=0.35)), run_time=0.3)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.1, 38)), run_time=0.35)

def tpl_memdots(sc, z, w, label=None, mode="dense"):
    L = w*0.85; rr = random.Random(11)
    line = Line(P(z, -L/2, -0.6), P(z, L/2, -0.6), color=CREAM, stroke_width=5)
    sc.play(Create(line), run_time=0.4)
    def dots(x0, x1, n, col):
        return VGroup(*[Dot(P(z, rr.uniform(x0, x1), -0.6 + rr.uniform(0.3, 2.0)), radius=rr.uniform(0.06, 0.13), color=col) for _ in range(n)])
    if mode == "both": groups = [(dots(-L/2, -0.05*L, 34, AMBER), "AGE 7", -L/4), (dots(0.05*L, L/2, 5, MUTE), "AGE 40", L/4)]
    elif mode == "dense": groups = [(dots(-L/2, L/2, 46, AMBER), "A MONTH FULL OF NEW THINGS", 0)]
    else: groups = [(dots(-L/2, L/2, 5, MUTE), "A MONTH OF ROUTINE", 0)]
    for g, t, x in groups:
        sc.play(LaggedStart(*[GrowFromCenter(d) for d in g], lag_ratio=min(0.06, 1.2/len(g))), run_time=1.0)
        sc.play(FadeIn(fit(T(t, 32, CREAM, MEDIUM), w*(0.42 if mode == "both" else 0.9)).move_to(P(z, x, -1.3))), run_time=0.3)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.0, 38)), run_time=0.35)

def tpl_fall(sc, z, w, label=None):
    s = min(1.0, w/8.0)
    tower = Rectangle(width=1.2*s, height=6.0*s, fill_color="#3A3346", fill_opacity=1, stroke_color=CREAM, stroke_width=3).move_to(P(z, 1.6*s, -0.3*s))
    net = ParametricFunction(lambda t: P(z, t, -3.1*s + 0.12*math.sin(t*6)), t_range=[-1.8*s, 0.6*s, 0.05], color=TEAL, stroke_width=6)
    man = VGroup(Circle(radius=0.18).move_to(UP*0.45), Line(UP*0.27, DOWN*0.3), Line(DOWN*0.3, DOWN*0.75 + LEFT*0.2), Line(DOWN*0.3, DOWN*0.75 + RIGHT*0.2),
                 Line(UP*0.1, UP*0.35 + LEFT*0.35), Line(UP*0.1, UP*0.35 + RIGHT*0.35)).set_stroke(CREAM, 5).scale(s).rotate(PI/2).move_to(P(z, 0.6*s, 2.5*s))
    m31 = fit(T("31 m", 44, AMBER), 1.6).next_to(tower, RIGHT, buff=0.2) if w > 7 else fit(T("31 m", 44, AMBER), 1.2).move_to(tower)
    sc.play(FadeIn(tower), Create(net), FadeIn(man), FadeIn(m31), run_time=0.5)
    sc.play(man.animate.move_to(P(z, -0.6*s, -2.8*s)).rotate(-PI/3), run_time=1.6, rate_func=rush_into)
    sc.play(Wiggle(net), run_time=0.4)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.1, 38)), run_time=0.35)

def tpl_flash(sc, z, w, label=None):
    s = min(1.0, w/8.0)
    band = RoundedRectangle(corner_radius=0.3*s, width=5.0*s, height=1.1*s, fill_color="#3A3346", fill_opacity=1, stroke_width=0).move_to(z)
    scr = RoundedRectangle(corner_radius=0.15*s, width=2.0*s, height=1.6*s, fill_color="#0B0B12", fill_opacity=1, stroke_color=CREAM, stroke_width=4).move_to(z)
    tr = ValueTracker(0)
    num = always_redraw(lambda: T(str(int(tr.get_value()*37) % 10), 80, YEL if int(tr.get_value()*37) % 2 else WHITE).scale(s).move_to(z))
    sc.play(FadeIn(band), FadeIn(scr), run_time=0.35); sc.add(num)
    sc.play(tr.animate.set_value(10), run_time=2.2, rate_func=linear)
    if label: sc.play(FadeIn(label_at(z, w, label, 3.0, 38)), run_time=0.35)

# ---------- шаблоны графики для эп.6 (2D-анимации, чередуются с 3D и реальными видео) ----------
NIGHTBG = "#1E3127"
def cat_icon(s=1.0, color=CREAM):
    head = Circle(radius=0.36, fill_color=color, fill_opacity=1, stroke_width=0)
    ears = VGroup(*[Triangle(fill_color=color, fill_opacity=1, stroke_width=0).scale(0.16).move_to([dx, 0.33, 0]) for dx in (-0.22, 0.22)])
    eyes = VGroup(*[Dot([dx, 0.05, 0], radius=0.045, color=OUTL) for dx in (-0.13, 0.13)])
    return VGroup(ears, head, eyes).scale(s)
def thing_icon(k, s=1.0):
    k %= 3
    if k == 0: return Square(side_length=0.6, fill_color=TEAL, fill_opacity=1, stroke_width=0).rotate(0.3).scale(s)
    if k == 1: return VGroup(Rectangle(width=0.14, height=0.3, fill_color="#8A5A3C", fill_opacity=1, stroke_width=0).move_to(DOWN*0.25),
                             Triangle(fill_color="#5FAE5A", fill_opacity=1, stroke_width=0).scale(0.38).move_to(UP*0.12)).scale(s)
    return VGroup(RoundedRectangle(corner_radius=0.1, width=0.8, height=0.3, fill_color=CORAL, fill_opacity=1, stroke_width=0),
                  *[Circle(radius=0.09, fill_color=OUTL, fill_opacity=1, stroke_width=0).move_to([dx, -0.17, 0]) for dx in (-0.22, 0.22)]).scale(s)
def bot_icon(color, s=1.0):
    head = RoundedRectangle(corner_radius=0.2, width=1.2, height=1.0, fill_color=color, fill_opacity=1, stroke_color=OUTL, stroke_width=4)
    eyes = VGroup(*[Circle(radius=0.12, fill_color=OUTL, fill_opacity=1, stroke_width=0).move_to([dx, 0.08, 0]) for dx in (-0.25, 0.25)])
    ant = VGroup(Line([0, 0.5, 0], [0, 0.8, 0], color=OUTL, stroke_width=4), Dot([0, 0.85, 0], radius=0.08, color=YEL))
    return VGroup(head, eyes, ant).scale(s)
def lab6(sc, z, w, label):
    if label: sc.play(FadeIn(label_at(z, w, label, 2.45, 36), shift=DOWN*0.15), run_time=0.3)
def pulse(m, k=1.18):
    return m.animate(rate_func=there_and_back).scale(k)

def tpl_loop(sc, z, w, label=None, items=("TRY", "RESULT", "REWARD"), laps=2):
    lab6(sc, z, w, label)
    R = min(1.75, w*0.24); c = z + DOWN*0.25; cols = [TEAL, YEL, CORAL]
    pts = [c + R*np.array([math.cos(PI/2 - k*TAU/3), math.sin(PI/2 - k*TAU/3), 0]) for k in range(3)]
    nodes = VGroup(*[VGroup(Circle(radius=0.66, fill_color=cols[k], fill_opacity=1, stroke_color=OUTL, stroke_width=5),
                            fit(T(items[k], 24, OUTL), 1.1)).move_to(pts[k]) for k in range(3)])
    arcs = VGroup()
    for k in range(3):
        a, b = pts[k], pts[(k + 1) % 3]; d = b - a
        arcs.add(ArcBetweenPoints(a + d*0.27, b - d*0.27, angle=-PI/3, color=CREAM, stroke_width=6).add_tip(tip_length=0.22))
    tr = ValueTracker(0)
    cnt = always_redraw(lambda: T("×" + fmt(tr.get_value()), 40, WHITE).move_to(c))
    sc.play(LaggedStart(*[FadeIn(n, scale=0.5) for n in nodes], lag_ratio=0.2), run_time=0.6)
    sc.play(LaggedStart(*[Create(a) for a in arcs], lag_ratio=0.2), run_time=0.5); sc.add(cnt)
    dot = Dot(pts[0], radius=0.13, color=WHITE); sc.add(dot)
    for lap in range(laps):
        for k in range(3):
            sc.play(Rotate(dot, -TAU/3, about_point=c), pulse(nodes[(k + 1) % 3]), run_time=0.32)
        sc.play(tr.animate.set_value(10**(lap*2) if lap else 1), run_time=0.2)
    if laps > 1: sc.play(tr.animate.set_value(1000000), run_time=0.9, rate_func=rate_functions.ease_in_expo)

def tpl_chance(sc, z, w, label=None, steps=4, what="SIT", start=0.08, end=0.6):
    lab6(sc, z, w, label)
    base = z + DOWN*2.0; bw = min(1.6, w*0.24); hmax = 3.5
    frame = Rectangle(width=bw, height=hmax, stroke_color=CREAM, stroke_width=4).move_to(base, aligned_edge=DOWN)
    cap = fit(T(f"CHANCE TO {what}", 26, CREAM, MEDIUM), w*0.9).next_to(frame, DOWN, buff=0.2)
    tr = ValueTracker(start)
    bar = always_redraw(lambda: Rectangle(width=bw - 0.14, height=max(0.02, (hmax - 0.14)*tr.get_value()), fill_color=TEAL, fill_opacity=1,
                                          stroke_width=0).move_to(base + UP*0.07, aligned_edge=DOWN))
    pct = always_redraw(lambda: T(f"{int(round(tr.get_value()*100))}%", 46, YEL).next_to(frame, LEFT, buff=0.3))
    sc.play(Create(frame), FadeIn(cap), run_time=0.4); sc.add(bar, pct)
    for k in range(steps):
        v = start + (end - start)*(k + 1)/steps
        t_ = star_shape(0.26).move_to(frame.get_right() + RIGHT*min(1.3, w*0.2) + UP*1.6)
        sc.play(FadeIn(t_, scale=1.6), run_time=0.18)
        sc.play(t_.animate.move_to(base + UP*(hmax - 0.14)*v).scale(0.3).set_opacity(0), tr.animate.set_value(v), run_time=0.42)

def tpl_timing(sc, z, w, label=None, late=True):
    lab6(sc, z, w, label)
    L = w*0.86; x0 = z[0] - L/2; y = z[1] - 0.4
    line = Arrow([x0, y, 0], [x0 + L, y, 0], color=CREAM, stroke_width=5, buff=0, max_tip_length_to_length_ratio=0.04)
    acts = [("SIT", 0.08, 0.38, TEAL), ("SCRATCH", 0.56, 0.9, CORAL)]
    blocks = VGroup(*[VGroup(RoundedRectangle(corner_radius=0.12, width=L*(b - a), height=0.8, fill_color=cc, fill_opacity=0.9, stroke_width=0),
                             fit(T(n, 28, OUTL), L*(b - a)*0.85)).move_to([x0 + L*(a + b)/2, y + 0.75, 0]) for n, a, b, cc in acts])
    tt = 0.73 if late else 0.23
    head = Line([x0, y - 0.3, 0], [x0, y + 1.45, 0], color=WHITE, stroke_width=4)
    sec = fit(T("TIME →", 24, GREY_B, MEDIUM), L*0.3).next_to(line, DOWN, buff=0.25).align_to(line, RIGHT)
    sc.play(GrowArrow(line), FadeIn(blocks, shift=UP*0.2), FadeIn(sec), run_time=0.5); sc.add(head)
    sc.play(head.animate.shift(RIGHT*L*tt), run_time=1.3, rate_func=linear)
    tp = [x0 + L*tt, y + 0.75, 0]; t_ = star_shape(0.3).move_to([tp[0], y + 2.5, 0])
    sc.play(FadeIn(t_), run_time=0.15); sc.play(t_.animate.move_to(tp), run_time=0.35, rate_func=rate_functions.ease_in_quad)
    hit = blocks[1 if late else 0]
    sc.play(Flash(tp, color=YEL, line_length=0.35), pulse(hit, 1.12), run_time=0.45)
    res = fit(T("REWARDED: " + ("SCRATCHING" if late else "SITTING"), 34, CORAL if late else TEAL), w*0.9).move_to(z + DOWN*1.7)
    sc.play(FadeIn(res, shift=UP*0.2), run_time=0.35)

def tpl_cards(sc, z, w, label=None, mode="label", n=12):
    lab6(sc, z, w, label)
    nc = 8 if mode == "many" else 4; n = 40 if mode == "many" else n; nr = max(1, n//nc)
    rr = random.Random(n + len(mode)); cards = VGroup(); tagh = 0.36 if mode == "label" else 0.0
    for k in range(nr*nc):
        is_cat = rr.random() < 0.5
        fr = RoundedRectangle(corner_radius=0.1, width=1.2, height=1.2 + tagh, fill_color=NIGHTBG, fill_opacity=1, stroke_color=CREAM, stroke_width=3)
        ic = cat_icon(0.95, rr.choice([CREAM, YEL, "#C9A27E", GREY_B])) if is_cat else thing_icon(k, 0.95)
        cd = VGroup(fr, ic.move_to(fr.get_center() + UP*tagh/2)); cd.is_cat = is_cat
        if tagh:                                             # подпись внутри карточки, в своей полоске — не налезает на картинку
            strip = Rectangle(width=1.2 - 0.08, height=tagh - 0.04, fill_color=TEAL if is_cat else CORAL, fill_opacity=0.9, stroke_width=0).move_to(fr.get_bottom() + UP*(tagh/2 + 0.02))
            txt = fit(T("CAT" if is_cat else "NOT CAT", 18, OUTL), 1.0, tagh*0.7).move_to(strip.get_center())
            cd.add(VGroup(strip, txt))
        cards.add(cd)
    cards.arrange_in_grid(rows=nr, cols=nc, buff=0.2); fit(cards, w*0.86, 4.3).move_to(z + DOWN*0.3)
    sc.play(LaggedStart(*[FadeIn(VGroup(cd[0], cd[1]), scale=0.7) for cd in cards], lag_ratio=0.05), run_time=1.0 if mode != "many" else 1.3)
    if mode == "label":
        sc.play(LaggedStart(*[FadeIn(cd[2], shift=UP*0.08) for cd in cards], lag_ratio=0.06), run_time=1.0)
    elif mode == "guess":
        for cd in cards[:6]:
            ok = rr.random() < 0.55
            mk = Circle(radius=0.14, fill_color=TEAL if ok else CORAL, fill_opacity=1, stroke_color=OUTL, stroke_width=3).move_to(cd.get_corner(UR) + DL*0.12)
            sc.play(pulse(cd, 1.12), FadeIn(mk, scale=2), run_time=0.25)
    else:
        big = fit(T("× MILLIONS", 80, YEL), w*0.8).move_to(z + DOWN*0.3)
        sc.play(cards.animate.set_opacity(0.3).scale(0.92), FadeIn(big, scale=1.4), run_time=0.6)

def tpl_dials(sc, z, w, label=None, mode="random", screen=None):
    lab6(sc, z, w, label)
    rr = random.Random(len(str(label)) + len(mode)*7)
    nr, nc = (6, 10) if mode == "many" else (3, 5)
    knobs = VGroup()
    for k in range(nr*nc):
        knobs.add(VGroup(Circle(radius=0.32, fill_color=NIGHTBG, fill_opacity=1, stroke_color=rr.choice([TEAL, PURP, CORAL, YEL]), stroke_width=4),
                         Line(ORIGIN, UP*0.26, color=CREAM, stroke_width=6)))
    knobs.arrange_in_grid(rows=nr, cols=nc, buff=0.28)
    fit(knobs, w*(0.58 if screen else 0.88), 3.9)
    knobs.move_to(z + (LEFT*w*0.18 if screen else ORIGIN) + DOWN*0.2)
    for kb in knobs: kb[1].rotate(rr.uniform(0, TAU), about_point=kb[0].get_center())
    sc.play(LaggedStart(*[FadeIn(kb, scale=0.5) for kb in knobs], lag_ratio=0.02 if mode == "many" else 0.04), run_time=0.8)
    scr = None
    if screen:
        box = RoundedRectangle(corner_radius=0.15, width=w*0.3, height=1.4, fill_color=OUTL, fill_opacity=1, stroke_color=CREAM, stroke_width=4)
        scr = VGroup(box, fit(T(screen, 34, YEL if screen != "CAT" else TEAL), w*0.26).move_to(box.get_center())).move_to(z + RIGHT*w*0.32 + DOWN*0.2)
    if mode == "tune":
        mw = w*0.6; bg = Rectangle(width=mw, height=0.3, stroke_color=CREAM, stroke_width=3).move_to(z + DOWN*2.55)
        el = fit(T("WRONG", 22, CREAM, MEDIUM), 1.4).next_to(bg, LEFT, buff=0.2)
        er = ValueTracker(1.0)
        bar = always_redraw(lambda: Rectangle(width=max(0.02, (mw - 0.08)*er.get_value()), height=0.22, fill_color=CORAL, fill_opacity=1,
                                              stroke_width=0).move_to(bg.get_left() + RIGHT*0.04, aligned_edge=LEFT))
        sc.play(FadeIn(bg), FadeIn(el), run_time=0.25); sc.add(bar)
        for step in range(4):
            sc.play(*[Rotate(kb[1], rr.uniform(-0.5, 0.5), about_point=kb[0].get_center()) for kb in knobs],
                    er.animate.set_value(1.0 - 0.22*(step + 1)), run_time=0.45)
        if scr: sc.play(FadeIn(scr, scale=0.8), run_time=0.35)
    elif mode == "many":
        sc.play(LaggedStart(*[Rotate(kb[1], rr.uniform(-2, 2), about_point=kb[0].get_center()) for kb in knobs], lag_ratio=0.01), run_time=1.4)
        sc.play(knobs.animate.scale(0.82).set_opacity(0.6), run_time=0.5)
    else:
        sc.play(*[Rotate(kb[1], rr.uniform(-3, 3), about_point=kb[0].get_center()) for kb in knobs], run_time=1.0)
        if scr:
            sc.play(FadeIn(scr, scale=0.8), run_time=0.3)
            sc.play(scr.animate.shift(RIGHT*0.12), run_time=0.06); sc.play(scr.animate.shift(LEFT*0.24), run_time=0.1); sc.play(scr.animate.shift(RIGHT*0.12), run_time=0.06)

def tpl_loss(sc, z, w, label=None, ylab="MISTAKES", xlab="PRACTICE", up=False):
    lab6(sc, z, w, label)
    Wd, Hd = w*0.8, 3.6; o = z + np.array([-Wd/2, -1.8, 0])
    ax = VGroup(Arrow(o, o + RIGHT*Wd, buff=0, color=CREAM, stroke_width=4, max_tip_length_to_length_ratio=0.04),
                Arrow(o, o + UP*Hd, buff=0, color=CREAM, stroke_width=4, max_tip_length_to_length_ratio=0.06))
    yl = fit(T(ylab, 24, CREAM, MEDIUM), Wd*0.45).next_to(o + UP*Hd, RIGHT, buff=0.15)
    xl = fit(T(xlab, 24, CREAM, MEDIUM), Wd*0.45).next_to(o + RIGHT*Wd, UP, buff=0.15).shift(LEFT*0.5)
    rr = random.Random(4); pts = []
    for k in range(60):
        u = k/59; v = 0.08 + 0.85*math.exp(-u*3.2) + rr.uniform(-0.05, 0.05)*(1 - u*0.7)
        if up: v = 1.0 - v
        pts.append(o + np.array([u*Wd*0.95, v*Hd*0.9, 0]))
    curve = VMobject(stroke_color=TEAL if up else YEL, stroke_width=6).set_points_as_corners(pts)
    dot = Dot(pts[0], radius=0.12, color=CORAL)
    sc.play(Create(ax), FadeIn(yl), FadeIn(xl), run_time=0.5)
    sc.play(Create(curve), MoveAlongPath(dot, curve), run_time=2.2, rate_func=linear)
    sc.play(Flash(dot, color=YEL, line_length=0.3), run_time=0.4)

def tpl_hotcold(sc, z, w, label=None):
    lab6(sc, z, w, label)
    s = min(1.0, w/8.0); tgt = z + np.array([2.3*s, 0.8*s, 0])
    rings = VGroup(*[Circle(radius=r*s, stroke_color=CORAL, stroke_width=3, stroke_opacity=max(0.08, 0.55 - r*0.13)).move_to(tgt) for r in (0.5, 1.0, 1.5, 2.0)])
    offs = [(-3.0, -1.6), (-2.2, -1.3), (-2.6, -0.5), (-1.5, -0.3), (-0.5, 0.2), (-0.9, 1.2), (0.5, 0.6), (1.5, 0.8), (2.2, 0.8)]
    P = [z + np.array([x*s, y*s, 0]) for x, y in offs]
    nose = Dot(P[0], radius=0.16, color=WHITE)
    sc.play(LaggedStart(*[Create(r) for r in rings[::-1]], lag_ratio=0.1), FadeIn(nose, scale=2), run_time=0.6)
    word = None
    for k in range(1, len(P)):
        warm = np.linalg.norm(P[k] - tgt) < np.linalg.norm(P[k - 1] - tgt)
        nw = fit(T("WARMER" if warm else "COLDER", 50, CORAL if warm else ICE), w*0.7).move_to(z + DOWN*2.4)
        seg = Line(P[k - 1], P[k], color=CORAL if warm else ICE, stroke_width=5)
        anims = [nose.animate.move_to(P[k]).set_color(CORAL if warm else ICE), Create(seg), FadeIn(nw, scale=1.2)]
        if word: anims.append(FadeOut(word))
        sc.play(*anims, run_time=0.3); word = nw
    t_ = star_shape(0.35).move_to(tgt)
    sc.play(FadeIn(t_, scale=2), Flash(tgt, color=YEL, line_length=0.4), run_time=0.5)

def tpl_net(sc, z, w, label=None, out=None, layers=(4, 6, 6, 3)):
    lab6(sc, z, w, label)
    Wd = w*0.72; cols = [TEAL, PURP, PURP, YEL]; L = []
    for i, n in enumerate(layers):
        x = -Wd/2 + Wd*i/(len(layers) - 1); sp = min(0.7, 3.8/n)
        L.append(VGroup(*[Circle(radius=0.17, fill_color=NIGHTBG, fill_opacity=1, stroke_color=cols[i % 4], stroke_width=4).move_to([x, (j - (n - 1)/2)*sp, 0]) for j in range(n)]))
    E = [VGroup(*[Line(a.get_center(), b.get_center(), color=GREY_B, stroke_width=1.5, stroke_opacity=0.35) for a in L[i] for b in L[i + 1]]) for i in range(len(L) - 1)]
    allg = VGroup(*E, *L); fit(allg, w*0.85, 4.4); allg.move_to(z + DOWN*0.25)
    sc.play(LaggedStart(*[FadeIn(l, shift=RIGHT*0.2) for l in L], lag_ratio=0.15), run_time=0.6)
    sc.play(*[Create(e) for e in E], run_time=0.5)
    for rep in range(2):
        for i in range(len(E)):
            sc.play(*[e.animate(rate_func=there_and_back).set_stroke(YEL, width=3, opacity=0.9) for e in E[i]],
                    *[pulse(nd, 1.25) for nd in L[i + 1]], run_time=0.3)
    win = L[-1][0]
    sc.play(win.animate.set_fill(YEL, 1).scale(1.3), run_time=0.3)
    if out: sc.play(FadeIn(fit(T(out, 34, YEL), w*0.4).next_to(L[-1], UP, buff=0.3), scale=1.3), run_time=0.3)

def tpl_nextword(sc, z, w, label=None, words=("THE", "CAT", "SAT", "ON", "THE"), cands=(("MAT", 62), ("FLOOR", 21), ("ROOF", 9), ("MOON", 2))):
    lab6(sc, z, w, label)
    blank = RoundedRectangle(corner_radius=0.08, width=1.5, height=0.75, stroke_color=YEL, stroke_width=4)
    sent = VGroup(*[T(x, 44) for x in words], blank).arrange(RIGHT, buff=0.25); fit(sent, w*0.9).move_to(z + UP*1.3)
    sc.play(LaggedStart(*[FadeIn(m, shift=UP*0.2) for m in sent], lag_ratio=0.12), run_time=0.8)
    rows = VGroup()
    for k, (wd, p) in enumerate(cands):
        t_ = T(wd, 30, WHITE, MEDIUM).move_to([-0.3, -k*0.62, 0], aligned_edge=RIGHT)
        b_ = Rectangle(width=max(0.06, 4.0*p/100), height=0.38, fill_color=YEL if k == 0 else TEAL, fill_opacity=1, stroke_width=0).move_to([0, -k*0.62, 0], aligned_edge=LEFT)
        pc = T(f"{p}%", 26, CREAM, MEDIUM).next_to(b_, RIGHT, buff=0.15)
        rows.add(VGroup(t_, b_, pc))
    fit(rows, w*0.85, 2.8).move_to(z + DOWN*1.0)
    sc.play(LaggedStart(*[AnimationGroup(FadeIn(r[0]), GrowFromEdge(r[1], LEFT), FadeIn(r[2])) for r in rows], lag_ratio=0.2), run_time=1.0)
    pick = rows[0][0].copy()
    sc.play(pick.animate.move_to(blank.get_center()).set_color(YEL).scale(1.3), run_time=0.5)
    sc.play(Flash(blank, color=YEL, line_length=0.3), run_time=0.35)

def tpl_thumbs(sc, z, w, label=None):
    lab6(sc, z, w, label)
    rr = random.Random(5); cards = VGroup()
    for k in range(4):
        box = RoundedRectangle(corner_radius=0.15, width=3.2, height=0.9, fill_color=NIGHTBG, fill_opacity=1, stroke_color=CREAM, stroke_width=3)
        lines = VGroup(*[Line([-1.3, 0.18 - j*0.3, 0], [-1.3 + rr.uniform(1.2, 2.2), 0.18 - j*0.3, 0], color=GREY_B, stroke_width=6) for j in range(2)]).move_to(box.get_center() + LEFT*0.3)
        cards.add(VGroup(box, lines))
    cards.arrange(DOWN, buff=0.25); fit(cards, w*0.7, 4.2).move_to(z + LEFT*w*0.06 + DOWN*0.25)
    sc.play(LaggedStart(*[FadeIn(cd, shift=LEFT*0.4) for cd in cards], lag_ratio=0.15), run_time=0.7)
    for k, cd in enumerate(cards):
        good = k in (0, 2, 3)
        tri = Triangle(fill_color=OUTL, fill_opacity=1, stroke_width=0).scale(0.14)
        if not good: tri.rotate(PI)
        ic = VGroup(Circle(radius=0.26, fill_color=TEAL if good else CORAL, fill_opacity=1, stroke_color=OUTL, stroke_width=3), tri)
        ic.move_to(cd.get_right() + RIGHT*0.45)
        sc.play(FadeIn(ic, scale=2), cd[0].animate.set_stroke(TEAL if good else CORAL, width=5), run_time=0.3)
        if good:
            st = star_shape(0.2).move_to(ic.get_center())
            sc.play(st.animate.shift(UP*0.6).set_opacity(0), run_time=0.25)

def tpl_selfplay(sc, z, w, label=None):
    lab6(sc, z, w, label)
    s = min(1.0, w/8.5)
    a = bot_icon(TEAL, s).move_to(z + LEFT*2.9*s + DOWN*0.2); b = bot_icon(CORAL, s).move_to(z + RIGHT*2.9*s + DOWN*0.2)
    sq = VGroup(*[Square(side_length=0.42*s, fill_color=CREAM if (i + j) % 2 == 0 else "#8A6F55", fill_opacity=1, stroke_width=0).move_to(z + np.array([(i - 1.5)*0.42*s, (j - 1.5)*0.42*s - 0.2, 0]))
                  for i in range(4) for j in range(4)])
    sc.play(FadeIn(a, shift=RIGHT*0.5), FadeIn(b, shift=LEFT*0.5), FadeIn(sq), run_time=0.5)
    tr = ValueTracker(1)
    cnt = always_redraw(lambda: fit(T("GAMES: " + fmt(tr.get_value()), 40, YEL), w*0.85).move_to(z + DOWN*2.2))
    sc.add(cnt); rr = random.Random(3); pcs = None
    for k, v in enumerate((10, 100, 1000, 10000, 100000, 1000000, 5000000)):
        new = VGroup(*[Dot(sq[i].get_center(), radius=0.12*s, color=TEAL if rr.random() < 0.5 else CORAL) for i in rr.sample(range(16), 6)])
        sc.play(*([FadeOut(pcs)] if pcs is not None else []), FadeIn(new), pulse(a if k % 2 else b, 1.1), tr.animate.set_value(v), run_time=0.3)
        pcs = new

def tpl_snow(sc, z, w, label=None, verdict="WOLF", heat=False):
    lab6(sc, z, w, label)
    fw, fh = min(w*0.82, 6.4), 3.7
    fr = RoundedRectangle(corner_radius=0.15, width=fw, height=fh, fill_color="#1E2A4A", fill_opacity=1, stroke_color=CREAM, stroke_width=4).move_to(z + DOWN*0.25)
    snow = Rectangle(width=fw - 0.1, height=fh*0.42, fill_color="#E8F6FF", fill_opacity=1, stroke_width=0).move_to(fr.get_bottom() + UP*(fh*0.21 + 0.05))
    gc = "#8C95A6"
    body = Ellipse(width=1.6, height=0.7, fill_color=gc, fill_opacity=1, stroke_width=0)
    head = Circle(radius=0.32, fill_color=gc, fill_opacity=1, stroke_width=0).move_to([0.95, 0.35, 0])
    snout = Triangle(fill_color=gc, fill_opacity=1, stroke_width=0).rotate(-PI/2).scale(0.2).move_to([1.32, 0.28, 0])
    ears = VGroup(*[Triangle(fill_color=gc, fill_opacity=1, stroke_width=0).scale(0.14).move_to([0.85 + dx, 0.7, 0]) for dx in (-0.08, 0.16)])
    legs = VGroup(*[Rectangle(width=0.13, height=0.55, fill_color=gc, fill_opacity=1, stroke_width=0).move_to([x, -0.5, 0]) for x in (-0.55, -0.3, 0.35, 0.6)])
    tail = Line([-0.75, 0.1, 0], [-1.2, -0.25, 0], color=gc, stroke_width=12)
    animal = VGroup(legs, tail, body, ears, head, snout); fit(animal, fw*0.4, fh*0.5)
    animal.move_to(snow.get_top() + DOWN*0.35, aligned_edge=DOWN)
    sc.play(FadeIn(fr), FadeIn(snow), run_time=0.35); sc.play(FadeIn(animal, shift=RIGHT*0.4), run_time=0.4)
    tg = VGroup(RoundedRectangle(corner_radius=0.12, width=2.6, height=0.6, fill_color=OUTL, fill_opacity=0.9, stroke_color=YEL, stroke_width=3))
    tg.add(fit(T("AI: " + verdict, 28, YEL), 2.4).move_to(tg[0].get_center())); fit(tg, fw*0.6).move_to(fr.get_top() + DOWN*0.5)
    sc.play(FadeIn(tg, scale=1.3), run_time=0.35)
    if heat:
        sx, sy = snow.get_center()[0], snow.get_center()[1]
        hot = VGroup(*[Ellipse(width=fw*0.24, height=fh*0.22, fill_color=c_, fill_opacity=0.45, stroke_width=0).move_to([sx + dx*fw, sy + dy, 0])
                       for dx, dy, c_ in ((-0.36, 0.0, CORAL), (-0.15, -0.15, YEL), (0.2, -0.2, CORAL), (0.37, 0.05, YEL), (0.02, -0.35, CORAL))])
        sc.play(LaggedStart(*[FadeIn(h_, scale=0.4) for h_ in hot], lag_ratio=0.15), animal.animate.set_opacity(0.5), run_time=0.9)
        sc.play(FadeIn(fit(T("IT LOOKED HERE", 30, CORAL), fw).next_to(fr, DOWN, buff=0.2)), run_time=0.35)

def tpl_variety(sc, z, w, label=None):
    lab6(sc, z, w, label)
    rr = random.Random(11); cells = VGroup()
    bgs = [NIGHTBG, "#3A2F5A", "#1F3D44", "#4A3A2A", "#202020", "#5A6E8C"]
    for k in range(18):
        fr = RoundedRectangle(corner_radius=0.1, width=1.1, height=1.1, fill_color=rr.choice(bgs), fill_opacity=1, stroke_color=CREAM, stroke_width=2)
        ic = cat_icon(rr.uniform(0.6, 1.15), rr.choice([CREAM, YEL, "#C9A27E", GREY_B, "#3B3B3B", CORAL])).rotate(rr.uniform(-0.6, 0.6))
        cells.add(VGroup(fr, ic.move_to(fr.get_center() + np.array([rr.uniform(-0.12, 0.12), rr.uniform(-0.1, 0.1), 0]))))
    cells.arrange_in_grid(rows=3, cols=6, buff=0.15); fit(cells, w*0.9, 4.0).move_to(z + DOWN*0.25)
    sc.play(LaggedStart(*[FadeIn(c_, scale=0.6) for c_ in cells], lag_ratio=0.06), run_time=1.3)
    sc.play(LaggedStart(*[pulse(c_, 1.1) for c_ in cells], lag_ratio=0.04), run_time=1.0)


# ======================= ШАБЛОНЫ ВЫПУСКА 7 (7 дней без сна) — тот же ночной стиль канала =======================
def _axes(z, Wd, Hd, xlab, ylab, dy=-1.8):
    o = z + np.array([-Wd/2, dy, 0])
    ax = VGroup(Arrow(o, o + RIGHT*Wd, buff=0, color=CREAM, stroke_width=4, max_tip_length_to_length_ratio=0.04),
                Arrow(o, o + UP*Hd, buff=0, color=CREAM, stroke_width=4, max_tip_length_to_length_ratio=0.06))
    yl = fit(T(ylab, 24, CREAM, MEDIUM), Wd*0.5).next_to(o + UP*Hd, RIGHT, buff=0.15)
    xl = fit(T(xlab, 24, CREAM, MEDIUM), Wd*0.45).next_to(o + RIGHT*Wd, UP, buff=0.15).shift(LEFT*0.6)
    return o, VGroup(ax, yl, xl)

def tpl_bac(sc, z, w, label=None, upto=17, val="0.05%"):
    """алкоголь в крови без единой рюмки: линия растёт по часам без сна, пороги «пьяный за рулём»"""
    lab6(sc, z, w, label)
    Wd, Hd = w*0.82, 3.7; o, ax = _axes(z, Wd, Hd, "HOURS AWAKE", "LIKE BLOOD ALCOHOL")
    X = lambda h: o[0] + Wd*0.95*h/24; Y = lambda v: o[1] + Hd*0.9*v/0.12
    lines = VGroup()
    for v, txt, col in ((0.05, "0.05% · LIMIT IN MANY COUNTRIES", YEL), (0.08, "0.08% · U.S. LIMIT", CORAL)):
        dl = DashedLine([o[0], Y(v), 0], [o[0] + Wd*0.95, Y(v), 0], color=col, stroke_width=3, dash_length=0.12)
        tl = fit(T(txt, 20, col, MEDIUM), Wd*0.55).next_to(dl, UP, buff=0.06).align_to(dl, LEFT).shift(RIGHT*0.15)
        lines.add(VGroup(dl, tl))
    ticks = VGroup(*[fit(T(str(h), 20, GREY_B, MEDIUM), 0.6).move_to([X(h), o[1] - 0.3, 0]) for h in (0, 8, 17, 24)])
    f = lambda h: 0.10*(h/24)**1.55
    pts = [np.array([X(h), Y(f(h)), 0]) for h in np.linspace(0, upto, 50)]
    curve = VMobject(stroke_color=TEAL, stroke_width=7).set_points_smoothly(pts)
    dot = Dot(pts[0], radius=0.13, color=CORAL)
    sc.play(Create(ax), FadeIn(ticks), run_time=0.5); sc.play(LaggedStart(*[FadeIn(l) for l in lines], lag_ratio=0.3), run_time=0.6)
    sc.play(Create(curve), MoveAlongPath(dot, curve), run_time=2.4, rate_func=linear)
    tag_ = fit(T(val, 54, YEL), w*0.3).next_to(dot, DR if upto < 20 else UL, buff=0.2)          # 17 ч: подпись справа снизу — не налезает на линии лимитов
    sc.play(Flash(dot, color=YEL, line_length=0.3), FadeIn(tag_, scale=1.4), run_time=0.5)

def tpl_bars(sc, z, w, label=None, a="SLEPT", b="NO SLEEP", va=1.0, vb=1.6, big="+60%", what="AMYGDALA (BRAIN'S ALARM)"):
    lab6(sc, z, w, label)
    base = z + DOWN*2.0; bw = min(1.5, w*0.2); hmax = 2.4; gap = min(2.6, w*0.3)      # столбики ниже — «+60%» не налезает на подпись
    mx = max(va, vb)
    def bar(v, x, col, name):
        r = Rectangle(width=bw, height=0.02, fill_color=col, fill_opacity=1, stroke_width=0).move_to(base + RIGHT*x, aligned_edge=DOWN)
        nm = fit(T(name, 26, CREAM, MEDIUM), bw*1.8).next_to(base + RIGHT*x, DOWN, buff=0.2)
        return r, nm, hmax*v/mx
    ra, na, ha = bar(va, -gap/2, TEAL, a); rb, nb, hb = bar(vb, gap/2, CORAL, b)
    wt = fit(T(what, 26, GREY_B, MEDIUM), w*0.85).move_to(z + UP*2.15)
    sc.play(FadeIn(wt), FadeIn(na), FadeIn(nb), FadeIn(ra), FadeIn(rb), run_time=0.4)
    sc.play(ra.animate.stretch_to_fit_height(ha).move_to(base + LEFT*gap/2, aligned_edge=DOWN), run_time=0.8)
    sc.play(rb.animate.stretch_to_fit_height(hb).move_to(base + RIGHT*gap/2, aligned_edge=DOWN), run_time=1.1, rate_func=rate_functions.ease_out_back)
    bg = fit(T(big, 70, YEL), w*0.35).next_to(rb, UP, buff=0.2)
    sc.play(FadeIn(bg, scale=1.6), Flash(rb.get_top(), color=YEL, line_length=0.3), run_time=0.5)

def tpl_week(sc, z, w, label=None, hour=0, frm=None, day_text=None):
    """таймлайн 7 дней: маркер едет к нужному часу, прожитое без сна заливается"""
    lab6(sc, z, w, label)
    L = w*0.88; x0 = z[0] - L/2; y = z[1] - 0.5; seg = L/7
    days = VGroup()
    for d in range(7):
        r = RoundedRectangle(corner_radius=0.08, width=seg - 0.08, height=0.55, fill_color=NIGHTBG, fill_opacity=1, stroke_color=CREAM, stroke_width=2)
        r.move_to([x0 + seg*(d + 0.5), y, 0]); t = fit(T(f"DAY {d + 1}", 20, CREAM, MEDIUM), seg*0.8).next_to(r, DOWN, buff=0.15)
        days.add(VGroup(r, t))
    h0 = frm if frm is not None else max(0, hour - 24)
    tr = ValueTracker(h0)
    fill = always_redraw(lambda: Rectangle(width=max(0.02, L*tr.get_value()/168), height=0.42, fill_color=CORAL, fill_opacity=0.85, stroke_width=0)
                         .move_to([x0, y, 0], aligned_edge=LEFT))
    mark = always_redraw(lambda: Triangle(fill_color=YEL, fill_opacity=1, stroke_width=0).scale(0.16).rotate(PI).move_to([x0 + L*tr.get_value()/168, y + 0.55, 0]))
    num = always_redraw(lambda: fit(T(f"{int(round(tr.get_value()))} HOURS AWAKE", 52, WHITE), w*0.8).move_to(z + UP*1.25))
    sc.play(LaggedStart(*[FadeIn(d_, shift=UP*0.15) for d_ in days], lag_ratio=0.06), run_time=0.6); sc.add(fill, mark, num)
    sc.play(tr.animate.set_value(hour), run_time=1.8, rate_func=rate_functions.ease_in_out_cubic)
    if day_text: sc.play(FadeIn(fit(T(day_text, 30, YEL, MEDIUM), w*0.8).move_to(z + DOWN*1.75), shift=UP*0.2), run_time=0.4)

def tpl_survival(sc, z, w, label=None):
    """крысы без сна: все живы, потом между 11 и 32 днями — ни одной"""
    lab6(sc, z, w, label)
    Wd, Hd = w*0.82, 3.6; o, ax = _axes(z, Wd, Hd, "DAYS WITHOUT SLEEP", "RATS ALIVE")
    X = lambda d: o[0] + Wd*0.95*d/36; Y = lambda p: o[1] + Hd*0.9*p
    def alive(d):
        if d <= 11: return 1.0
        if d >= 32: return 0.0
        u = (d - 11)/21; return 1 - u**0.8
    pts = [np.array([X(d), Y(alive(d)), 0]) for d in np.linspace(0, 35, 70)]
    curve = VMobject(stroke_color=CORAL, stroke_width=7).set_points_as_corners(pts)
    band = Rectangle(width=X(32) - X(11), height=Hd*0.92, fill_color=CORAL, fill_opacity=0.12, stroke_width=0).move_to([(X(11) + X(32))/2, o[1] + Hd*0.46, 0])
    t11 = fit(T("11", 26, YEL), 0.6).move_to([X(11), o[1] - 0.3, 0]); t32 = fit(T("32", 26, YEL), 0.6).move_to([X(32), o[1] - 0.3, 0])
    sc.play(Create(ax), run_time=0.5); sc.play(Create(curve), run_time=2.3, rate_func=linear)
    sc.play(FadeIn(band), FadeIn(t11, shift=UP*0.2), FadeIn(t32, shift=UP*0.2), run_time=0.5)
    z0 = fit(T("0", 60, CORAL), 0.8).move_to([X(29), Y(0.3), 0]); sc.play(FadeIn(z0, scale=1.6), run_time=0.4)

def tpl_waves(sc, z, w, label=None):
    """галлюцинации волнами — каждые ~90 минут, как ритм сна"""
    lab6(sc, z, w, label)
    L = w*0.86; x0 = z[0] - L/2; y = z[1] - 0.3; hours = 7.5
    X = lambda h: x0 + L*h/hours
    wave = FunctionGraph(lambda x: y + 0.9*math.sin(2*PI*((x - x0)/L*hours/1.5) - PI/2), x_range=[x0, x0 + L], color=PURP, stroke_width=6)
    base = Line([x0, y - 1.2, 0], [x0 + L, y - 1.2, 0], color=CREAM, stroke_width=3)
    pk = VGroup(*[Dot([X(1.5*k + 0.75), y + 0.9, 0], radius=0.12, color=YEL) for k in range(5)])
    tl = VGroup(*[fit(T(f"{int(1.5*k*60 + 45)//60}:{(int(1.5*k*60 + 45) % 60):02d}", 18, GREY_B, MEDIUM), 0.8).move_to([X(1.5*k + 0.75), y - 1.5, 0]) for k in range(5)])
    sc.play(Create(base), run_time=0.3); sc.play(Create(wave), run_time=2.0, rate_func=linear)
    sc.play(LaggedStart(*[FadeIn(d_, scale=2) for d_ in pk], lag_ratio=0.2), LaggedStart(*[FadeIn(t_) for t_ in tl], lag_ratio=0.2), run_time=0.9)
    sc.play(FadeIn(fit(T("EVERY 90 MIN", 50, YEL), w*0.6).move_to(z + DOWN*2.4), shift=UP*0.2), run_time=0.4)

def tpl_micro(sc, z, w, label=None):
    """микросон: в ленте «мозг включён» вдруг появляются чёрные провалы по 1–2 секунды"""
    lab6(sc, z, w, label)
    L = w*0.86; x0 = z[0] - L/2; y = z[1] + 0.1
    strip = Rectangle(width=L, height=0.7, fill_color=TEAL, fill_opacity=0.9, stroke_width=0).move_to([z[0], y, 0])
    cap = fit(T("YOUR BRAIN: ON", 28, CREAM, MEDIUM), L*0.6).next_to(strip, UP, buff=0.25).align_to(strip, LEFT)
    head = Line([x0, y - 0.6, 0], [x0, y + 0.6, 0], color=WHITE, stroke_width=4)
    sc.play(FadeIn(strip), FadeIn(cap), run_time=0.4); sc.add(head)
    for k, (a, b) in enumerate(((0.22, 0.28), (0.5, 0.54), (0.78, 0.85))):
        sc.play(head.animate.move_to([x0 + L*a, y, 0]), run_time=0.45, rate_func=linear)
        gap_ = Rectangle(width=L*(b - a), height=0.7, fill_color=BLACK, fill_opacity=1, stroke_color=CORAL, stroke_width=3).move_to([x0 + L*(a + b)/2, y, 0])
        off = fit(T("OFF", 24, CORAL), L*0.12).next_to(gap_, DOWN, buff=0.15)
        sc.play(FadeIn(gap_), FadeIn(off), head.animate.move_to([x0 + L*b, y, 0]), run_time=0.3)
    sc.play(FadeIn(fit(T("1–2 SECONDS · YOU DON'T NOTICE", 34, YEL), w*0.85).move_to(z + DOWN*1.9), shift=UP*0.2), run_time=0.4)

def tpl_battery(sc, z, w, label=None, pct=2):
    lab6(sc, z, w, label)
    s = min(1.0, w/7.0); body = RoundedRectangle(corner_radius=0.2, width=4.2*s, height=2.0*s, stroke_color=CREAM, stroke_width=6).move_to(z + UP*0.1)
    nub = RoundedRectangle(corner_radius=0.08, width=0.3*s, height=0.8*s, fill_color=CREAM, fill_opacity=1, stroke_width=0).next_to(body, RIGHT, buff=0.05)
    tr = ValueTracker(100)
    fill = always_redraw(lambda: Rectangle(width=max(0.02, (4.2*s - 0.3)*tr.get_value()/100), height=2.0*s - 0.3,
                         fill_color=(TEAL if tr.get_value() > 25 else CORAL), fill_opacity=1, stroke_width=0).move_to(body.get_left() + RIGHT*0.15, aligned_edge=LEFT))
    pc = always_redraw(lambda: fit(T(f"{int(round(tr.get_value()))}%", 60, WHITE), 3*s).move_to(body))
    sc.play(Create(body), FadeIn(nub), run_time=0.4); sc.add(fill, pc)
    sc.play(tr.animate.set_value(pct), run_time=2.0, rate_func=rate_functions.ease_in_quad)
    dim = Rectangle(width=30, height=20, fill_color=BLACK, fill_opacity=0, stroke_width=0)
    sc.add(dim); sc.play(dim.animate.set_fill(opacity=0.55), run_time=0.5, rate_func=there_and_back)

def tpl_clock(sc, z, w, label=None, frm=8, to=8, text=None):
    """часы: стрелки бегут от frm до to (в часах, можно больше 12 — несколько оборотов)"""
    lab6(sc, z, w, label)
    R = min(2.0, w*0.25); c = z + UP*0.1
    face = Circle(radius=R, fill_color=NIGHTBG, fill_opacity=1, stroke_color=CREAM, stroke_width=6).move_to(c)
    ticks = VGroup(*[Line(c + R*0.82*np.array([math.sin(k*TAU/12), math.cos(k*TAU/12), 0]), c + R*0.95*np.array([math.sin(k*TAU/12), math.cos(k*TAU/12), 0]),
                          color=CREAM, stroke_width=4) for k in range(12)])
    tr = ValueTracker(frm)
    hh = always_redraw(lambda: Line(c, c + R*0.5*np.array([math.sin(tr.get_value()*TAU/12), math.cos(tr.get_value()*TAU/12), 0]), color=WHITE, stroke_width=10))
    mm = always_redraw(lambda: Line(c, c + R*0.78*np.array([math.sin(tr.get_value()*TAU), math.cos(tr.get_value()*TAU), 0]), color=YEL, stroke_width=6))
    sc.play(FadeIn(face, scale=0.8), FadeIn(ticks), run_time=0.5); sc.add(hh, mm, Dot(c, radius=0.1, color=CORAL))
    sc.play(tr.animate.set_value(to), run_time=1.8 if to != frm else 0.6, rate_func=rate_functions.ease_in_out_sine)
    if text: sc.play(FadeIn(fit(T(text, 46, YEL), w*0.8).next_to(face, DOWN, buff=0.35), shift=UP*0.2), run_time=0.4)

def tpl_money(sc, z, w, label=None, text="$1,000,000", sub="STAY AWAKE 7 DAYS"):
    lab6(sc, z, w, label)
    tr = ValueTracker(0)
    num = always_redraw(lambda: fit(T("$" + f"{int(tr.get_value()):,}", 96, YEL), w*0.85).move_to(z + UP*0.4))
    sc.add(num); sc.play(tr.animate.set_value(1000000), run_time=1.6, rate_func=rate_functions.ease_out_cubic)
    sc.play(FadeIn(fit(T(sub, 36, CREAM, MEDIUM), w*0.8).move_to(z + DOWN*0.9), shift=UP*0.2), run_time=0.4)

def tpl_glymph(sc, z, w, label=None, mode="clean"):
    """мозг и его «ночная уборка»: clean — потоки жидкости уносят мусор; pile — мусор копится"""
    lab6(sc, z, w, label)
    s = min(1.0, w/7.0); c = z + DOWN*0.1
    L = Ellipse(width=3.1*s, height=2.5*s, color=CREAM, stroke_width=5).move_to(c + LEFT*1.2*s)
    R = Ellipse(width=3.1*s, height=2.5*s, color=CREAM, stroke_width=5).move_to(c + RIGHT*1.2*s)
    folds = VGroup(*[ArcBetweenPoints(c + np.array([x*s, y*s, 0]), c + np.array([(x + 0.7)*s, (y + 0.2)*s, 0]), angle=-PI/2, color=CREAM, stroke_width=3)
                     for x, y in ((-2.3, 0.3), (-1.6, -0.5), (-2.0, -0.2), (0.4, 0.4), (1.1, -0.4), (0.7, -0.1))])
    sc.play(Create(L), Create(R), run_time=0.7); sc.play(LaggedStart(*[Create(f_) for f_ in folds], lag_ratio=0.1), run_time=0.6)
    rr = random.Random(3)
    junk = VGroup(*[Square(side_length=0.14*s, fill_color=YEL, fill_opacity=0.9, stroke_width=0).move_to(c + np.array([rr.uniform(-2.4, 2.4)*s, rr.uniform(-0.9, 0.9)*s, 0]))
                    for _ in range(26)])
    if mode == "clean":
        sc.play(LaggedStart(*[FadeIn(j_) for j_ in junk], lag_ratio=0.03), run_time=0.6)
        flows = VGroup(*[Line(c + np.array([-3.2*s, y*s, 0]), c + np.array([3.2*s, y*s, 0]), color=TEAL, stroke_width=4) for y in (-0.6, 0, 0.6)])
        sc.play(LaggedStart(*[ShowPassingFlash(f_.copy().set_stroke(width=8), time_width=0.4) for f_ in flows], lag_ratio=0.2),
                LaggedStart(*[j_.animate.shift(RIGHT*4*s).set_opacity(0) for j_ in junk], lag_ratio=0.02), run_time=2.0)
        sc.play(FadeIn(fit(T("WASHED OUT AT NIGHT", 34, TEAL, MEDIUM), w*0.8).move_to(z + DOWN*2.1), shift=UP*0.2), run_time=0.4)
    else:
        sc.play(LaggedStart(*[FadeIn(j_, scale=2) for j_ in junk], lag_ratio=0.08), run_time=2.2)
        sc.play(FadeIn(fit(T("NO NIGHT SHIFT · IT PILES UP", 34, CORAL, MEDIUM), w*0.85).move_to(z + DOWN*2.1), shift=UP*0.2), run_time=0.4)


# ======================= ГРАФИКИ ВЫПУСКА 7 v2 (лёгкие пояснения рядом с ведущим) =======================
def tpl_dopamine(sc, z, w, label=None, flag=False):
    """система награды: столбик дофамина растёт; flag=True — рядом поднимается красный флажок «ошибки не замечаешь»"""
    lab6(sc, z, w, label)
    s = min(1.0, w/7.0); c = z + DOWN*0.25 + LEFT*1.3*s
    tube = RoundedRectangle(corner_radius=0.32*s, width=0.95*s, height=3.4*s, stroke_color=CREAM, stroke_width=6).move_to(c)
    tr = ValueTracker(0.12)
    fill = always_redraw(lambda: RoundedRectangle(corner_radius=0.22*s, width=0.66*s, height=max(0.05, 3.1*s*tr.get_value()), fill_color=YEL, fill_opacity=1, stroke_width=0)
                         .move_to(tube.get_bottom() + UP*0.15*s, aligned_edge=DOWN))
    name = fit(T("DOPAMINE", 28, CREAM, MEDIUM), 2.4*s).next_to(tube, DOWN, buff=0.22)
    sc.play(Create(tube), FadeIn(name), run_time=0.5); sc.add(fill)
    ar = Arrow(c + RIGHT*1.0*s + DOWN*1.1*s, c + RIGHT*1.0*s + UP*1.3*s, buff=0, color=YEL, stroke_width=10, max_tip_length_to_length_ratio=0.18)
    sc.play(tr.animate.set_value(0.93), GrowArrow(ar), run_time=1.5, rate_func=rate_functions.ease_out_cubic)
    if not flag:
        words = VGroup(*[fit(T(t_, 30, c_, MEDIUM), 2.6*s) for t_, c_ in (("IMPULSIVE", YEL), ("EXCITED", YEL), ("RISKY", CORAL))])
        words.arrange(DOWN, buff=0.3, aligned_edge=LEFT).next_to(ar, RIGHT, buff=0.35)
        sc.play(LaggedStart(*[FadeIn(x_, shift=RIGHT*0.2) for x_ in words], lag_ratio=0.35), run_time=1.0)
    else:
        base = c + RIGHT*1.9*s + DOWN*1.5*s
        pole = Line(base, base + UP*3.0*s, color=CREAM, stroke_width=7)
        fl = Polygon(base + UP*3.0*s, base + UP*3.0*s + RIGHT*1.3*s + DOWN*0.35*s, base + UP*2.3*s, fill_color=CORAL, fill_opacity=1, stroke_width=0)
        sc.play(Create(pole), run_time=0.4); sc.play(FadeIn(fl, scale=0.4), run_time=0.4)
        sc.play(fl.animate.stretch(0.85, 0, about_point=base + UP*3.0*s), run_time=0.35, rate_func=there_and_back)
        sc.play(fl.animate.stretch(0.85, 0, about_point=base + UP*3.0*s), run_time=0.35, rate_func=there_and_back)

def tpl_hormones(sc, z, w, label=None):
    """гормоны голода: ГРЕЛИН («я голоден») растёт, ЛЕПТИН («я сыт») падает — исследование Spiegel 2004: +28% / −18%"""
    lab6(sc, z, w, label)
    base = z + DOWN*1.75; bw = min(1.35, w*0.2); gap = min(2.5, w*0.36); h0 = 1.6
    def bar(x, col):
        return Rectangle(width=bw, height=h0, fill_color=col, fill_opacity=1, stroke_width=0).move_to(base + RIGHT*x, aligned_edge=DOWN)
    ra, rb = bar(-gap/2, CORAL), bar(gap/2, TEAL)
    na = VGroup(fit(T("GHRELIN", 26, CREAM, MEDIUM), bw*1.9), fit(T("\"I'M HUNGRY\"", 20, GREY_B, MEDIUM), bw*1.9)).arrange(DOWN, buff=0.08).next_to(base + LEFT*gap/2, DOWN, buff=0.18)
    nb = VGroup(fit(T("LEPTIN", 26, CREAM, MEDIUM), bw*1.9), fit(T("\"I'M FULL\"", 20, GREY_B, MEDIUM), bw*1.9)).arrange(DOWN, buff=0.08).next_to(base + RIGHT*gap/2, DOWN, buff=0.18)
    sc.play(FadeIn(ra), FadeIn(rb), FadeIn(na), FadeIn(nb), run_time=0.6)
    sc.play(ra.animate.stretch_to_fit_height(h0*1.28).move_to(base + LEFT*gap/2, aligned_edge=DOWN),
            rb.animate.stretch_to_fit_height(h0*0.82).move_to(base + RIGHT*gap/2, aligned_edge=DOWN), run_time=1.2, rate_func=rate_functions.ease_out_back)
    ta = fit(T("+28%", 54, CORAL), bw*1.6).next_to(ra, UP, buff=0.15); tb = fit(T("−18%", 54, TEAL), bw*1.6).next_to(rb, UP, buff=0.15)
    aa = Arrow(ta.get_right() + RIGHT*0.1 + DOWN*0.2, ta.get_right() + RIGHT*0.1 + UP*0.45, buff=0, color=CORAL, stroke_width=8)
    ab = Arrow(tb.get_right() + RIGHT*0.1 + UP*0.2, tb.get_right() + RIGHT*0.1 + DOWN*0.45, buff=0, color=TEAL, stroke_width=8)
    sc.play(FadeIn(ta, scale=1.4), FadeIn(tb, scale=1.4), GrowArrow(aa), GrowArrow(ab), run_time=0.6)

def tpl_reality(sc, z, w, label=None, merged=False):
    """два круга — REAL и DREAM — съезжаются и перемешиваются: граница реальности плывёт"""
    lab6(sc, z, w, label)
    s = min(1.0, w/6.5); r = 1.25*s; c = z + DOWN*0.3
    a = Circle(radius=r, fill_color=TEAL, fill_opacity=0.55, stroke_color=TEAL, stroke_width=5).move_to(c + LEFT*1.6*s)
    b = Circle(radius=r, fill_color=PURP, fill_opacity=0.55, stroke_color=PURP, stroke_width=5).move_to(c + RIGHT*1.6*s)
    ta = fit(T("REAL", 34, TEAL), 1.6*s).next_to(a, UP, buff=0.2); tb = fit(T("DREAM", 34, PURP), 1.6*s).next_to(b, DOWN, buff=0.2)
    sc.play(FadeIn(a, scale=0.6), FadeIn(b, scale=0.6), FadeIn(ta), FadeIn(tb), run_time=0.6)
    d = 1.15*s if not merged else 1.45*s
    sc.play(VGroup(a, ta).animate.shift(RIGHT*d), VGroup(b, tb).animate.shift(LEFT*d), run_time=1.6, rate_func=rate_functions.ease_in_out_sine)
    q = fit(T("?", 90, YEL), 0.8).move_to(c)
    sc.play(FadeIn(q, scale=1.8), run_time=0.4)
    if merged:
        for _ in range(2): sc.play(Wiggle(VGroup(a, b), scale_value=1.04, rotation_angle=0.03*TAU), run_time=0.7)

def tpl_fiction(sc, z, w, label=None, who="JOHN"):
    """честная оговорка: Джон выдуман, факты — настоящие"""
    lab6(sc, z, w, label)
    s = min(1.0, w/6.5)
    p = person_icon(1.1*s, CREAM).move_to(z + UP*1.0 + LEFT*1.9*s)
    t1 = fit(T(who + " = FICTION", 46, CREAM), w*0.6).next_to(p, RIGHT, buff=0.35)
    ck = VMobject(stroke_color=YEL, stroke_width=12).set_points_as_corners([LEFT*0.35 + UP*0.02, DOWN*0.3, RIGHT*0.5 + UP*0.45]).scale(s).move_to(z + DOWN*0.8 + LEFT*1.9*s)
    t2 = VGroup(fit(T("EVERY FACT", 46, YEL), w*0.6), fit(T("= REAL RESEARCH", 46, YEL), w*0.6)).arrange(DOWN, buff=0.15, aligned_edge=LEFT).next_to(ck, RIGHT, buff=0.35)
    sc.play(FadeIn(p, shift=UP*0.2), FadeIn(t1, shift=RIGHT*0.2), run_time=0.6)
    sc.play(Create(ck), FadeIn(t2, shift=RIGHT*0.2), run_time=0.7)

def tpl_lifespan(sc, z, w, label=None, adult=False):
    """кривая дожития охотников-собирателей: резкий спад в детстве, ровно до ~40, потом вниз к 70"""
    lab6(sc, z, w, label)
    s = min(1.0, w/7.0); Wd, Hd = w*0.78, 3.2*s
    o = z + LEFT*Wd/2 + DOWN*1.6*s
    X = lambda a_: Wd*a_/80; Y = lambda p_: Hd*p_
    ax = VGroup(Line(o, o + RIGHT*Wd, color=GREY_B, stroke_width=4), Line(o, o + UP*Hd, color=GREY_B, stroke_width=4))
    tk = VGroup(*[fit(T(str(a_), 24, GREY_B, MEDIUM), 0.6).move_to(o + RIGHT*X(a_) + DOWN*0.35) for a_ in (0, 20, 40, 60, 80)])
    yl = fit(T("STILL ALIVE", 22, GREY_B, MEDIUM), 2.0).next_to(o + UP*Hd, UP, buff=0.12, aligned_edge=LEFT)
    xl = fit(T("AGE", 22, GREY_B, MEDIUM), 1.0).next_to(o + RIGHT*Wd, DOWN, buff=0.12)
    pts = [(0, 1.0), (1, 0.82), (5, 0.68), (15, 0.57), (25, 0.53), (40, 0.47), (50, 0.39), (60, 0.27), (70, 0.13), (80, 0.03)]
    cv = VMobject(color=TEAL, stroke_width=8).set_points_smoothly([o + RIGHT*X(a_) + UP*Y(p_) for a_, p_ in pts])
    sc.play(Create(ax), FadeIn(tk), FadeIn(yl), FadeIn(xl), run_time=0.4)
    sc.play(Create(cv), run_time=1.8, rate_func=rate_functions.ease_in_out_sine)
    if not adult:
        kid = Polygon(o, o + UP*Y(1.0), o + RIGHT*X(15) + UP*Y(0.57), o + RIGHT*X(15), fill_color=CORAL, fill_opacity=0.35, stroke_width=0)
        tx = fit(T("CHILDHOOD", 28, CORAL), 2.2).move_to(o + RIGHT*(X(16) + 1.1) + UP*Y(0.85))
        av = DashedLine(o + RIGHT*X(30), o + RIGHT*X(30) + UP*Hd*0.95, color=YEL, stroke_width=4)
        at = fit(T("AVERAGE ≈ 30", 30, YEL), w*0.35).next_to(av.get_top(), RIGHT, buff=0.15)
        sc.play(FadeIn(kid), FadeIn(tx), run_time=0.6); sc.play(Create(av), FadeIn(at), run_time=0.6)
    else:
        band = Rectangle(width=X(25), height=Hd, fill_color=TEAL, fill_opacity=0.15, stroke_width=0).move_to(o + RIGHT*X(27.5) + UP*Hd/2)
        old = Dot(o + RIGHT*X(65) + UP*Y(0.2), radius=0.14, color=YEL)
        ot = fit(T("60–70", 36, YEL), 1.8).next_to(old, UP + RIGHT*0.3, buff=0.15)
        bt = fit(T("FLAT UNTIL ~40", 26, TEAL), X(25) + 0.6).next_to(band.get_top(), DOWN, buff=0.15)
        sc.play(FadeIn(band), FadeIn(bt), run_time=0.6); sc.play(FadeIn(old, scale=2), FadeIn(ot), Flash(old, color=YEL), run_time=0.7)

def tpl_blank(sc, z, w, label=None):
    sc.wait(0.2)

TPL = {k[4:]: v for k, v in list(globals().items()) if k.startswith("tpl_")}


# ======================= ПЛАН ВЫПУСКА 7: (текст, эмоция, ведущий в кадре, действие, картинка) =======================
# "---" = конец раздела. X_ = 3D-сцена Blender (NIGHT), R_ = реальное видео Pixabay, остальное — графика Manim.
R_ = lambda q, cap=None: ("real", q, cap)
B_ = lambda text, sub=None, color=WHITE: ("big", dict(text=text, sub=sub, color=color))
Q_ = lambda text, sub=None: ("question", dict(text=text, sub=sub))
QC = lambda n, text: ("qcard", dict(n=n, text=text))
X_ = lambda scene, label=None, **k: ("b3d", dict(scene=scene, label=label, **k))
S_ = lambda scene, label=None, fb=None: ("b3d", dict(scene="sil_" + scene, label=label, fb=fb))   # бумажные силуэты (анимация в браузере)
WK = lambda hour, label=None, frm=None, day_text=None: ("week", dict(hour=hour, label=label, frm=frm, day_text=day_text))
G_ = lambda kind, **k: (kind, dict(k))                                                         # график Manim, ведущий стоит справа
_RAW = [
# ---- ХУК ----
("It's 3 a.m. on a Wednesday, and John is asking a coffee machine for advice.", "sly", 0, "idle", S_("coffee"), 70),
("He's not joking. He's whispering to it. And he's waiting for an answer.", "neutral", 0, "idle", S_("coffee"), 70),
("John hasn't slept in seventy hours. And if he can stay awake for four more days, he wins five thousand dollars.", "serious", 1, "nod", G_("week", hour=70, frm=0, label="$5,000 · 168 HOURS"), 70),
("By the end of this video, you'll know exactly what those seven days do to a human body. And honestly? You'll probably go to bed early tonight.", "sly", 1, "lean", R_("city night lights timelapse"), 70),
("But first, let's go back to Monday. Back when John still thought this was a great idea.", "neutral", 0, "idle", S_("photo"), 70),
"---",
# ---- ЗАВЯЗКА ----
("John is thirty-four. He runs dispatch for a delivery company in Phoenix, Arizona. Forty trucks, two phones, and one headset that never comes off.", "neutral", 0, "idle", R_("phoenix arizona city"), 0),
("He's also a dad. His daughter Mia is eight.", "calm", 0, "idle", S_("photo"), 0),
("And his wife Sarah, Mia's mom, is sick. Really sick. There's a treatment that could help, but the insurance company said no.", "serious", 0, "idle", S_("hospital"), 0),
("The hospital wants the money up front. And no matter how many times John does the math, they're five thousand dollars short.", "serious", 0, "idle", S_("hospital"), 0),
("So when the guys at work start joking about who could stay awake the longest, and the joke turns into a pool — a hundred bucks from every driver, five thousand dollars to anyone who makes it a full week without sleep — John doesn't laugh.", "neutral", 0, "idle", S_("bet"), 0),
("John raises his hand. A hundred and sixty-eight hours. How hard can it be?", "sly", 1, "nod", G_("week", hour=168, frm=0, label="168 HOURS"), 0),
"---",
# ---- ДЕНЬ 1 ----
("Monday, 8 a.m. Hour zero. And here's the thing nobody warns you about: the first day feels amazing.", "happy", 0, "idle", S_("euphoria"), 0),
("By the afternoon John has cleared a backlog that's been sitting there for a month. He's funny. He's fast. He feels like he's running on rocket fuel.", "happy", 0, "idle", S_("euphoria"), 8),
("And that's not just in his head. Well, it is — literally. When you skip sleep, your brain's reward system starts pumping out dopamine. People get more impulsive, more excited, more willing to take risks. It's a high.", "thinking", 1, "nod", G_("dopamine", label="REWARD SYSTEM"), 10),
("And that should be the first red flag. Because a brain that feels great is a brain that's stopped noticing its own mistakes.", "serious", 1, "lean", G_("dopamine", label="MISTAKES: UNNOTICED", flag=True), 12),
("At 1 a.m., seventeen hours in, John drives home for a shower. The light turns red. He brakes half a second late, just a little too far over the line.", "serious", 0, "idle", S_("redlight"), 17),
("Researchers in Australia tested this. After seventeen hours awake, people's reaction time and coordination looked like someone with a blood alcohol level of zero point zero five percent. In a lot of countries, that's already too drunk to drive.", "thinking", 1, "nod", G_("bac", upto=17, val="0.05%", label="17 HOURS AWAKE"), 17),
("John hasn't had a single drink. He's just tipsy. On nothing.", "sly", 1, "lean", R_("night driving car city"), 17),
"---",
# ---- ДЕНЬ 2 ----
("Tuesday morning. Twenty-four hours. Now the same tests look like zero point one percent. That's legally drunk in every U.S. state.", "serious", 1, "nod", G_("bac", upto=24, val="0.10%", label="24 HOURS AWAKE"), 24),
("The rocket fuel is gone. John is on his third coffee before nine, and it's doing nothing.", "neutral", 0, "idle", S_("cups"), 25),
("Then one of the drivers drops a stapler next to his desk. And John — nice, easygoing John — screams at him. In front of everyone.", "surprised", 0, "idle", S_("stapler"), 28),
("Here's what happened inside his head. Deep in your brain there's an alarm called the amygdala. Its job is to spot danger.", "thinking", 0, "idle", S_("alarm7"), 28),
("In a famous experiment at UC Berkeley, people who'd skipped one night of sleep looked at upsetting pictures, and their alarm fired about sixty percent harder than in people who had slept.", "serious", 1, "nod", G_("bars", label="ONE NIGHT WITHOUT SLEEP"), 29),
("Normally, the front of your brain calms the alarm down. Relax, it's a stapler. But without sleep, those two parts stop talking. The alarm rings, and nobody picks up.", "thinking", 0, "idle", S_("alarm7"), 30),
("That evening, Mia calls from the hospital. She wants to tell him that Mom smiled today. He snaps at her — not now, sweetie — and hangs up. He stares at the phone for a long time after that.", "serious", 0, "idle", S_("miacall"), 34),
("Then he eats two chocolate bars and a bag of chips he doesn't even like.", "neutral", 0, "idle", S_("vending"), 36),
("That's not weakness. After a short night, ghrelin, the hormone that says I'm hungry, goes up. Leptin, the one that says I'm full, goes down. In one study, people's cravings for sweet, salty, starchy food jumped by about a third. A tired brain wants the fastest fuel it can find.", "thinking", 1, "nod", G_("hormones", label="AFTER A SHORT NIGHT"), 38),
"---",
# ---- ДЕНЬ 3 ----
("Wednesday. Forty-eight hours. John starts losing time. He's looking at his screen. And then he's looking at his screen, and the clock says three seconds have passed that he doesn't remember.", "serious", 0, "idle", S_("blackout"), 48),
("Those are microsleeps. Parts of your brain switch off for a second or two, even with your eyes wide open. You don't feel them, and you can't stop them.", "thinking", 1, "nod", G_("micro", label="MICROSLEEP"), 50),
("At work, that's how a truck full of medical supplies ends up on the wrong side of town.", "neutral", 0, "idle", S_("route"), 54),
("On the highway, two seconds of that at sixty miles an hour is the length of a football field, with nobody driving.", "serious", 0, "idle", S_("car"), 58),
("Drowsy drivers cause tens of thousands of crashes in America every year.", "serious", 1, "idle", R_("highway night traffic"), 60),
("And there's something else going on that John can't feel at all. Your brain has a cleaning crew. When you sleep, the spaces between your brain cells open up, and fluid washes out the waste that piled up during the day, including proteins linked to Alzheimer's.", "thinking", 1, "nod", G_("glymph", label="THE NIGHT CLEANING CREW", mode="clean"), 62),
("Think of a city where the garbage trucks only run at night. Now take away the nights.", "neutral", 1, "idle", R_("garbage truck night"), 64),
("After two nights, the trash on John's streets is piling up.", "serious", 1, "lean", G_("glymph", label="DAY 3", mode="pile"), 66),
("And that's how we got to 3 a.m., and the coffee machine.", "sly", 0, "idle", S_("coffee"), 70),
"---",
# ---- ДЕНЬ 4 ----
("Thursday. Seventy-two hours. The pattern on John's wallpaper starts to breathe. The carpet crawls. He knows it isn't real. He's mostly sure.", "surprised", 0, "idle", S_("walls"), 72),
("This is where sleep loss stops being tiredness and turns into something else.", "serious", 1, "lean", G_("reality", label="REAL OR NOT?"), 74),
("In 1959, a New York radio DJ named Peter Tripp tried to stay awake for two hundred hours for charity, broadcasting live from a glass booth in Times Square.", "neutral", 0, "idle", S_("tripp", "PETER TRIPP · 1959"), 78),
("A few days in, he opened a drawer and saw it burst into flames. There was no fire.", "surprised", 0, "idle", S_("drawer"), 82),
("He saw mice and kittens running across the studio. He found spiders in his shoes.", "surprised", 1, "idle", R_("kittens playing"), 84),
("And near the end, when a doctor in a dark suit walked in, Tripp became convinced the man was an undertaker who'd come to bury him alive.", "serious", 0, "idle", S_("undertaker"), 88),
("He made it to two hundred and one hours. To be fair, doctors were also giving him stimulants by then, and they probably made it worse.", "thinking", 1, "nod", R_("times square new york night"), 90),
"---",
# ---- ДЕНЬ 5 ----
("Friday. Ninety-six hours. Now it's not the walls. It's John. His reflection seems to move a little late.", "serious", 0, "idle", S_("mirror"), 96),
("He forgets words halfway through sentences. He starts to think the guys at work are watching him, that they rigged the bet so he can't win.", "serious", 0, "idle", S_("mirror"), 98),
("Doctors who've studied long sleep loss say that around this point, it can start to look a lot like psychosis. Paranoia. Confusion. Losing track of what's real.", "serious", 1, "nod", G_("reality", label="PARANOIA · CONFUSION", merged=True), 100),
("In 1963, a seventeen-year-old named Randy Gardner stayed awake for eleven days straight, for his high school science fair.", "neutral", 0, "idle", S_("board", "RANDY GARDNER · 1963"), 104),
("At one point he became convinced he was Paul Lowe, a famous pro football player. Randy was a skinny kid.", "sly", 1, "idle", R_("american football game stadium"), 106),
("Near the end, a researcher asked him to count backward from one hundred by sevens. He stopped at sixty-five. When they asked why, he said he'd forgotten what he was doing.", "thinking", 0, "idle", S_("count"), 110),
("Friday night, Mia calls again. John watches the phone ring. He can't remember why he's supposed to pick up.", "serious", 0, "idle", S_("missed"), 114),
"---",
# ---- ДЕНЬ 6 ----
("Saturday. A hundred and twenty hours. It's a hundred degrees outside, and John is shivering under a jacket.", "surprised", 0, "idle", S_("shiver"), 120),
("Sleep isn't just for your brain. At night your body repairs tissue, balances hormones and keeps your temperature steady. Six nights without that, and everything falls behind at once. His hands shake. His immune system is running on fumes. A paper cut from Monday still hasn't healed.", "thinking", 1, "nod", G_("battery", pct=4, label="NIGHT REPAIRS: OFF"), 124),
("We actually know where this road ends. In the 1980s, scientists at the University of Chicago kept rats awake nonstop.", "serious", 0, "idle", S_("rats"), 128),
("Every single one of them died, somewhere between eleven and thirty-two days. And when they examined the bodies, there was no single cause. No one organ that failed. They died from not sleeping.", "serious", 1, "nod", G_("survival", label="RATS WITHOUT SLEEP"), 132),
("Quick reality check: John isn't real. Nobody gets to do this safely, and no ethics board would ever let scientists try it on a person. But every step John goes through comes from real people and real research.", "neutral", 1, "nod", G_("fiction"), 136),
"---",
# ---- ДЕНЬ 7 ----
("Sunday. Day seven. Hour one hundred and forty-four. The guys from work call him on video. They're laughing, but they also look a little scared of him. They hold the money up to the camera. Five thousand dollars. He did it.", "neutral", 0, "idle", S_("call"), 144),
("John drives — he really shouldn't be driving — straight to the hospital. He puts the money on the counter. Sarah's treatment starts tomorrow.", "calm", 0, "idle", S_("pay"), 146),
("Mia runs down the hallway and jumps into his arms.", "happy", 0, "idle", S_("hug"), 152),
("And then John sits down in a plastic chair in the hallway, just for a second…", "calm", 0, "idle", S_("chair"), 153),
("…and he's gone. Mid-sentence. Fourteen hours straight. He misses Sarah's first treatment. He misses Mia's goodnight. He misses the whole day he did all of this for.", "serious", 0, "idle", S_("chairfall"), 153),
("And honestly, that's the part that stings. He won the bet. He lost the week.", "serious", 1, "idle", G_("week", hour=153, frm=144, label="HE WON THE BET"), -1),
"---",
# ---- ФИНАЛ ----
("When he finally wakes up, there's a drawing taped to his chair. Three stick figures holding hands. And above it, in eight-year-old handwriting: Daddy, sleep more.", "calm", 0, "idle", S_("drawing"), -1),
("Because here's what was happening during those fourteen hours. John's brain was working the night shift. Washing out the waste. Going through everything that happened that week and deciding what to keep, and what to throw away.", "thinking", 0, "idle", S_("nightshift"), -1),
("Keep what matters. Toss the rest.", "calm", 0, "idle", S_("folders"), -1),
("Which is weirdly similar to how an AI learns. It tries something, gets feedback, and slowly keeps only what works.", "happy", 1, "nod", G_("loop", label="TRY · FEEDBACK · KEEP", items=("TRY", "FEEDBACK", "KEEP"), laps=1), -1),
("I made a whole video about that, with a dog learning tricks and a machine learning the exact same way. It's right here. Go watch it next.", "happy", 0, "idle", S_("endcard"), -1),
("And tonight, when you go to bed, you're not switching off. You're clocking in for the night shift.", "calm", 0, "idle", S_("endcard"), -1),
]
EP = os.environ.get("EPISODE", "7")                                          # номер выпуска: план и настройки берутся из epN.py (7 — встроенный)
if EP != "7": exec(open(os.path.join(INDIR, f"ep{EP}.py"), encoding="utf-8").read())
PLAN, SEC_END, HUDH = [], set(), []          # HUDH: часы без сна для шкалы в углу (−1 = шкалы нет)
for _x in _RAW:
    if _x == "---": SEC_END.add(len(PLAN) - 1)
    else: PLAN.append(_x[:5]); HUDH.append(_x[5] if len(_x) > 5 else (HUDH[-1] if HUDH else -1))
BROLL = globals().get("BROLL_EP") or {"coffee": "coffee machine night", "photo": "father daughter", "hospital": "hospital bed patient", "bet": "office coworkers laughing",
 "euphoria": "busy office typing", "redlight": "traffic light night", "cups": "coffee cups tired", "stapler": "angry man office", "alarm7": "brain scan",
 "miacall": "sad man phone", "vending": "vending machine", "blackout": "tired man computer night", "route": "delivery truck city", "car": "night driving",
 "walls": "psychedelic pattern", "tripp": "radio studio microphone", "drawer": "fire flames", "undertaker": "dark hallway", "mirror": "man mirror reflection",
 "board": "chalkboard classroom", "count": "chalkboard numbers", "missed": "phone ringing", "shiver": "man cold blanket", "rats": "laboratory rat",
 "call": "video call laptop", "pay": "hospital reception", "hug": "father hugging daughter", "chair": "hospital waiting room", "chairfall": "man sleeping chair",
 "drawing": "child drawing", "nightshift": "neurons brain", "folders": "office files", "dispatch": "dispatcher headset"}
_STOPW = set("the a an and or but of to in on at for with is are was were be been it its that this he she they his her their you your we our i not no just very really".split())
def _kwq(tx):                                                              # запасной запрос из самих слов фразы (для новых выпусков без словаря)
    ws = [w.strip(".,!?;:—…\"'").lower() for w in tx.split()]; ws = [w for w in ws if len(w) > 4 and w not in _STOPW and w.isalpha()]
    return " ".join(sorted(set(ws), key=lambda w: -len(w))[:2]) or None
for _k, (_tx, _em, _h, _act, _v) in enumerate(PLAN):
    if _v[0] == "b3d" and len(_tx.split()) >= 14 and not _v[1].get("fb") and _v[1]["scene"] not in globals().get("NOSTOCK_EP", ("sil_endcard", "sil_blackout", "sil_alarm7", "sil_nightshift", "sil_folders")):
        _v[1]["fb"] = BROLL.get(_v[1]["scene"][4:]) or _kwq(_tx)
print("Кадров в плане:", len(PLAN), "| реальных:", sum(1 for p in PLAN if p[4][0] == "real"), "| 3D:", sum(1 for p in PLAN if p[4][0] == "b3d"))

# ---------- 2. ОЗВУЧКА voice_v2 — НОВЫЙ СПОСОБ (выбран в тесте голосов, вариант 2) ----------
# Читаем абзацами по 3–6 кадров (живая интонация), длинный образец 25 сек, разные паузы, фон комнаты, студийная обработка.
# Где внутри абзаца начинается каждый кадр — находит whisper по словам.
MODAL_PY = r'''
# Голос «leo» (Orpheus) на видеокарте Modal — программа вызывает сама, по ключу из Kaggle Secrets
import modal
image = (modal.Image.debian_slim(python_version="3.11")
         .pip_install("torch==2.4.1", "transformers==4.46.3", "accelerate", "snac", "huggingface_hub", "numpy")
         .run_commands("python -c \"from huggingface_hub import snapshot_download as s; s('unsloth/orpheus-3b-0.1-ft'); s('hubertsiuzdak/snac_24khz')\""))
app = modal.App("oddly-voice", image=image)

@app.cls(gpu="T4", scaledown_window=240, timeout=1200)
class Voice:
    @modal.enter()
    def load(self):
        import torch
        from transformers import AutoTokenizer, AutoModelForCausalLM
        from snac import SNAC
        self.tok = AutoTokenizer.from_pretrained("unsloth/orpheus-3b-0.1-ft")
        self.m = AutoModelForCausalLM.from_pretrained("unsloth/orpheus-3b-0.1-ft", torch_dtype=torch.float16).cuda().eval()
        self.snac = SNAC.from_pretrained("hubertsiuzdak/snac_24khz").eval().cuda()

    @modal.method()
    def say(self, text: str, seed: int) -> bytes:
        import torch, numpy as np
        torch.manual_seed(seed)
        ids = self.tok("leo: " + text, return_tensors="pt").input_ids
        ids = torch.cat([torch.tensor([[128259]]), ids, torch.tensor([[128009, 128260]])], 1).cuda()
        with torch.no_grad():
            out = self.m.generate(ids, attention_mask=torch.ones_like(ids), max_new_tokens=int(400 + 110*len(text.split())), do_sample=True,
                                  temperature=0.55, top_p=0.9, repetition_penalty=1.1, eos_token_id=128258)[0]
        k = (out == 128257).nonzero(); row = out[k[-1].item() + 1:] if len(k) else out[ids.shape[1]:]
        row = row[row != 128258]; n = len(row)//7*7
        c = [t - 128266 for t in row[:n].tolist()]; cl = lambda x: max(0, min(4095, x)); l1, l2, l3 = [], [], []
        for i in range(n//7):
            g = c[7*i:7*i + 7]; l1.append(cl(g[0])); l2.append(cl(g[1] - 4096)); l3 += [cl(g[2] - 2*4096), cl(g[3] - 3*4096)]
            l2.append(cl(g[4] - 4*4096)); l3 += [cl(g[5] - 5*4096), cl(g[6] - 6*4096)]
        if not l1: return np.zeros(2400, np.float32).tobytes()
        with torch.no_grad(): a = self.snac.decode([torch.tensor(l).unsqueeze(0).cuda() for l in (l1, l2, l3)])
        return a.squeeze().float().cpu().numpy().astype(np.float32).tobytes()
'''
VOICE_PY = r'''
import os, sys, json, re, random, shutil, difflib, subprocess, torch, numpy as np, soundfile as sf
REF_IN, OUTD, LIMIT, TAG = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
TEMPO = 0.93          # 1.0 = как есть; меньше = медленнее (Джон: спокойнее, как рассказ друга)
os.makedirs(OUTD, exist_ok=True)
PL = json.load(open(os.path.join(OUTD, "..", "shots_plan.json")))
from transformers import pipeline
CUDA = torch.cuda.is_available()   # _remotevoice
asr = pipeline("automatic-speech-recognition", model="openai/whisper-small", device=(0 if CUDA else -1))
from transformers import AutoTokenizer, AutoModelForCausalLM
from snac import SNAC
if CUDA:
    snac = SNAC.from_pretrained("hubertsiuzdak/snac_24khz").eval().cuda()
    OREPO = "unsloth/orpheus-3b-0.1-ft"; otok = AutoTokenizer.from_pretrained(OREPO)
    try: om = AutoModelForCausalLM.from_pretrained(OREPO, dtype=torch.float16).cuda().eval()
    except TypeError: om = AutoModelForCausalLM.from_pretrained(OREPO, torch_dtype=torch.float16).cuda().eval()
    print("Голос: Orpheus «leo»", flush=True)
elif os.environ.get("MODAL_TOKEN_ID") and os.environ.get("MODAL_OK"):   # без своей видеокарты: тот же Orpheus «leo» на видеокарте Modal
    import modal
    VC = modal.Cls.from_name("oddly-voice", "Voice")()
    print("Голос: Orpheus «leo» на видеокарте Modal", flush=True)
else:                                                   # без видеокарты: тот же Orpheus «leo» на процессоре (llama.cpp, сжатая копия той же модели)
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "llama-cpp-python", "--prefer-binary", "--extra-index-url", "https://abetlen.github.io/llama-cpp-python/whl/cpu"])
    from huggingface_hub import hf_hub_download
    from llama_cpp import Llama
    snac = SNAC.from_pretrained("hubertsiuzdak/snac_24khz").eval()
    otok = AutoTokenizer.from_pretrained("unsloth/orpheus-3b-0.1-ft")
    LM = Llama(model_path=hf_hub_download("PkmX/orpheus-3b-0.1-ft-Q8_0-GGUF", "orpheus-3b-0.1-ft-q8_0.gguf"), n_ctx=8192, n_threads=os.cpu_count(), verbose=False)   # 8 бит: окончания слов чище, чем у 4-битной копии
    print("Голос: Orpheus «leo» на процессоре (llama.cpp)", flush=True)   # _cpuvoice
def _remote_say(text, seed):
    import time as _tm
    for _try in range(4):
        try:
            f = RC.predict(text, "leo", 0.55, 0.9, 1.1, int(min(2000, 400 + 110*len(text.split()))), api_name="/generate_speech")
            f = f[0] if isinstance(f, (list, tuple)) else f
            f = f.get("path", f) if isinstance(f, dict) else f
            a, sr = sf.read(f, dtype="float32")
            if a.ndim > 1: a = a.mean(1)
            if sr != 24000: a = np.interp(np.linspace(0, len(a) - 1, int(len(a)*24000/sr)), np.arange(len(a)), a).astype(np.float32)
            return a
        except Exception as e: print("   сервер озвучки:", str(e)[:200], flush=True); _tm.sleep(20)
    return np.zeros(2400, np.float32)
def say(text, seed):
    if not CUDA and "VC" in globals():
        for _try in range(4):
            try: return np.frombuffer(VC.say.remote(text, seed), dtype=np.float32).copy()
            except Exception as e: print("   Modal:", str(e)[:200], flush=True); import time as _t; _t.sleep(15)
        return np.zeros(2400, np.float32)
    if not CUDA:
        ids = [128259] + otok("leo: " + text).input_ids + [128009, 128260]; gen = []
        LM.reset()
        try: LM.set_seed(seed)
        except Exception: pass
        for tk in LM.generate(ids, temp=0.55, top_p=0.9, top_k=0, repeat_penalty=1.1):
            if tk == 128258 or len(gen) >= int(400 + 110*len(text.split())): break
            gen.append(tk)
        out = torch.tensor(ids + gen)
    else:
        torch.manual_seed(seed)
        ids = otok("leo: " + text, return_tensors="pt").input_ids
        ids = torch.cat([torch.tensor([[128259]]), ids, torch.tensor([[128009, 128260]])], 1).cuda()
        with torch.no_grad():
            out = om.generate(ids, attention_mask=torch.ones_like(ids), max_new_tokens=int(400 + 110*len(text.split())), do_sample=True,
                              temperature=0.55, top_p=0.9, repetition_penalty=1.1, eos_token_id=128258)[0]
    k = (out == 128257).nonzero(); row = out[k[-1].item() + 1:] if len(k) else out[(len(ids) if not CUDA else ids.shape[1]):]
    row = row[row != 128258]; n = len(row)//7*7
    c = [t - 128266 for t in row[:n].tolist()]; cl = lambda x: max(0, min(4095, x)); l1, l2, l3 = [], [], []
    for i in range(n//7):
        g = c[7*i:7*i + 7]; l1.append(cl(g[0])); l2.append(cl(g[1] - 4096)); l3 += [cl(g[2] - 2*4096), cl(g[3] - 3*4096)]
        l2.append(cl(g[4] - 4*4096)); l3 += [cl(g[5] - 5*4096), cl(g[6] - 6*4096)]
    if not l1: return np.zeros(2400, np.float32)
    with torch.no_grad(): a = snac.decode([(torch.tensor(l).unsqueeze(0).cuda() if CUDA else torch.tensor(l).unsqueeze(0)) for l in (l1, l2, l3)])
    return a.squeeze().float().cpu().numpy().astype(np.float32)
def trim(a):
    e = np.abs(a); thr = max(0.004, 0.012*e.max()); idx = np.where(np.convolve(e > thr, np.ones(480), "same") > 0)[0]     # мягче: тихие «с», «т», «д» в конце слов не режем
    if not len(idx): return a
    out = a[max(0, idx[0]-2400): idx[-1]+8400].copy(); f_ = min(len(out), 2400); out[-f_:] *= np.linspace(1, 0, f_)**0.5            # +0.35 c хвоста и плавное затухание
    return out
norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())
def bounds(ids, a):
    """где внутри абзаца начинается каждый кадр + доля узнанных слов"""
    a16 = np.interp(np.linspace(0, len(a) - 1, int(len(a)*16000/24000)), np.arange(len(a)), a).astype(np.float32)
    try: ch = asr({"raw": a16, "sampling_rate": 16000}, return_timestamps="word", generate_kwargs={"language": "en"}).get("chunks", [])
    except Exception as e: print("   whisper:", str(e)[:80]); ch = []
    words = [(c["text"], c["timestamp"][0], c["timestamp"][1]) for c in ch]
    pw, owner = [], []
    for j, i in enumerate(ids):
        for wd in PL[i]["text"].split():
            if norm(wd): pw.append(norm(wd)); owner.append(j)
    mt = {}
    for b in difflib.SequenceMatcher(None, pw, [norm(x[0]) for x in words], autojunk=False).get_matching_blocks():
        for q in range(b.size): mt[b.a + q] = b.b + q
    D = len(a)/24000; st = [0.0]
    for j in range(1, len(ids)):
        ks = [q for q, o in enumerate(owner) if o == j]; t = None
        for q in ks:
            if q in mt and words[mt[q]][1] is not None:
                t = float(words[mt[q]][1]) - 0.3*(q - ks[0])
                pe = mt.get(ks[0] - 1)
                if q == ks[0] and pe is not None and words[pe][2] is not None: t = (float(words[pe][2]) + t)/2
                else: t -= 0.08
                break
        if t is None: t = D*ks[0]/max(1, len(pw)) if ks else st[-1] + 0.5      # не нашёл — ставлю по доле слов
        st.append(max(st[-1] + 0.4, min(t, D - 0.3)))
    return st, len(mt)/max(1, len(pw))
# --- абзацы: подряд идущие кадры, ~38–55 слов; конец раздела всегда закрывает абзац ---
pars, cur, nw = [], [], 0
for i, s in enumerate(PL):
    k = len(s["text"].split())
    if cur and nw + k > 40: pars.append(cur); cur, nw = [], 0
    cur.append(i); nw += k
    if s.get("sec_end") or nw >= 28: pars.append(cur); cur, nw = [], 0
if cur: pars.append(cur)
print("Абзацев:", len(pars))
def feat(a):
    """громкость (95%), «яркость» голоса (крик = выше), и скачок громкости внутри абзаца"""
    n = 1024
    fr = np.lib.stride_tricks.sliding_window_view(a, n)[::512] if len(a) > n else np.pad(a, (0, n - len(a)))[None, :]
    rms = np.sqrt((fr**2).mean(1) + 1e-12); v = rms > 0.15*rms.max()
    rv = rms[v] if v.any() else rms
    sp = np.abs(np.fft.rfft(fr[v]*np.hanning(n), axis=1)) if v.any() else np.ones((1, n//2 + 1))
    fq = np.fft.rfftfreq(n, 1/24000); cen = float(np.median((sp*fq).sum(1)/(sp.sum(1) + 1e-9)))
    return float(np.percentile(rv, 95)/(np.median(rv) + 1e-9)), cen, float(np.median(rv))
def gen(pj, ids, seeds):
    text = " ".join(PL[i]["text"] for i in ids); exp = max(1.0, len(text.split())/2.6); out = []
    for sd in seeds:
        a = trim(say(text, sd)); d = len(a)/24000; st, score = bounds(ids, a)
        out.append(((0.55*exp <= d <= 1.8*exp + 1.0) and score >= 0.88, score - abs(d - exp)/exp, a, st))   # нужно узнать ≥88% слов, иначе дубль
    return out
# --- 1) озвучиваем все абзацы ---
RAW = {}
_SH = os.environ.get("VOICE_SHARD", "")                                  # «k/N»: этот поток озвучивает только свою часть абзацев
_SK, _SN = (int(_SH.split("/")[0]), int(_SH.split("/")[1])) if _SH else (0, 1)
for pj, ids in enumerate(pars):
    f, fj = os.path.join(OUTD, f"p{pj:03d}.wav"), os.path.join(OUTD, f"p{pj:03d}.json")
    if _SN > 1 and pj % _SN != _SK: continue
    if os.path.exists(f) and os.path.exists(fj): RAW[pj] = (sf.read(f)[0].astype(np.float32), json.load(open(fj))); continue
    best = None
    for tr in range(3):                                         # до 3 дублей: нормальная длина и все слова на месте
        ok, q, a, st = gen(pj, ids, [700 + pj + 131*tr])[0]
        if best is None or (ok, q) > best[:2]: best = (ok, q, a, st)
        if ok: break
    if len(best[2]) < 24000: raise SystemExit(f"!!! абзац {pj+1}: голос не сгенерировался (пусто) — останавливаюсь, чтобы не писать тишину")
    RAW[pj] = (best[2], best[3]); sf.write(f, best[2], 24000); json.dump(best[3], open(fj, "w"))
    print(f"  абзац {pj+1}/{len(pars)}: {len(ids)} кадров, {len(best[2])/24000:.1f} c", flush=True)
    if LIMIT and sum(len(x[0]) for x in RAW.values())/24000 > LIMIT: break
if _SN > 1: print(f"Поток озвучки {_SK + 1}/{_SN} готов: {len(RAW)} абзацев", flush=True); sys.exit(0)
# --- 2) контроль эмоций: ищем абзацы, где голос вдруг кричит / резко громче / «ярче» остальных, и переозвучиваем ---
F = {pj: feat(RAW[pj][0]) for pj in RAW}
med_c = float(np.median([x[1] for x in F.values()]))
def dev(fe): return max(fe[0]/3.2, fe[1]/(med_c*1.22))        # >1 = подозрение на крик или странную эмоцию
for rnd in range(2 if (CUDA or "VC" in globals()) else 0):
    badl = [pj for pj in RAW if dev(F[pj]) > 1.0]
    if not badl: break
    print(f"Контроль эмоций: странных абзацев {len(badl)} → переозвучиваю: {[b + 1 for b in badl]}", flush=True)
    for pj in badl:
        cands = gen(pj, pars[pj], [3000 + pj*7 + 977*k + 31*rnd for k in range(3)])
        cands = [c for c in cands if c[0]] or cands
        ok, q, a, st = min(cands, key=lambda c: dev(feat(c[2])))
        if dev(feat(a)) < dev(F[pj]):
            RAW[pj] = (a, st); F[pj] = feat(a)
            sf.write(os.path.join(OUTD, f"p{pj:03d}.wav"), a, 24000); json.dump(st, open(os.path.join(OUTD, f"p{pj:03d}.json"), "w"))
left = [pj + 1 for pj in RAW if dev(F[pj]) > 1.0]
print("Контроль эмоций: всё ровно" if not left else f"Контроль эмоций: остались чуть эмоциональные абзацы {left} (выровнены по громкости)")
# --- 3) собираем: каждый абзац выравниваем по громкости, между абзацами живые паузы ---
rng = random.Random(4); t, new, parts = 0.0, [], []
for pj in sorted(RAW):
    ids = pars[pj]; a, st = RAW[pj]
    a = np.clip(a*(0.08/(F[pj][2] + 1e-6)), -0.98, 0.98)
    try:                                                         # чуть медленнее речь (тот же тембр), метки кадров растягиваем так же
        _i, _o = os.path.join(OUTD, "_ts_in.wav"), os.path.join(OUTD, "_ts_out.wav"); sf.write(_i, a, 24000)
        if subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", _i, "-af", f"atempo={TEMPO}", "-ar", "24000", "-ac", "1", _o]).returncode == 0:
            a = sf.read(_o)[0].astype(np.float32); st = [x/TEMPO for x in st]
    except Exception as _e: print("   замедление не вышло:", str(_e)[:60])
    gap = 1.25 if PL[ids[-1]].get("sec_end") else rng.uniform(0.6, 0.95)   # живые паузы (длиннее — спокойнее темп)
    for j, i in enumerate(ids):
        ns = dict(PL[i]); ns["start"] = round(t + st[j], 3); ns["par_start"] = (j == 0); new.append(ns)
    t += len(a)/24000 + gap; parts += [a, np.zeros(int(gap*24000), np.float32)]
for k in range(len(new)): new[k]["end"] = new[k+1]["start"] if k + 1 < len(new) else round(t, 3)
y = np.concatenate(parts); y = y/(np.abs(y).max() + 1e-6)*0.9
room = np.convolve(np.random.default_rng(1).standard_normal(len(y)), np.ones(40)/40, "same")*0.0025   # фон комнаты вместо цифровой тишины
raw = os.path.join(OUTD, "_raw.wav"); sf.write(raw, (y + room).astype(np.float32), 24000)
fin = os.path.join(OUTD, "..", f"narration_{TAG}.wav")
AF = ("aresample=48000,highpass=f=70,equalizer=f=115:t=q:w=0.9:g=2.5,equalizer=f=320:t=q:w=1.3:g=-2,equalizer=f=3500:t=q:w=1.5:g=1,"
      "deesser=i=0.3:m=0.5:f=0.5,acompressor=threshold=-18dB:ratio=1.6:attack=15:release=350:makeup=1,aecho=0.85:0.3:24|41:0.035|0.02,loudnorm=I=-17:TP=-2:LRA=11")
AF0 = ("aresample=48000,highpass=f=75,equalizer=f=120:t=q:w=0.9:g=3,equalizer=f=320:t=q:w=1.2:g=-3,equalizer=f=4800:t=q:w=1.2:g=2.5,"
       "acompressor=threshold=-18dB:ratio=1.6:attack=15:release=350:makeup=1,loudnorm=I=-17:TP=-2:LRA=11")
if subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", AF, "-ar", "48000", "-ac", "1", fin]).returncode != 0:
    if subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", AF0, "-ar", "48000", "-ac", "1", fin]).returncode != 0: shutil.copy(raw, fin)
json.dump(new, open(os.path.join(OUTD, "..", f"shots_{TAG}.json"), "w"), ensure_ascii=False, indent=1)
print("Озвучка готова:", round(t, 1), "сек")
'''
plan_json = [dict(text=tx, emotion=em, host=bool(h), act=act, caption=(v[1].get("text") if v[0] == "big" else ""), sec_end=(k in SEC_END))
             for k, (tx, em, h, act, v) in enumerate(PLAN)]
json.dump(plan_json, open(os.path.join(WORK, "shots_plan.json"), "w"), ensure_ascii=False, indent=1)
NARR_NEW = files("narration_john.wav"); SHOTS_NEW = files("shots_john.json")
if NARR_NEW and SHOTS_NEW:
    NARR_NEW, SHOTS_NEW = NARR_NEW[0], SHOTS_NEW[0]; print("Беру готовую озвучку выпуска 7 из Input")
    _cl = [d for d in glob.glob(os.path.join(INDIR, "**", "clips_john"), recursive=True) if os.path.isdir(d)]
    if _cl:                                                       # готовые сцены прошлого запуска → не рендерим заново, только сборка
        import shutil; os.makedirs(os.path.join(WORK, "clips_john"), exist_ok=True); _n = 0
        for _f in glob.glob(os.path.join(_cl[0], "*.mp4")):
            _t = os.path.join(WORK, "clips_john", os.path.basename(_f))
            if not os.path.exists(_t): shutil.copy(_f, _t); _n += 1
        print(f"Беру готовые сцены из Input: {_n} шт. (3D заново не рендерится)")
else:
    _TG = "john" if not SECONDS else "test"                       # проба и полное видео — разные файлы озвучки (проба не подменит полное)
    NARR_NEW, SHOTS_NEW = os.path.join(WORK, f"narration_{_TG}.wav"), os.path.join(WORK, f"shots_{_TG}.json")
    if not os.path.exists(NARR_NEW):
        print("Озвучиваю голосом Orpheus «leo» (30–60 минут)…", flush=True)
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "snac", "accelerate", "soundfile", "gradio_client"])
        open(os.path.join(WORK, "_voice.py"), "w").write(VOICE_PY)
        if subprocess.run("nvidia-smi", shell=True, capture_output=True).returncode != 0:      # своей видеокарты нет → пробуем Modal
            try:
                from kaggle_secrets import UserSecretsClient as _U
                os.environ["MODAL_TOKEN_ID"] = _U().get_secret("MODAL_TOKEN_ID"); os.environ["MODAL_TOKEN_SECRET"] = _U().get_secret("MODAL_TOKEN_SECRET")
            except Exception as _e: print("Ключей Modal в Secrets нет:", str(_e)[:120])
            if os.environ.get("MODAL_TOKEN_ID"):
                subprocess.run([sys.executable, "-m", "pip", "install", "-q", "modal"])
                open(os.path.join(WORK, "modal_voice.py"), "w").write(MODAL_PY)
                _md = subprocess.run([sys.executable, "-m", "modal", "deploy", os.path.join(WORK, "modal_voice.py")], capture_output=True, text=True)
                print("Modal:", "готов" if _md.returncode == 0 else "не запустился", (_md.stdout + _md.stderr)[-800:], flush=True)
                if _md.returncode == 0: os.environ["MODAL_OK"] = "1"
        _vr = subprocess.run([sys.executable, os.path.join(WORK, "_voice.py"), "orpheus", os.path.join(WORK, "voice_john"), str(SECONDS or 0), _TG], capture_output=True, text=True)   # _vlog
        print((_vr.stdout or "")[-2500:], (_vr.stderr or "")[-2500:], flush=True)
    if os.environ.get("VOICE_SHARD"): print("Поток озвучки закончил — дальше собирает главный запуск"); sys.exit(0)
    if not os.path.exists(NARR_NEW): raise SystemExit("!!! Озвучка не получилась — пришли мне последние строки вывода")
SH = json.load(open(SHOTS_NEW))
if SECONDS: SH = [s for s in SH if float(s["start"]) < SECONDS - 0.5]; SH[-1]["end"] = min(SECONDS, float(SH[-1]["end"]))
FULL_RUN = not SECONDS
SECONDS = float(SH[-1]["end"])
DUR = [float(s["end"]) - float(s["start"]) for s in SH]
if VERT:
    def _find(key):
        k_ = [k for k, s_ in enumerate(SH) if key.lower() in str(s_["text"]).lower()]
        if not k_: raise SystemExit("!!! шортс: не нашёл фразу «" + key + "» в озвучке")
        return k_[0]
    VK0, VK1 = _find(VERT["first"]), _find(VERT["last"])
    VT0, VT1 = float(SH[VK0]["start"]), float(SH[VK1]["end"])
    print(f"Шортс «{VERT['name']}»: кадры {VK0}–{VK1}, {VT0:.1f}–{VT1:.1f} c ({VT1 - VT0:.1f} c)", flush=True)
HOST = [bool(s.get("host")) for s in SH]

# ---------- РЕЖИССЁР: каждый раз по-разному ставит героя, двигает камеру и меняет переходы (чтобы монтаж не был шаблонным) ----------
TEXTY = {"big", "question", "qcard", "title", "frost", "blank"}
SPOT, HSIZE = [], []
_rr = random.Random(21); _side = "L"; _hc = 0; _realc = 0
for k in range(len(SH)):
    vk = PLAN[k][4][0] if k < len(PLAN) else "big"
    emo = str(SH[k].get("emotion", "")).lower()
    if HOST[k]:
        _hc += 1
        if _hc % 2 == 1 and _rr.random() < 0.75: _side = "R" if _side == "L" else "L"     # герой перелетает на другую сторону
        SPOT.append("R"); HSIZE.append(0.74)                                          # ведущий всегда справа, в полный рост, рядом с графиком
    elif vk == "real":
        _realc += 1
        if True:                   # герой-комментатор в углу поверх реального видео
            SPOT.append("CR"); HSIZE.append(0.5)
        else: SPOT.append(None); HSIZE.append(1.0)
    else: SPOT.append(None); HSIZE.append(1.0)
if VERT:
    SPOT = ["B"]*len(SH); HSIZE = [0.78]*len(SH)
def ZW(i):
    if VERT: return (UP*1.3, 7.3)
    s_ = SPOT[i] if i < len(SPOT) else None
    return (RIGHT_ZONE, 6.2) if s_ == "L" else ((LEFT_ZONE, 6.2) if s_ == "R" else (ORIGIN, 12.8))
TRANS = []
for k in range(len(SH)):
    if k == 0: TRANS.append("cut")
    elif SH[k-1].get("sec_end"): TRANS.append("glitch")                                                  # новый день — глитч
    elif SH[k].get("par_start", True): TRANS.append("dissolve")
    else: TRANS.append("quick")
CAM = []
for k in range(len(SH)):
    vk = PLAN[k][4][0] if k < len(PLAN) else "big"
    words = len(str(PLAN[k][4][1].get("text", "")).split()) if (k < len(PLAN) and vk in ("big", "frost")) else 0
    if 0 < words <= 3: CAM.append(("punch", 0.05))                                       # короткая фраза — резкий наезд
    else: CAM.append((("in", "out", "in_r", "out_l")[k % 4], 0.035 if vk == "real" else 0.02))
print("Режиссёр: герой слева", SPOT.count("L"), "| справа", SPOT.count("R"), "| в углу поверх видео", SPOT.count("CL") + SPOT.count("CR"),
      "| переходов-разделов", sum(1 for x in TRANS if x in ("push", "zoom", "push_up")))
SPEC, REAL = {}, {}
for k, (tx, em, h, act, v) in enumerate(PLAN[:len(SH)]):
    if v[0] == "real": REAL[k] = (v[1], v[2])
    else: SPEC[k] = (v[0], v[1])
print("Кадров:", len(SH), "| реальных:", len(REAL), "| с героем:", sum(HOST), "| длина:", round(SECONDS), "сек")

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
def http_get(url, path=None, timeout=60):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r: data = r.read()
    if path: open(path, "wb").write(data); return path
    return data

# ---------- КОНТРОЛЬ КАЧЕСТВА: нейросеть, которая смотрит картинки (Qwen2.5-VL) — проверяет сток, 3D и лица ведущего ----------
VLM_PY = r'''
import sys, json, torch
from PIL import Image
from transformers import AutoProcessor
try: from transformers import AutoModelForImageTextToText as AM
except Exception: from transformers import Qwen2_5_VLForConditionalGeneration as AM
VID = "Qwen/Qwen2.5-VL-3B-Instruct"
proc = AutoProcessor.from_pretrained(VID, min_pixels=256*28*28, max_pixels=640*28*28)
import os as _os
DEV = "cuda" if torch.cuda.is_available() else "cpu"; DT = torch.float16 if DEV == "cuda" else torch.float32   # _cpuvlm
if DEV == "cpu": torch.set_num_threads(max(1, (_os.cpu_count() or 4)))
try: m = AM.from_pretrained(VID, dtype=DT).to(DEV).eval()
except TypeError: m = AM.from_pretrained(VID, torch_dtype=DT).to(DEV).eval()
print("Проверка нейросетью на:", DEV, (_os.cpu_count() or 0), "ядер", flush=True)
items = json.load(open(sys.argv[1])); out = {}
for it in items:
    try:
        img = Image.open(it["image"]).convert("RGB"); img.thumbnail((896, 896))
        msgs = [{"role": "user", "content": [{"type": "image", "image": img}, {"type": "text", "text": it["q"]}]}]
        text = proc.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        inp = proc(text=[text], images=[img], return_tensors="pt").to(DEV)
        with torch.no_grad(): o = m.generate(**inp, max_new_tokens=6, do_sample=False)
        ans = proc.batch_decode(o[:, inp["input_ids"].shape[1]:], skip_special_tokens=True)[0].strip()
    except Exception as ex: ans = "ERR " + str(ex)[:60]
    out[it["key"]] = ans; print("  QA", it["key"], "→", ans, flush=True)
json.dump(out, open(sys.argv[2], "w"))
'''
QA_LOG = []
def vlm(items, what=""):
    """items: [{key, image, q}] → {key: ответ}. Если модель не запустилась — None (проверка пропускается, сборка идёт дальше)."""
    if not items: return {}
    if os.environ.get("QA_LITE"): print(f"Проверка Qwen ({what}) пропущена на процессоре — силуэты проверены по кадрам, сток проверяет CLIP", flush=True); return None
    jf, of = os.path.join(WORK, "_vlm_in.json"), os.path.join(WORK, "_vlm_out.json")
    json.dump(items, open(jf, "w")); open(os.path.join(WORK, "_vlm.py"), "w").write(VLM_PY)
    if os.path.exists(of): os.remove(of)
    print(f"Контроль качества нейросетью: {what} ({len(items)} картинок)…", flush=True)
    _qr = subprocess.run([sys.executable, os.path.join(WORK, "_vlm.py"), jf, of], env=dict(os.environ, CUDA_VISIBLE_DEVICES="0"), capture_output=True, text=True)
    print((_qr.stdout or "")[-3000:], ("" if os.path.exists(of) else (_qr.stderr or "")[-1500:]), flush=True)
    if not os.path.exists(of): print("!!! модель проверки не запустилась — этот шаг без проверки"); return None
    res = json.load(open(of))
    for k_, v_ in res.items(): QA_LOG.append([what, k_, v_])
    return res
def vscore(ans):
    m_ = re.search(r"\d+", str(ans or "")); return int(m_.group()) if m_ else -1

USED_V, LIC = set(), []
STOCK_PH = sorted(f for f in files("*.jpg", "*.jpeg", "*.png") if "stock" in f.lower())
CLIP_PY = r'''
import sys, json, io, urllib.request, torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor
mode, data = sys.argv[1], json.load(open(sys.argv[2])); out = {}
MID = "openai/clip-vit-large-patch14"                     # большая модель — понимает картинку гораздо точнее
DEV = "cuda" if torch.cuda.is_available() else "cpu"   # _cpuok
m = CLIPModel.from_pretrained(MID, torch_dtype=(torch.float16 if DEV == "cuda" else torch.float32)).to(DEV).eval(); p = CLIPProcessor.from_pretrained(MID)
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"}
NEG = ["abstract animated motion graphics", "flying hearts, sparkles, confetti or particles", "a cartoon, illustration or 3D render",
       "text, a title card or a logo", "a slideshow or collage of photos", "a green screen background",
       "an object isolated on a plain white background", "a blurry dark empty frame", "a random unrelated scene"]
def score(ims, q):
    texts = [f"a photo of {q}", f"a real video frame showing {q}"] + NEG
    with torch.no_grad():
        inp = p(text=texts, images=ims, return_tensors="pt", padding=True, truncation=True).to(DEV)
        if DEV == "cuda": inp["pixel_values"] = inp["pixel_values"].half()
        pr = m(**inp).logits_per_image.float().softmax(dim=1).cpu().numpy()
    return pr[:, 0] + pr[:, 1]
def load(src):
    if src.startswith("http"): return Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(src, headers=UA), timeout=20).read())).convert("RGB")
    return Image.open(src).convert("RGB")
for item in data:
    if mode == "thumbs":                                   # шаг 1: по превью выбираем до 3 кандидатов
        ims, ids = [], []
        for c in item["cands"]:
            try: ims.append(load(c["thumb"])); ids.append(c["id"])
            except Exception: pass
        if not ims: out[str(item["i"])] = []; continue
        sc_ = score(ims, item["query"])
        rank = sorted([(float(v), h) for v, h in zip(sc_, ids) if v >= 0.45], reverse=True)[:6]
        out[str(item["i"])] = [h for v, h in rank]
        print(f"  кадр {item['i']} «{item['query']}»: кандидатов {len(rank)}" + (f", лучший {rank[0][0]:.2f}" if rank else " — нарисую вместо стока"), flush=True)
    else:                                                  # шаг 2: проверяем 3 кадра из того самого куска, который попадёт в видео
        ims = []
        for f in item["frames"]:
            try: ims.append(load(f))
            except Exception: pass
        if not ims: out[item["key"]] = [0.0, 0.0]; continue
        sc_ = score(ims, item["query"]); out[item["key"]] = [float(sc_.min()), float(sc_.mean())]
json.dump(out, open(sys.argv[3], "w"))
'''
if not PIXABAY_KEY:                                            # ключ можно хранить в Kaggle Secrets — тогда он не стирается при замене кода
    try:
        from kaggle_secrets import UserSecretsClient; PIXABAY_KEY = UserSecretsClient().get_secret("PIXABAY_KEY") or ""
    except Exception: pass
print("Ключ Pixabay:", "есть" if PIXABAY_KEY else "!!! НЕТ — реальных видео не будет (вставь ключ в 3-ю строку или в Add-ons → Secrets)")
REAL_SRC = {}
BKQ = {i: (p_["fb"], None) for i, (k_, p_) in SPEC.items() if k_ == "b3d" and p_.get("fb")}   # запасной сток для 3D-кадров
ALLQ = dict(REAL); ALLQ.update(BKQ)
def NEED(i): return 1 if DUR[i] <= 4.2 else min(4, int(math.ceil(DUR[i]/3.2)))
TRIED = set()
def pick_real():
    """строгая проверка: 1) только настоящие съёмки (без анимаций) 2) большая нейросеть CLIP по превью 3) ещё раз по 3 кадрам из того куска, что попадёт в видео"""
    if not PIXABAY_KEY or not REAL: return
    if not VERT and all(os.path.exists(os.path.join(WORK, "clips_john", f"s{i:03d}.mp4")) for i in REAL): return   # всё готово — CLIP/видеокарта не нужны
    import urllib.parse
    items, meta = [], {}
    for i, (q, cap) in ALLQ.items():
        if VERT and not (VK0 <= i <= VK1): continue                     # шортс: сток только для своего куска
        need = min(DUR[i], 4.2) + 0.6; cands = []
        for qq in (q, " ".join(q.split()[:2])):
            try: hits = json.loads(http_get("https://pixabay.com/api/videos/?" + urllib.parse.urlencode(
                    {"key": PIXABAY_KEY, "q": qq, "per_page": 20, "safesearch": "true", "video_type": "film"}))).get("hits", [])
            except Exception as ex: print("  Pixabay:", str(ex)[:80]); hits = []
            for h in hits:
                if h["id"] in meta or h.get("duration", 0) < need: continue
                v = h["videos"].get("large") if h["videos"].get("large", {}).get("url") else h["videos"].get("medium")
                if not v or not v.get("url"): continue
                th = v.get("thumbnail") or h["videos"].get("medium", {}).get("thumbnail") or h["videos"].get("tiny", {}).get("thumbnail")
                if not th: continue
                meta[h["id"]] = dict(url=v["url"], dur=float(h.get("duration", 0)), page=h.get("pageURL", ""), user=h.get("user", ""), q=qq)
                cands.append(dict(id=h["id"], thumb=th))
            if len(cands) >= 8: break
        items.append(dict(i=i, query=q, text=SH[i]["text"], cands=cands[:14]))
    jf, of = os.path.join(WORK, "_cands.json"), os.path.join(WORK, "_choice.json")
    json.dump(items, open(jf, "w")); open(os.path.join(WORK, "_clip.py"), "w").write(CLIP_PY)
    print("Проверка реальных видео, шаг 1 (превью)…")
    subprocess.run([sys.executable, os.path.join(WORK, "_clip.py"), "thumbs", jf, of])
    if not os.path.exists(of): print("!!! проверка CLIP не запустилась — реальные видео не вставляю, нарисую сцены"); return
    rank = json.load(open(of)); fdir = os.path.join(WORK, "_frames"); os.makedirs(fdir, exist_ok=True)
    qmap = {it["i"]: it["query"] for it in items}
    for rnd in range(6):                                   # до 6 кандидатов на кадр: проверяем по очереди
        todo = []
        for i in ALLQ:
            if len(REAL_SRC.get(i, [])) >= NEED(i): continue
            lst = [h for h in rank.get(str(i), []) if h not in USED_V and (i, h) not in TRIED]
            if not lst: continue
            hid = lst[0]; TRIED.add((i, hid)); mt = meta[hid]; pth = os.path.join(WORK, "vid", f"pix_{hid}.mp4"); os.makedirs(os.path.dirname(pth), exist_ok=True)
            try:
                if not os.path.exists(pth): http_get(mt["url"], pth, 240)
            except Exception: continue
            dseg = DUR[i]/NEED(i); off = max(0.0, min(2.0, (mt["dur"] - dseg - 0.4)/2)); fr_ = []
            for k, tt in enumerate((off + 0.15, off + dseg/2, off + max(0.3, dseg - 0.15))):
                fp = os.path.join(fdir, f"{i}_{hid}_{k}.jpg")
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{tt:.2f}", "-i", pth, "-frames:v", "1", "-vf", "scale=448:-2", fp])
                if os.path.exists(fp): fr_.append(fp)
            todo.append(dict(key=f"{i}_{hid}", i=i, hid=hid, off=off, pth=pth, query=qmap[i], frames=fr_))
        if not todo: break
        jf2, of2 = os.path.join(WORK, "_frames.json"), os.path.join(WORK, "_frames_out.json")
        json.dump(todo, open(jf2, "w"))
        print(f"Проверка реальных видео, шаг 2 (3 кадра из нужного куска), круг {rnd + 1}: {len(todo)} видео…")
        subprocess.run([sys.executable, os.path.join(WORK, "_clip.py"), "frames", jf2, of2])
        res = json.load(open(of2)) if os.path.exists(of2) else {}
        good = [it for it in todo if res.get(it["key"], [0.0, 0.0])[0] >= 0.40 and res.get(it["key"], [0.0, 0.0])[1] >= 0.55]
        vq = [dict(key=it["key"], image=it["frames"][len(it["frames"])//2], q=(f"Does this image show {it['query']}? Answer YES or NO.")) for it in good if it["frames"]]
        vres = vlm(vq, f"сток, круг {rnd + 1}")
        for it in todo:
            mn, mean = res.get(it["key"], [0.0, 0.0]); v_ = (vres or {}).get(it["key"], "YES" if vres is None else "NO")
            ok = it in good and str(v_).upper().startswith("YES") and it["hid"] not in USED_V
            print(f"  кадр {it['i']} «{it['query']}»: CLIP {mn:.2f}/{mean:.2f}, нейросеть: {v_}", "✓" if ok else "✗", flush=True)
            if ok:
                mt = meta[it["hid"]]; USED_V.add(it["hid"]); LIC.append([mt["q"], mt["page"], mt["user"]]); REAL_SRC.setdefault(it["i"], []).append((it["pth"], it["off"]))
    print("Реальных видео прошло проверку:", sum(1 for i in REAL if i in REAL_SRC), "из", len(REAL), "| запасной сток для 3D:", sum(1 for i in BKQ if i in REAL_SRC), "из", len(BKQ))
def _dur(p_):
    try: return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p_], capture_output=True, text=True).stdout.strip())
    except Exception: return 99.0
def _pieces(srcs, need):
    """каждый кусок берётся только из реально существующих секунд ролика; нехватку закрываем замедлением (≤1.7×), а не повтором или стоп-кадром"""
    n = len(srcs); d = need/n; av = [max(0.5, min(d, _dur(s_) - o_ - 0.1)) for s_, o_ in srcs]; k = min(1.7, max(1.0, need/sum(av)))
    return [(s_, o_, a_, k) for (s_, o_), a_ in zip(srcs, av)]
def real_clip(i, out):
    if i not in REAL_SRC: return False                                  # не прошло проверку → нарисованный кадр
    P_ = _pieces(REAL_SRC[i][:NEED(i)], DUR[i] + 0.4); n = len(P_)
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for src, off, a_, k_ in P_: cmd += ["-ss", f"{off:.2f}", "-t", f"{a_:.2f}", "-i", src]
    vf = lambda k_: f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setpts={k_:.3f}*(PTS-STARTPTS),fps={FPS},eq=contrast=1.05:saturation=1.0,setsar=1"
    fc = ";".join(f"[{k}:v]{vf(P_[k][3])}[v{k}]" for k in range(n)) + ";" + "".join(f"[v{k}]" for k in range(n)) + f"concat=n={n}:v=1:a=0[o]"
    cmd += ["-filter_complex", fc, "-map", "[o]", "-an", "-pix_fmt", "yuv420p", out]
    return subprocess.run(cmd).returncode == 0 and os.path.exists(out)

def make_scene(i):
    def _short(tx):
        first = re.split(r"(?<=[.?!])\s+", str(tx).strip())[0].rstrip(".")
        wds = first.split(); return (" ".join(wds) if len(wds) <= 7 else " ".join(wds[:5]) + "…").upper()
    alt = ("big", dict(text=(REAL[i][1] if i in REAL and REAL[i][1] else (_short(SH[i]["text"]) if i in REAL else str(SH[i].get("caption", "")).upper()))))
    kind, params = SPEC.get(i, alt)
    if kind == "b3d": kind, params = "big", dict(text=params.get("label") or _short(SH[i]["text"]), color=YEL)
    class Gen(Base):
        IDX = i
        def construct(self):
            z, w = ZW(i)
            try: TPL[kind](self, z, w, **params)
            except Exception as e:
                print(f"  кадр {i}: шаблон {kind} упал ({type(e).__name__}: {str(e)[:90]}) — ставлю текст")
                self.clear(); tpl_big(self, z, w, text=str(SH[i].get("caption", "") or "").upper() or " ")
            self.finish()
    Gen.__name__ = f"G{i:03d}"
    return Gen

# ---------- 4. рендер всех сцен (готовые пропускаются — можно перезапускать) ----------
CUSTOM = []
class Fallback(Base):
    IDX = 0
    def construct(self):
        z, w_ = ZW(self.IDX)
        tpl_big(self, z, w_, text=str(SH[self.IDX].get("caption", "") or " ").upper()); self.finish()
# ---------- 3D-СЦЕНЫ: Blender на видеокарте, низкополигональный мир ----------
B3D_PY = r'''
import bpy, mathutils, math, random, sys, json, os, traceback
JOBS = json.load(open(sys.argv[sys.argv.index("--") + 1]))
PAL = dict(sky=(0.55, 0.78, 0.95), grass=(0.42, 0.72, 0.36), skin=(0.98, 0.76, 0.6), shirt=(0.95, 0.42, 0.36), shirt2=(0.3, 0.55, 0.9),
           pants=(0.2, 0.27, 0.45), hair=(0.25, 0.16, 0.1), tree=(0.25, 0.6, 0.35), trunk=(0.45, 0.3, 0.2), dark=(0.05, 0.05, 0.07),
           white=(0.97, 0.97, 0.95), ocean=(0.18, 0.45, 0.85), land=(0.35, 0.7, 0.35), metal=(0.8, 0.82, 0.86), panel=(0.15, 0.3, 0.7),
           signal=(1.0, 0.8, 0.25), roof=(0.85, 0.35, 0.3), wall=(0.98, 0.9, 0.75), space=(0.03, 0.04, 0.1), dog=(0.86, 0.6, 0.3),
           dogl=(0.97, 0.88, 0.72), husky=(0.62, 0.64, 0.68), snow=(0.92, 0.95, 1.0), treat=(1.0, 0.75, 0.2), green=(0.2, 0.9, 0.4),
           red=(0.95, 0.25, 0.25), machine=(0.16, 0.42, 0.45), knob=(0.9, 0.9, 0.92), floor=(0.85, 0.7, 0.5), kwall=(0.95, 0.88, 0.78),
           wood=(0.6, 0.4, 0.25), board1=(0.93, 0.88, 0.78), board2=(0.35, 0.25, 0.2), rack=(0.12, 0.13, 0.16), blue=(0.3, 0.6, 1.0),
           horse=(0.55, 0.35, 0.2), mane=(0.2, 0.12, 0.08), book1=(0.85, 0.3, 0.3), book2=(0.3, 0.5, 0.85), book3=(0.95, 0.75, 0.3),
           book4=(0.4, 0.75, 0.45), ball=(0.95, 0.3, 0.2), door=(0.55, 0.35, 0.22))
sc = None; MATS = {}; VERTJ = False; LENSK = 1.0; STYLE = "night"; CAMOBJ = None; FOCUS = None
NAVY, TEALc, YELc, CORALc, PURPc, CREAMc = (0.03, 0.05, 0.12), (0.12, 0.62, 0.58), (0.95, 0.72, 0.25), (0.93, 0.40, 0.33), (0.22, 0.16, 0.36), (0.96, 0.93, 0.86)
STYLES = {
 "night": dict(sky=(0.012, 0.032, 0.022), sky_s=0.7, sun=(0.55, 0.65, 1.0), sun_e=1.6, rim=(1.0, 0.7, 0.4), rim_e=900,
               pal=dict(grass=(0.06, 0.13, 0.17), tree=(0.08, 0.35, 0.36), trunk=(0.15, 0.1, 0.1), shirt=CORALc, shirt2=TEALc, pants=(0.1, 0.12, 0.25),
                        dog=YELc, dogl=(1.0, 0.9, 0.7), floor=(0.07, 0.11, 0.09), kwall=(0.1, 0.16, 0.13), machine=PURPc, snow=(0.5, 0.6, 0.8),
                        hair=(0.1, 0.07, 0.06), wood=(0.25, 0.17, 0.12), white=CREAMc)),
 "paper": dict(sky=CREAMc, sky_s=1.2, sun=(1.0, 0.95, 0.88), sun_e=2.2, sun_angle=1.2,
               pal=dict(grass=(0.72, 0.78, 0.62), tree=(0.46, 0.62, 0.55), trunk=(0.62, 0.48, 0.38), shirt=(0.88, 0.55, 0.48), shirt2=(0.45, 0.62, 0.72),
                        pants=(0.42, 0.45, 0.58), dog=(0.9, 0.72, 0.48), dogl=(0.98, 0.93, 0.84), skin=(0.96, 0.82, 0.7), floor=(0.88, 0.82, 0.72),
                        kwall=(0.94, 0.9, 0.82), machine=(0.5, 0.64, 0.66), treat=(0.95, 0.75, 0.35), hair=(0.45, 0.32, 0.25))),
 "toon": dict(sky=(0.62, 0.84, 0.95), sky_s=1.6, sun=(1, 1, 1), sun_e=2.0, outline=True,
              pal=dict(grass=(0.4, 0.78, 0.42), tree=(0.18, 0.62, 0.4), shirt=CORALc, shirt2=TEALc, dog=(0.98, 0.7, 0.3), machine=TEALc)),
 "clay": dict(sky=(0.9, 0.88, 0.84), sky_s=1.1, sun=(1, 0.97, 0.92), sun_e=2.4, sun_angle=0.8, clay=(0.86, 0.83, 0.78),
              accent=dict(dog=TEALc, dogl=(0.55, 0.82, 0.78), treat=YELc, shirt=CORALc, ball=CORALc, red=CORALc, green=TEALc)),
 "holo": dict(sky=(0.01, 0.02, 0.06), sky_s=1.0, sun=(0.4, 0.6, 1.0), sun_e=0.4, wire=True),
}
def col_of(name):
    st = STYLES.get(STYLE, {})
    if "clay" in st: return st["accent"].get(name, st["clay"])
    return st.get("pal", {}).get(name, PAL[name])

def reset(frames):
    global sc, MATS
    bpy.ops.wm.read_factory_settings(use_empty=True); MATS = {}
    sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = frames; sc.render.fps = 30
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = (540, 960, 100) if VERTJ else (960, 540, 100)
def mat(name, emit=0.0):
    key_ = (name, emit)
    if key_ in MATS: return MATS[key_]
    m = bpy.data.materials.new(f"{name}_{emit}"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    c = col_of(name); b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = 0.95 if STYLE in ("paper", "clay") else 0.85
    if emit:
        b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = emit
    MATS[key_] = m; return m
def finish(o, m):
    o.data.materials.append(mat(m) if isinstance(m, str) else m)
    for p in getattr(o.data, "polygons", []): p.use_smooth = False
    return o
def ico(r, loc, m, sub=1, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc); o = bpy.context.active_object; o.scale = scale; return finish(o, m)
def cyl(r, d, loc, m, v=8, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=loc, rotation=rot); return finish(bpy.context.active_object, m)
def cone(r, d, loc, m, v=6, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, depth=d, location=loc, rotation=rot); return finish(bpy.context.active_object, m)
def cube(s, loc, m, scale=(1, 1, 1), rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=s, location=loc, rotation=rot); o = bpy.context.active_object; o.scale = scale; return finish(o, m)
def empty(loc=(0, 0, 0)):
    bpy.ops.object.empty_add(location=loc); return bpy.context.active_object
def parent(ch, pa):
    bpy.context.view_layer.update()
    ch.parent = pa; ch.matrix_parent_inverse = pa.matrix_world.inverted()
def key(o, path, f, val):
    setattr(o, path, val); o.keyframe_insert(data_path=path, frame=max(1, int(f)))
def text3d(s, loc, m, size=0.8):
    bpy.ops.object.text_add(location=loc); t = bpy.context.active_object
    t.data.body = s; t.data.size = size; t.data.extrude = 0.04; t.data.align_x = "CENTER"; t.data.align_y = "CENTER"
    t.data.materials.append(mat(m, 2.5) if isinstance(m, str) else m); return t
def face_cam(o, cam):
    c = o.constraints.new("TRACK_TO"); c.target = cam; c.track_axis = "TRACK_Z"; c.up_axis = "UP_Y"
def world(col, strength=1.0):
    st = STYLES.get(STYLE)
    if st: col, strength = st["sky"], st["sky_s"]
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (*col, 1); bg.inputs[1].default_value = strength
def sun(rot=(0.9, 0.2, 0.6), e=3.5):
    st = STYLES.get(STYLE, {})
    l = bpy.data.lights.new("sun", "SUN"); l.energy = st.get("sun_e", e); l.angle = st.get("sun_angle", 0.25)
    if "sun" in st: l.color = st["sun"]
    if "rim" in st:
        r = bpy.data.lights.new("rim", "AREA"); r.energy = st["rim_e"]; r.size = 6; r.color = st["rim"]
        ro = bpy.data.objects.new("rim", r); sc.collection.objects.link(ro); ro.location = (-6, 6, 5)
        tc = ro.constraints.new("TRACK_TO"); tc.target = empty((0, 0, 1)); tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
    o = bpy.data.objects.new("sun", l); sc.collection.objects.link(o); o.rotation_euler = rot
def camera_dyn(target, F, side=None, r0=9.0, r1=6.8, h0=3.8, h1=2.4, a0=-1.1, a1=-0.65, lens0=32, lens1=37, seed=1):
    global CAMOBJ
    c = bpy.data.cameras.new("cam"); o = bpy.data.objects.new("cam", c); sc.collection.objects.link(o); sc.camera = o; CAMOBJ = o
    if side == "L": c.shift_x = -0.21
    elif side == "R": c.shift_x = 0.21
    if VERTJ: c.shift_x = 0.0; c.shift_y = -0.12                  # шортс: сцена выше, внизу место для героя
    t = empty(target); tc = o.constraints.new("TRACK_TO"); tc.target = t; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
    rr = random.Random(seed)
    for f in range(1, F + 1, 3):
        u = (f - 1)/max(1, F - 1); e = u*u*(3 - 2*u)
        a = a0 + (a1 - a0)*e; r_ = r0 + (r1 - r0)*e; h = h0 + (h1 - h0)*e
        nx, ny, nz = (0.02*math.sin(f*0.21 + rr.random()), 0.02*math.sin(f*0.17 + 1), 0.015*math.sin(f*0.13 + 2))
        key(o, "location", f, (target[0] + r_*math.cos(a) + nx, target[1] + r_*math.sin(a) + ny, target[2] + h + nz))
        c.lens = (lens0 + (lens1 - lens0)*e)*LENSK; c.keyframe_insert(data_path="lens", frame=f)
    if STYLE in ("paper", "night", "clay"):
        c.dof.use_dof = True; c.dof.focus_object = t; c.dof.aperture_fstop = 1.2 if STYLE == "paper" else 2.8
    return o
def camera(a, b, target, F, side=None, lens=35):
    # живая камера: путь a→b + облёт вокруг цели + наезд + подъём/опускание + «с рук» + зум
    global CAMOBJ
    c = bpy.data.cameras.new("cam"); o = bpy.data.objects.new("cam", c); sc.collection.objects.link(o); sc.camera = o; CAMOBJ = o
    if side == "L": c.shift_x = -0.21                    # герой слева → сцена смещена вправо
    elif side == "R": c.shift_x = 0.21
    if VERTJ: c.shift_x = 0.0; c.shift_y = -0.12
    t = empty(target); tc = o.constraints.new("TRACK_TO"); tc.target = t; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
    rr = random.Random(F*7 + int(abs(a[0])*13 + abs(a[1])*5))
    dist = math.dist(a, target); orb = rr.choice((-1, 1))*rr.uniform(0.12, 0.26)*min(1.0, 9.0/max(1.0, dist))
    push = rr.uniform(0.05, 0.12); crane = rr.uniform(-0.06, 0.06); zoom = rr.uniform(1.02, 1.08); ph = rr.random()*6
    for f in list(range(1, F + 1, 3)) + [F]:
        u = (f - 1)/max(1, F - 1); e = u*u*(3 - 2*u)
        px, py, pz = (a[k] + (b[k] - a[k])*e for k in range(3))
        dx, dy, dz = px - target[0], py - target[1], pz - target[2]
        ang = orb*(e - 0.5); ca_, sa_ = math.cos(ang), math.sin(ang)
        dx, dy = dx*ca_ - dy*sa_, dx*sa_ + dy*ca_
        s_ = 1 - push*e; dz = dz*s_*(1 + crane*(e - 0.5)*2); dx *= s_; dy *= s_
        hd = 0.02*max(1.0, dist/9)
        n = (hd*math.sin(f*0.19 + ph), hd*math.sin(f*0.15 + ph*2), 0.7*hd*math.sin(f*0.12 + ph*3))
        key(o, "location", f, (target[0] + dx + n[0], target[1] + dy + n[1], target[2] + dz + n[2]))
        c.lens = lens*(1 + (zoom - 1)*e)*LENSK; c.keyframe_insert(data_path="lens", frame=f)
    if STYLE in ("paper", "night", "clay"):
        c.dof.use_dof = True; c.dof.focus_object = t; c.dof.aperture_fstop = 1.2 if STYLE == "paper" else 4.0
    return o
def ground(m="grass", size=80):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0)); finish(bpy.context.active_object, m)
def tree(x, y, s=1.0):
    cyl(0.12*s, 0.8*s, (x, y, 0.4*s), "trunk", 5); cone(0.7*s, 1.6*s, (x, y, 1.5*s), "tree", 6)
def park(seed=3, n=22):
    world(PAL["sky"], 1.0); sun(); ground("grass"); rr = random.Random(seed)
    for _ in range(n):
        x, y = rr.uniform(-22, 22), rr.uniform(-22, 22)
        if abs(x) < 5 and abs(y) < 5: continue
        tree(x, y, rr.uniform(0.8, 1.5))

# ---------- персонажи ----------
def person(loc=(0, 0, 0), shirt="shirt", face=0.0):
    root = empty(loc); x, y, z = loc; parts = []
    parts.append(cyl(0.34, 0.85, (x, y, z + 1.25), shirt, 8))
    parts.append(ico(0.34, (x, y, z + 2.0), "skin", 2))
    parts.append(ico(0.36, (x - 0.04, y, z + 2.12), "hair", 1, (1, 1, 0.65)))
    for s_ in (-0.12, 0.12): parts.append(ico(0.05, (x + 0.3, y + s_, z + 2.05), "dark", 1))
    parts.append(cone(0.06, 0.14, (x + 0.37, y, z + 1.97), "skin", 5, (0, math.pi/2, 0)))
    for p in parts: parent(p, root)
    J = {}
    for name, (dy, jz, length, r, m) in {"armL": (-0.44, 1.6, 0.72, 0.1, shirt), "armR": (0.44, 1.6, 0.72, 0.1, shirt),
                                         "legL": (-0.16, 0.85, 0.85, 0.13, "pants"), "legR": (0.16, 0.85, 0.85, 0.13, "pants")}.items():
        j = empty((x, y + dy, z + jz)); parent(j, root)
        limb = cyl(r, length, (x, y + dy, z + jz - length/2), m, 6); parent(limb, j)
        end = ico(r*1.25, (x + (0.05 if "leg" in name else 0), y + dy, z + jz - length), "skin" if "arm" in name else "dark", 1); parent(end, j)
        J[name] = j
    root.rotation_euler = (0, 0, face); return root, J
def walk(J, f0, f1, speed=0.9, amp=0.6):
    for f in range(int(f0), int(f1) + 1, 2):
        a = math.sin(f*speed)*amp
        key(J["legL"], "rotation_euler", f, (0, a, 0)); key(J["legR"], "rotation_euler", f, (0, -a, 0))
        key(J["armL"], "rotation_euler", f, (0, -a*0.8, 0)); key(J["armR"], "rotation_euler", f, (0, a*0.8, 0))
def wave(J, f0, f1):
    for f in range(int(f0), int(f1) + 1, 2): key(J["armR"], "rotation_euler", f, (-2.6 - 0.3*math.sin(f*0.9), 0, 0))
def hold_out(J, f, arm="armR"):
    key(J[arm], "rotation_euler", f, (0, -1.3, 0))

def dog(loc=(0, 0, 0), col="dog", face=0.0):
    root = empty(loc); x, y, z = loc
    body = ico(0.5, (x, y, z + 0.78), col, 1, (1.45, 0.8, 0.78)); belly = ico(0.38, (x + 0.05, y, z + 0.66), "dogl", 1, (1.3, 0.75, 0.6))
    for p in (body, belly): parent(p, root)
    head = empty((x + 0.7, y, z + 1.05)); parent(head, root)
    hp = [ico(0.36, (x + 0.88, y, z + 1.2), col, 1), cube(0.32, (x + 1.2, y, z + 1.1), "dogl", (1.1, 0.85, 0.7)),
          ico(0.07, (x + 1.38, y, z + 1.16), "dark", 1), ico(0.05, (x + 1.1, y - 0.15, z + 1.3), "dark", 1), ico(0.05, (x + 1.1, y + 0.15, z + 1.3), "dark", 1),
          cone(0.13, 0.32, (x + 0.8, y - 0.22, z + 1.52), col, 4, (0.3, 0, 0)), cone(0.13, 0.32, (x + 0.8, y + 0.22, z + 1.52), col, 4, (-0.3, 0, 0))]
    for p in hp: parent(p, head)
    J = dict(head=head)
    for name, (dx, dy) in {"FL": (0.45, -0.25), "FR": (0.45, 0.25), "BL": (-0.45, -0.25), "BR": (-0.45, 0.25)}.items():
        j = empty((x + dx, y + dy, z + 0.65)); parent(j, root)
        leg = cyl(0.11, 0.6, (x + dx, y + dy, z + 0.35), col, 6); paw = ico(0.12, (x + dx + 0.04, y + dy, z + 0.06), "dogl", 1)
        parent(leg, j); parent(paw, j); J[name] = j
    tj = empty((x - 0.68, y, z + 0.95)); parent(tj, root)
    tl = cone(0.09, 0.55, (x - 0.85, y, z + 1.15), col, 5, (0, -0.7, 0)); parent(tl, tj); J["tail"] = tj
    root.rotation_euler = (0, 0, face); J["root"] = root; return root, J
def wag(J, f0, f1, sp=1.6):
    for f in range(int(f0), int(f1) + 1, 1): key(J["tail"], "rotation_euler", f, (0, 0, 0.6*math.sin(f*sp)))
def trot(J, f0, f1, sp=1.1, amp=0.55):
    for f in range(int(f0), int(f1) + 1, 2):
        a = math.sin(f*sp)*amp
        for n_, s_ in (("FL", 1), ("BR", 1), ("FR", -1), ("BL", -1)): key(J[n_], "rotation_euler", f, (0, a*s_, 0))
def stand(J, f):
    for n_ in ("FL", "FR", "BL", "BR"): key(J[n_], "rotation_euler", f, (0, 0, 0))
def sit(J, f0, f1, base=(0, 0, 0), face=0.0):
    r = J["root"]
    key(r, "rotation_euler", f0, (0, 0, face)); key(r, "location", f0, base)
    key(r, "rotation_euler", f1, (0, -0.55, face)); key(r, "location", f1, (base[0], base[1], base[2] - 0.18))
    for n_ in ("BL", "BR"): key(J[n_], "rotation_euler", f0, (0, 0, 0)); key(J[n_], "rotation_euler", f1, (0, -1.25, 0))
    for n_ in ("FL", "FR"): key(J[n_], "rotation_euler", f0, (0, 0, 0)); key(J[n_], "rotation_euler", f1, (0, 0.55, 0))
    key(J["head"], "rotation_euler", f1, (0, 0.45, 0))
def treat_arc(a, b, f0, f1):
    t = cube(0.16, a, mat("treat", 1.5))
    for s in range(11):
        u = s/10; key(t, "location", f0 + (f1 - f0)*u, (a[0] + (b[0] - a[0])*u, a[1] + (b[1] - a[1])*u, a[2] + (b[2] - a[2])*u + 1.2*math.sin(math.pi*u)))
        key(t, "rotation_euler", f0 + (f1 - f0)*u, (u*6, u*4, 0))
    key(t, "scale", f1, (1, 1, 1)); key(t, "scale", f1 + 2, (0.01, 0.01, 0.01)); return t
def qmark(loc, cam, F, s="?", m="treat"):
    q = text3d(s, loc, m, 0.9); face_cam(q, cam)
    for f in range(1, F + 1, 3): key(q, "location", f, (loc[0], loc[1], loc[2] + 0.12*math.sin(f*0.35)))
    return q
def kitchen():
    world((0.95, 0.9, 0.85), 0.8); sun((0.7, 0.2, 1.4), 3.0)
    ground("floor", 30); cube(1, (-3.5, 0, 2.5), "kwall", (0.2, 12, 5)); cube(1, (0, 5, 2.5), "kwall", (12, 0.2, 5))
    cube(1, (-2.2, 3.4, 0.9), "wood", (1.6, 1.0, 0.1)); [cube(1, (-2.2 + dx, 3.4 + dy, 0.45), "wood", (0.1, 0.1, 0.9)) for dx in (-0.7, 0.7) for dy in (-0.4, 0.4)]
    cube(1, (-3.2, 2, 1.0), "white", (0.6, 2.0, 2.0))

def scene_dog(p, F, side):
    mode = p.get("mode", "sit"); rr = random.Random(7)
    if mode in ("kitchen",): kitchen()
    elif mode == "wolf_snow":
        world((0.8, 0.86, 0.95), 1.0); sun((0.8, 0.2, 0.7), 2.5); ground("snow")
        for _ in range(14): x, y = rr.uniform(-20, 20), rr.uniform(4, 20); cyl(0.12, 0.8, (x, y, 0.4), "trunk", 5); cone(0.7, 1.6, (x, y, 1.5), "snow", 6)
        for _ in range(120):
            f_ = ico(0.04, (rr.uniform(-6, 6), rr.uniform(-4, 6), rr.uniform(0, 7)), "white", 1)
            z0 = f_.location.z; key(f_, "location", 1, f_.location[:]); key(f_, "location", F, (f_.location.x + 0.3, f_.location.y, z0 - 3))
    else: park()
    col = "husky" if mode == "wolf_snow" else "dog"
    d, J = dog((0, 0, 0), col)
    tr = None
    if mode in ("treat", "confused", "sit", "scratch", "kitchen", "park_stare", "park_sit", "ignore", "walk", "random"):
        tr, TJ = person((2.6, 0.4, 0), "shirt", math.pi)
    ca, cb, ct = (5.8, -5.6, 2.4), (4.6, -6.2, 2.2), (0.9, 0.2, 0.9)
    if mode == "sniff": ca, cb, ct = (0.5, -8.5, 3.6), (1.5, -8.2, 3.3), (0.3, 0, 0.6)
    if mode == "fetch": ca, cb, ct = (3, -9.5, 3.0), (3.5, -9.2, 3.0), (3, 0, 0.8)
    cam = camera_dyn((0.6, 0.1, 0.9), F, side, seed=F) if p.get("dyn", True) and mode not in ("sniff", "fetch") else camera(ca, cb, ct, F, side)
    if mode == "random":
        third = F//3
        for f in range(1, third + 1, 2): u = (f - 1)/max(1, third - 1); key(d, "location", f, (0, 0, 0.9*math.sin(math.pi*u)))
        trot(J, 1, third)
        key(d, "rotation_euler", third, (0, 0, 0)); key(d, "rotation_euler", 2*third, (0, 0, 2*math.pi)); key(d, "location", 2*third, (0, 0, 0))
        for f in range(2*third, F + 1, 2): key(J["head"], "rotation_euler", f, (0, -0.35*abs(math.sin(f*1.3)), 0))
        qmark((0.6, 0, 2.3), cam, F, "!", "red")
    elif mode in ("sit", "kitchen", "park_sit"):
        sit(J, int(F*0.25), int(F*0.45)); wag(J, int(F*0.45), F)
        if tr: hold_out(TJ, 1)
    elif mode == "treat":
        hold_out(TJ, 1); treat_arc((1.8, 0.4, 1.4), (1.3, 0, 1.15), int(F*0.15), int(F*0.45))
        sit(J, 1, 3); wag(J, int(F*0.45), F, 2.2)
        for f in range(int(F*0.45), F + 1, 2): key(d, "location", f, (0, 0, -0.18 + 0.15*abs(math.sin(f*0.5))))
    elif mode == "confused":
        for f in range(1, F + 1, 2): key(J["head"], "rotation_euler", f, (0.35*math.sin(f*0.25), 0, 0))
        qmark((0.8, 0, 2.3), cam, F)
    elif mode == "scratch":
        sit(J, 1, 3)
        for f in range(3, int(F*0.7), 1): key(J["BR"], "rotation_euler", f, (0, -1.25 + 0.5*math.sin(f*2.5), 0))
        treat_arc((1.8, 0.4, 1.4), (1.3, 0, 1.15), int(F*0.65), int(F*0.92))
    elif mode == "sniff":
        pts = [(-3, -1.5), (-1.5, 0.5), (0, -0.5), (1.5, 0.8), (3, 0)]
        ico(0.15, (3.6, 0, 0.15), mat("treat", 2.0), 1)
        for k, (x, y) in enumerate(pts):
            u = k/(len(pts) - 1); f = 1 + (F - 1)*u
            key(d, "location", f, (x, y, 0))
            bpy.ops.mesh.primitive_torus_add(major_radius=0.5, minor_radius=0.05, location=(x, y, 0.05))
            ring = bpy.context.active_object; finish(ring, mat("blue" if u < 0.35 else ("treat" if u < 0.7 else "red"), 2.0))
            key(ring, "scale", f - 1, (0.01, 0.01, 0.01)); key(ring, "scale", f + 2, (1, 1, 1))
        key(J["head"], "rotation_euler", 1, (0, 0.45, 0)); trot(J, 1, F, 1.2, 0.4); wag(J, 1, F, 1.0)
    elif mode == "park_stare":
        hold_out(TJ, 1); stand(J, 1); qmark((0.6, 0, 2.3), cam, F)
        for f in range(1, F + 1, 4): key(J["head"], "rotation_euler", f, (0, 0, 0.15*math.sin(f*0.2)))
    elif mode == "ignore":
        st, SJ = person((0.6, -2.6, 0), "shirt2", math.pi/2)
        hold_out(SJ, 1); key(d, "rotation_euler", 1, (0, 0, -0.5)); key(d, "rotation_euler", int(F*0.5), (0, 0, 0.2)); wag(J, int(F*0.5), F)
        qmark((0.6, -2.6, 2.9), cam, F, "?", "red")
    elif mode == "walk":
        cube(1, (-2.5, 1.5, 1.4), "door", (0.15, 1.2, 2.8)); cube(1, (-2.5, 1.5, 2.9), "wood", (0.3, 1.5, 0.15))
        lsh = cyl(0.03, 1.2, (-2.3, 0.7, 1.4), "red", 6); key(lsh, "rotation_euler", 1, (0, 0, 0))
        for f in range(1, F + 1, 2):
            u = f/F; key(d, "location", f, (0.2*math.sin(f*0.4), 0, 0.7*abs(math.sin(f*0.55))))
        key(d, "rotation_euler", 1, (0, 0, 0)); key(d, "rotation_euler", F, (0, 0, 4*math.pi)); wag(J, 1, F, 2.5)
        qmark((0.4, 0, 2.6), cam, F, "!", "treat")
    elif mode == "fetch":
        b = ico(0.18, (0, 0, 0.18), "ball", 1); n_ = 3
        for k in range(n_):
            f0, f1 = 1 + (F - 1)*k/n_, 1 + (F - 1)*(k + 0.5)/n_; f2 = 1 + (F - 1)*(k + 1)/n_
            for s in range(7):
                u = s/6; key(b, "location", f0 + (f1 - f0)*u, (6*u, 0, 0.18 + 2.5*math.sin(math.pi*u)))
            key(d, "location", f0, (0, 0, 0)); key(d, "location", f1, (6, 0, 0)); key(d, "location", f2, (0, 0, 0))
            key(d, "rotation_euler", f1 - 1, (0, 0, 0)); key(d, "rotation_euler", f1 + 1, (0, 0, math.pi)); key(d, "rotation_euler", f2 - 1, (0, 0, math.pi)); key(d, "rotation_euler", f2, (0, 0, 0))
            key(b, "location", f2, (0, 0, 0.18))
        trot(J, 1, F, 1.4, 0.7); wag(J, 1, F, 2.0)
    elif mode == "wolf_snow":
        stand(J, 1); wag(J, 1, F, 0.6)
        for f in range(1, F + 1, 4): key(J["head"], "rotation_euler", f, (0, 0, 0.25*math.sin(f*0.15)))

def scene_knobs(p, F, side):
    phase = p.get("phase", "random"); scr = p.get("screen")
    world((0.06, 0.07, 0.12), 1.0); sun((0.6, 0.3, 0.4), 2.5); ground("rack", 60)
    nx, nz = (16, 9) if phase == "many" else (8, 5); sp = 0.9
    W_, H_ = nx*sp + 0.6, nz*sp + 0.6
    cube(1, (0, 0.3, H_/2 + 0.3), "machine", (W_, 0.4, H_))
    rr = random.Random(5)
    for ix in range(nx):
        for iz in range(nz):
            x, z = (ix - (nx - 1)/2)*sp, 0.6 + iz*sp + 0.3
            k = cyl(0.3, 0.2, (x, 0.0, z), "knob", 12, (math.pi/2, 0, 0)); mark = cube(1, (x, -0.11, z + 0.17), "dark", (0.06, 0.04, 0.22)); parent(mark, k)
            a0 = rr.uniform(-2.5, 2.5)
            lamp = ico(0.08, (x + 0.3, -0.12, z + 0.3), mat("green" if phase == "tune" else "red", 3.0), 1)
            if phase == "tune":
                fa = int(F*rr.uniform(0.2, 0.8)); key(k, "rotation_euler", 1, (math.pi/2, a0, 0)); key(k, "rotation_euler", fa, (math.pi/2, 0, 0))
                key(lamp, "scale", fa - 1, (0.01, 0.01, 0.01)); key(lamp, "scale", fa + 2, (1, 1, 1))
            else:
                for f in range(1, F + 1, 6): key(k, "rotation_euler", f, (math.pi/2, a0 + rr.uniform(-1.5, 1.5), 0))
                for f in range(1, F + 1, 4): key(lamp, "scale", f, (1, 1, 1) if rr.random() < 0.5 else (0.01, 0.01, 0.01))
    if phase == "many": cam = camera((0, -4, H_*0.55), (0, -16, H_*0.55), (0, 0, H_*0.5), F, side, 30)
    else: cam = camera((-3, -7.5, H_*0.6), (2.5, -7, H_*0.55), (0, 0, H_*0.5), F, side)
    if scr:
        t = text3d(scr, (0, -0.2, H_ + 1.1), "green" if scr.upper().startswith("CAT") else "red", 0.9); face_cam(t, cam)

def machine(loc=(0, 0, 0)):
    x, y, z = loc
    cube(1, (x, y, z + 1.0), "machine", (2.2, 2.2, 2.0)); cone(1.2, 0.9, (x, y, z + 2.45), "metal", 8, (math.pi, 0, 0))
    lamp = ico(0.25, (x + 1.15, y - 0.6, z + 1.5), mat("green", 4.0), 1); return lamp
def scene_photos(p, F, side):
    many = p.get("many", False); world((0.9, 0.93, 0.98), 1.0); sun(); ground("floor", 60)
    lamp = machine((1.5, 0, 0)); rr = random.Random(11); n = 30 if many else 10
    cols = ["shirt", "shirt2", "treat", "green", "book1", "book2", "book4", "dog", "husky"]
    for k in range(n):
        y0 = rr.uniform(-2, 2); c = cube(1, (-6, y0, 1.0), cols[k % len(cols)], (0.08, 0.7, 0.5))
        f0 = 1 + (F*0.75)*k/n; f1 = f0 + F*0.25
        for s in range(9):
            u = s/8; key(c, "location", f0 + (f1 - f0)*u, (-6 + 7.5*u, y0*(1 - u), 1.0 + 2.2*math.sin(math.pi*u) + 1.6*u))
        key(c, "scale", f1 - 1, (0.08, 0.7, 0.5)); key(c, "scale", f1 + 1, (0.01, 0.01, 0.01))
    for f in range(1, F + 1, 3): key(lamp, "scale", f, (1 + 0.3*abs(math.sin(f*0.5)),)*3)
    camera((-4, -9, 4), (-1, -9.5, 3.5), (0, 0, 1.5), F, side)

def scene_hill(p, F, side):
    world((0.82, 0.86, 0.92), 1.2); sun((0.9, 0.1, 0.8), 2.0)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=28, y_subdivisions=28, size=22); g = bpy.context.active_object
    for v in g.data.vertices:
        x, y = v.co.x, v.co.y; v.co.z = 0.035*(x*x + y*y) + 0.35*math.sin(x*0.8)*math.cos(y*0.7)
    finish(g, "grass")
    surf = lambda x, y: 0.035*(x*x + y*y) + 0.35*math.sin(x*0.8)*math.cos(y*0.7)
    b = ico(0.45, (8, 0, 3), "red", 2)
    for k in range(0, 41):
        u = k/40; r_ = 8*(1 - u)**1.2; a = u*4.5
        x, y = r_*math.cos(a), r_*math.sin(a); f = 1 + (F - 1)*u
        key(b, "location", f, (x, y, surf(x, y) + 0.45)); key(b, "rotation_euler", f, (0, u*20, 0))
        if k % 5 == 0 and k: cone(0.12, 0.5, (x, y, surf(x, y) + 0.25), mat("treat", 1.5), 4)
    ico(0.3, (0, 0, surf(0, 0) + 0.3), mat("green", 3.0), 1)
    camera((14, -14, 12), (10, -15, 9), (0, 0, 1), F, side)

def horse(loc=(0, 0, 0), face=0.0):
    root = empty(loc); x, y, z = loc
    parts = [cyl(0.5, 1.8, (x, y, z + 1.6), "horse", 8, (0, math.pi/2, 0)), cyl(0.25, 1.0, (x + 1.05, y, z + 2.25), "horse", 6, (0, 0.6, 0)),
             cube(1, (x + 1.5, y, z + 2.75), "horse", (0.8, 0.35, 0.4), (0, 0.5, 0)), ico(0.05, (x + 1.55, y - 0.18, z + 2.95), "dark", 1),
             ico(0.05, (x + 1.55, y + 0.18, z + 2.95), "dark", 1), cube(1, (x + 0.95, y, z + 2.6), "mane", (0.6, 0.12, 0.3), (0, 0.6, 0)),
             cone(0.15, 0.9, (x - 1.05, y, z + 1.4), "mane", 5, (0, -0.4, 0))]
    for q in parts: parent(q, root)
    J = {}
    for n_, (dx, dy) in {"FL": (0.7, -0.3), "FR": (0.7, 0.3), "BL": (-0.7, -0.3), "BR": (-0.7, 0.3)}.items():
        j = empty((x + dx, y + dy, z + 1.3)); parent(j, root); leg = cyl(0.12, 1.25, (x + dx, y + dy, z + 0.65), "horse", 6); parent(leg, j)
        hf = cube(0.22, (x + dx, y + dy, z + 0.08), "dark"); parent(hf, j); J[n_] = j
    root.rotation_euler = (0, 0, face); return root, J
def scene_horse(p, F, side):
    park(5, 14); h, J = horse((0, 0, 0), -0.4); taps = int(p.get("taps", 5))
    for k in range(taps):
        f0 = 1 + (F*0.85)*k/taps; fm = f0 + F*0.85/taps/2
        key(J["FR"], "rotation_euler", f0, (0, 0, 0)); key(J["FR"], "rotation_euler", fm, (0, 0.7, 0)); key(J["FR"], "rotation_euler", f0 + F*0.85/taps, (0, 0, 0))
    cam = camera((7, -7, 3.2), (6, -8, 3.0), (0.3, 0, 1.6), F, side)
    t = text3d("2 + 3 = ?", (0.5, 0, 4.4), "treat", 0.7); face_cam(t, cam)
    if p.get("crowd", True):
        for k, a in enumerate((2.2, 2.6, 3.0, 3.4, 3.8)):
            pr, PJ = person((4.2*math.cos(a) + 0.5, 4.2*math.sin(a), 0), ("shirt", "shirt2")[k % 2], a + math.pi)
            for f in range(1, F + 1, 6): key(PJ["armR"], "rotation_euler", f, (-0.3 - 0.3*abs(math.sin(f*0.3 + k)), 0, 0))

def scene_chess(p, F, side):
    world((0.12, 0.12, 0.16), 1.0); sun((0.7, 0.3, 0.6), 3.0); ground("rack", 40)
    for i in range(8):
        for j in range(8): cube(1, (i - 3.5, j - 3.5, 0.1), "board1" if (i + j) % 2 else "board2", (1, 1, 0.2))
    rr = random.Random(9); pieces = []
    for k in range(16):
        i, j = rr.randrange(8), rr.randrange(8); col = "white" if k % 2 else "dark"
        bpy.ops.object.empty_add(location=(i - 3.5, j - 3.5, 0.2)); root = bpy.context.active_object
        b_ = cyl(0.3, 0.5, (i - 3.5, j - 3.5, 0.45), col, 8); h_ = ico(0.22, (i - 3.5, j - 3.5, 0.85), col, 1) if k % 3 else cube(0.35, (i - 3.5, j - 3.5, 0.9), col)
        parent(b_, root); parent(h_, root); pieces.append([root, i, j])
    step = 4 if p.get("fast") else 9
    for f in range(1, F, step):
        pc = rr.choice(pieces); r_, i, j = pc; ni, nj = rr.randrange(8), rr.randrange(8)
        key(r_, "location", f, (i - 3.5, j - 3.5, 0.2)); key(r_, "location", f + step//2, ((i + ni)/2 - 3.5, (j + nj)/2 - 3.5, 1.4)); key(r_, "location", f + step - 1, (ni - 3.5, nj - 3.5, 0.2))
        pc[1], pc[2] = ni, nj
    camera((9, -9, 8), (-6, -11, 7), (0, 0, 0), F, side)

def scene_servers(p, F, side):
    world((0.02, 0.03, 0.06), 1.0); sun((0.5, 0.2, 0.3), 1.0); ground("rack", 80); rr = random.Random(4)
    for row in (-2.2, 2.2):
        for k in range(12):
            x = -14 + k*2.4; cube(1, (x, row, 1.6), "rack", (2.0, 1.0, 3.2))
            for _ in range(10):
                l = ico(0.05, (x + rr.uniform(-0.8, 0.8), row - 0.52*(1 if row > 0 else -1), rr.uniform(0.4, 3.0)), mat(rr.choice(["green", "blue", "treat"]), 5.0), 1)
                for f in range(1, F + 1, 3): key(l, "scale", f, (1, 1, 1) if rr.random() < 0.6 else (0.01, 0.01, 0.01))
    camera((-15, 0, 1.8), (6, 0, 1.8), (20, 0, 1.6), F, side, 24)

def scene_books(p, F, side):
    world((0.92, 0.9, 0.86), 1.0); sun(); ground("floor", 60)
    lamp = machine((3, 0, 0)); rr = random.Random(2)
    for k in range(18): cube(1, (-5, -2.5 + k*0.3, 1.0), "book%d" % (k % 4 + 1), (0.9, 0.25, 1.3))
    cube(1, (-5, 0.2, 0.3), "wood", (1.2, 6, 0.2)); n = 26 if p.get("many") else 10
    for k in range(n):
        y0 = -2.5 + (k % 18)*0.3; bk = cube(1, (-5, y0, 1.0), "book%d" % (k % 4 + 1), (0.9, 0.25, 1.3))
        f0 = 1 + (F*0.75)*k/n; f1 = f0 + F*0.25
        for s in range(9):
            u = s/8; key(bk, "location", f0 + (f1 - f0)*u, (-5 + 8*u, y0*(1 - u), 1.0 + 2.5*math.sin(math.pi*u) + 1.5*u)); key(bk, "rotation_euler", f0 + (f1 - f0)*u, (u*3, 0, u*2))
        key(bk, "scale", f1 - 1, (0.9, 0.25, 1.3)); key(bk, "scale", f1 + 1, (0.01, 0.01, 0.01))
    for f in range(1, F + 1, 3): key(lamp, "scale", f, (1 + 0.3*abs(math.sin(f*0.5)),)*3)
    camera((-3, -10, 4.5), (0, -10, 4), (0, 0, 1.5), F, side)

def scene_earth(p, F, side):
    world(PAL["space"], 1.0); sun((0.6, 0.3, 1.2), 4.0)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=3, location=(0, 0, 0)); e = bpy.context.active_object
    e.data.materials.append(mat("ocean")); e.data.materials.append(mat("land")); land = []
    for pg in e.data.polygons:
        c = pg.center; pg.use_smooth = False
        if (math.sin(c.x*1.7) + math.cos(c.y*1.3) + math.sin(c.z*2.1)) > 0.6: pg.material_index = 1; land.append(c.copy())
    piv = empty((0, 0, 0)); parent(e, piv); rr = random.Random(3)
    for k, c in enumerate(rr.sample(land, min(40, len(land)))):
        l = ico(0.07, (c.x*1.03, c.y*1.03, c.z*1.03), mat("treat", 6.0), 1); parent(l, piv); f = 1 + (F - 1)*k/40
        key(l, "scale", f, (0.01, 0.01, 0.01)); key(l, "scale", f + 2, (1, 1, 1))
    key(piv, "rotation_euler", 1, (0, 0, 0)); key(piv, "rotation_euler", F, (0, 0, 1.0))
    rr2 = random.Random(8)
    for _ in range(120): ico(0.04, (rr2.uniform(-40, 40), 30 + rr2.uniform(0, 10), rr2.uniform(-20, 25)), mat("white", 2.0), 1)
    camera((-5, -14, 5), (5, -13, 3), (0, 0, 0), F, side)

def scene_treats(p, F, side):
    world((0.9, 0.93, 0.98), 1.0); sun(); ground("floor", 60); lamp = machine((0, 0, 0)); rr = random.Random(6)
    for k in range(24):
        good = k % 3 != 2; x0, y0 = rr.uniform(-1.5, 1.5), rr.uniform(-1.5, 1.5); t = cube(0.3, (x0, y0, 9), mat("green" if good else "red", 1.5))
        f0 = 1 + (F*0.8)*k/24; f1 = f0 + 10
        key(t, "location", f0, (x0, y0, 9)); key(t, "rotation_euler", f0, (0, 0, 0))
        if good: key(t, "location", f1, (0, 0, 2.6)); key(t, "scale", f1, (1, 1, 1)); key(t, "scale", f1 + 1, (0.01, 0.01, 0.01))
        else: key(t, "location", f1, (x0*1.2, y0*1.2, 2.6)); key(t, "location", f1 + 8, (x0*3 + 1, y0*3 + 1, 0.15))
        key(t, "rotation_euler", f1, (3, 2, 1))
    for f in range(1, F + 1, 3): key(lamp, "scale", f, (1 + 0.35*abs(math.sin(f*0.6)),)*3)
    camera((-5, -9, 6), (4, -9, 5), (0, 0, 2), F, side)


# ---------- 3D-сцены выпуска 7 (NIGHT): спальня, часы, радиостудия, лаборатория, мозг, город, трасса, ящик с огнём ----------
PAL.update(bed=(0.18, 0.2, 0.36), pillow=(0.85, 0.85, 0.9), moon=(1.0, 0.95, 0.8), glass=(0.6, 0.85, 1.0), flame=(1.0, 0.45, 0.1),
           car=(0.85, 0.25, 0.2), road=(0.06, 0.06, 0.08), lane=(1.0, 0.95, 0.85), trash=(0.35, 0.3, 0.22), truck=(0.3, 0.75, 0.4),
           brain=(0.95, 0.68, 0.7), fluid=(0.3, 0.75, 1.0), cage=(0.7, 0.72, 0.78), rat=(0.9, 0.88, 0.85), building=(0.1, 0.12, 0.22),
           window=(1.0, 0.8, 0.45), lamp=(1.0, 0.85, 0.5), desk=(0.3, 0.2, 0.15), onair=(1.0, 0.2, 0.2), screen=(0.3, 0.7, 1.0))
def glassmat():
    m = bpy.data.materials.new("glass"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.6, 0.85, 1.0, 1); b.inputs["Roughness"].default_value = 0.05
    try: b.inputs["Transmission Weight"].default_value = 0.9
    except Exception: pass
    b.inputs["Alpha"].default_value = 0.25; 
    if hasattr(m, "blend_method"): m.blend_method = "BLEND"
    return m
def room(w=10, d=10, h=4):
    ground("floor", 40); cube(1, (-w/2, 0, h/2), "kwall", (0.2, d, h)); cube(1, (0, d/2, h/2), "kwall", (w, 0.2, h))
def lamp_light(loc, e=120, col=(1.0, 0.8, 0.5), size=1.0):
    l = bpy.data.lights.new("lamp", "POINT"); l.energy = e; l.color = col; l.shadow_soft_size = size
    o = bpy.data.objects.new("lamp", l); sc.collection.objects.link(o); o.location = loc; return o
def bedframe(loc=(0, 0, 0)):
    x, y, z = loc
    cube(1, (x, y, z + 0.35), "wood", (2.2, 1.6, 0.3)); cube(1, (x, y, z + 0.6), "bed", (2.1, 1.55, 0.25))
    cube(1, (x - 0.85, y, z + 0.82), "pillow", (0.4, 1.1, 0.2)); cube(1, (x - 1.1, y, z + 1.0), "wood", (0.1, 1.6, 1.0))

def scene_bedroom(p, F, side):
    mode = p.get("mode", "awake")
    world((0.012, 0.032, 0.022), 0.6); sun((0.9, 0.2, 0.4), 0.6); room(12, 12, 4.5)
    bedframe((0, 0, 0)); cube(1, (-1.4, 1.4, 0.4), "wood", (0.5, 0.5, 0.8))
    clk = cube(1, (-1.4, 1.4, 0.95), mat("screen", 3.0), (0.3, 0.12, 0.18))
    win = cube(1, (-5.9, -1.5, 2.6), mat("moon", 1.5), (0.05, 1.6, 1.2)); ico(0.35, (-7.5, -1.5, 3.4), mat("moon", 6.0), 2)
    lamp_light((-1.4, 1.4, 1.4), 60, (0.4, 0.7, 1.0))
    if mode == "sleep":
        pr, J = person((-0.2, 0, 0.75), "shirt2"); pr.rotation_euler = (0, -math.pi/2, 0)
        for f in range(1, F + 1, 4): key(pr, "location", f, (-0.2, 0, 0.75 + 0.02*math.sin(f*0.12)))
    else:
        pr, J = person((0.4, -0.6, 0.55), "shirt2", math.pi/2)
        for f in range(1, F + 1, 6): key(J["armR"], "rotation_euler", f, (-0.9 - 0.15*math.sin(f*0.1), 0, 0))
        if mode == "phone":
            ph = cube(1, (0.75, -0.25, 1.5), mat("screen", 4.0), (0.08, 0.22, 0.4))
            for f in range(1, F + 1, 3): key(ph, "scale", f, (0.08, 0.22, 0.4) if f < F*0.7 else (0.08, 0.22, 0.4*max(0.05, 1 - (f - F*0.7)/(F*0.3))))
    for f in range(1, F + 1, 8): key(clk, "scale", f, (0.3, 0.12, 0.18) if (f//8) % 2 else (0.3, 0.12, 0.17))
    camera((5, -6, 3.2), (3.5, -5, 2.6), (0, 0, 0.9), F, side, 30)

def scene_clock(p, F, side):
    world((0.012, 0.032, 0.022), 0.6); sun((0.6, 0.2, 0.6), 0.8); ground("floor", 40)
    R = 2.2; cyl(R, 0.3, (0, 0, R + 0.3), "white", 48, (math.pi/2, 0, 0)); cyl(R + 0.15, 0.25, (0, 0.05, R + 0.3), "machine", 48, (math.pi/2, 0, 0))
    for k in range(12):
        a = k*math.tau/12; cube(0.18, (R*0.82*math.sin(a), -0.2, R + 0.3 + R*0.82*math.cos(a)), mat("dark"), (0.6, 0.5, 1.2))
    hp = empty((0, -0.25, R + 0.3)); mp = empty((0, -0.3, R + 0.3))
    h = cube(1, (0, -0.25, R + 0.3 + 0.55), "dark", (0.12, 0.05, 1.1)); parent(h, hp)
    m = cube(1, (0, -0.3, R + 0.3 + 0.8), mat("treat", 2.0), (0.07, 0.05, 1.6)); parent(m, mp)
    turns = float(p.get("turns", 2))
    key(hp, "rotation_euler", 1, (0, 0, 0)); key(hp, "rotation_euler", F, (0, turns*math.tau/12, 0))
    key(mp, "rotation_euler", 1, (0, 0, 0)); key(mp, "rotation_euler", F, (0, turns*math.tau, 0))
    for fc in list(hp.animation_data.action.fcurves) + list(mp.animation_data.action.fcurves):
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    camera((3, -9, 3.5), (-2, -8, 3), (0, 0, R + 0.3), F, side, 34)

def scene_radio(p, F, side):
    world((0.012, 0.032, 0.022), 0.6); sun((0.7, 0.3, 0.8), 0.8); ground("road", 80)
    rr = random.Random(5)
    for k in range(14):                                                      # огни Таймс-сквер
        x = rr.uniform(-16, 16); y = rr.uniform(8, 20); hgt = rr.uniform(6, 14)
        cube(1, (x, y, hgt/2), "building", (rr.uniform(2, 4), 2, hgt))
        cube(1, (x, y - 1.05, hgt*0.6), mat(rr.choice(["onair", "screen", "window", "treat"]), 4.0), (1.6, 0.05, 1.2))
    booth = cube(1, (0, 0, 1.6), glassmat(), (4, 3, 3.2))
    cube(1, (0, 0.6, 0.5), "desk", (2.6, 1.0, 0.9)); cyl(0.05, 0.6, (0.5, 0.3, 1.25), "metal", 6); ico(0.12, (0.5, 0.3, 1.6), "dark", 2)
    sign = text3d("ON AIR", (0, -1.4, 3.6), "onair", 0.5); sign.rotation_euler = (math.pi/2, 0, 0)
    pr, J = person((0, 1.2, 0), "shirt", -math.pi/2)
    for f in range(1, F + 1, 4): key(J["armR"], "rotation_euler", f, (-0.6 - 0.25*math.sin(f*0.3), 0, 0))
    for k in range(6):
        cp, CJ = person((rr.uniform(-5, 5), rr.uniform(-6, -3.5), 0), rr.choice(["shirt", "shirt2"]), math.pi/2 + rr.uniform(-0.3, 0.3))
    camera((6, -10, 3), (3, -8, 2.4), (0, 0, 1.5), F, side, 30)

def scene_lab(p, F, side):
    world((0.012, 0.032, 0.022), 0.6); sun((0.6, 0.2, 0.5), 0.9); room(14, 12, 5)
    rr = random.Random(9)
    for row in range(2):
        for k in range(4):
            x = -3 + k*2.0; z = 0.9 + row*1.5
            cube(1, (x, 3.5, z - 0.5), "metal", (1.8, 1.2, 0.08))
            for q in range(7): cyl(0.015, 1.0, (x - 0.8 + q*0.27, 2.95, z), "cage", 4)
            rat = ico(0.16, (x + rr.uniform(-0.5, 0.5), 3.5, z - 0.32), "rat", 1, (1.6, 0.9, 0.8))
            for f in range(1, F + 1, 4): key(rat, "location", f, (x + 0.45*math.sin(f*0.08 + k + row*2), 3.5 + 0.2*math.cos(f*0.1 + k), z - 0.32))
    cube(1, (0, 3.5, 3.6), mat("lamp", 3.0), (8, 0.3, 0.1)); lamp_light((0, 2, 3.4), 200, (0.8, 0.9, 1.0), 2)
    scientist, SJ = person((3.5, 0.5, 0), "white", math.pi*0.8)
    camera((4, -6, 2.6), (1, -5, 2.4), (0, 3.2, 1.4), F, side, 32)

def brain_mesh(loc=(0, 0, 2), s=1.6):
    root = empty(loc); parts = []
    for side_ in (-1, 1):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=s, location=(loc[0], loc[1] + side_*s*0.48, loc[2]))
        h = bpy.context.active_object; h.scale = (1.25, 0.62, 0.85)
        rr = random.Random(3 + side_)
        for v in h.data.vertices: v.co *= 1 + 0.07*math.sin(v.co.x*9 + rr.random())*math.cos(v.co.z*8)
        finish(h, "brain"); parts.append(h)
    stem = cyl(0.3*s, 1.0*s, (loc[0] - 0.4*s, loc[1], loc[2] - 1.0*s), "brain", 8); parts.append(stem)
    for p_ in parts: parent(p_, root)
    return root
def scene_brain(p, F, side):
    """глимфатическая система: ночью «грузовички» жидкости вымывают мусор; без сна мусор копится"""
    mode = p.get("mode", "clean"); world((0.012, 0.032, 0.022), 0.6); sun((0.7, 0.2, 0.6), 1.0); ground("floor", 60)
    b = brain_mesh((0, 0, 2.4), 1.6); rr = random.Random(4)
    key(b, "rotation_euler", 1, (0, 0, -0.3)); key(b, "rotation_euler", F, (0, 0, 0.25))
    junk = []
    for k in range(40):
        a = rr.uniform(0, math.tau); r = rr.uniform(1.0, 2.0); zz = rr.uniform(1.4, 3.4)
        j = cube(0.12, (r*math.cos(a), r*math.sin(a)*0.8, zz), "trash", (1, 1, 1), (rr.random(), rr.random(), 0)); junk.append(j)
        if mode == "clean":
            f0 = 1 + int(F*0.8*k/40); key(j, "scale", f0, (1, 1, 1)); key(j, "scale", f0 + 8, (0.01, 0.01, 0.01))
        else:
            f0 = 1 + int(F*0.9*k/40); key(j, "scale", 1, (0.01, 0.01, 0.01)); key(j, "scale", f0, (0.01, 0.01, 0.01)); key(j, "scale", f0 + 6, (1.3, 1.3, 1.3))
    if mode == "clean":
        for k in range(10):                                                 # светящиеся потоки жидкости
            dot = ico(0.09, (0, 0, 0), mat("fluid", 6.0), 1); ph = k/10*math.tau
            for f in range(1, F + 1, 3):
                a = ph + f*0.06; key(dot, "location", f, (2.1*math.cos(a), 1.6*math.sin(a), 2.4 + 0.9*math.sin(a*2)))
    camera((6, -7, 4.5), (4, -6.5, 3.5), (0, 0, 2.3), F, side, 32)

def scene_city(p, F, side):
    """город ночью: мусоровозы ездят только ночью / их нет — мусор копится"""
    mode = p.get("mode", "trucks"); world((0.012, 0.032, 0.022), 0.6); sun((0.7, 0.2, 0.6), 0.7); ground("road", 120)
    rr = random.Random(11)
    for side_ in (-1, 1):
        for k in range(10):
            x = -20 + k*4.4; hgt = rr.uniform(4, 12); cube(1, (x, side_*8, hgt/2), "building", (3.6, 3.6, hgt))
            for q in range(int(hgt//1.5)):
                if rr.random() < 0.5: cube(1, (x + rr.uniform(-1.2, 1.2), side_*8 - side_*1.82, 1 + q*1.5), mat("window", 3.0), (0.5, 0.05, 0.6))
    for k in range(16): cube(1, (-30 + k*4, 0, 0.02), mat("lane", 1.5), (1.6, 0.15, 0.02))
    if mode == "trucks":
        for k in range(2):
            tk = empty((0, 0, 0)); body = cube(1, (0, 0, 1.0), "truck", (3.2, 1.6, 1.6)); cab = cube(1, (2.0, 0, 0.8), "white", (1.0, 1.5, 1.3))
            for wx in (-1.0, 1.2):
                for wy in (-0.8, 0.8): cyl(0.35, 0.25, (wx, wy, 0.35), "dark", 10, (math.pi/2, 0, 0))
            hl = ico(0.15, (2.55, 0.5, 0.8), mat("lamp", 8.0), 1); hl2 = ico(0.15, (2.55, -0.5, 0.8), mat("lamp", 8.0), 1)
            for o in [body, cab, hl, hl2] + [x for x in sc.objects if x.name.startswith("Cylinder") and x.parent is None]: parent(o, tk)
            y0 = -2 if k == 0 else 2
            key(tk, "location", 1, (-22 + k*10, y0, 0)); key(tk, "location", F, (8 + k*10, y0, 0))
    for k in range(30 if mode == "pile" else 6):
        x = rr.uniform(-15, 15); y = rr.choice([-5.6, 5.6]) + rr.uniform(-0.6, 0.6)
        tb = cube(0.6, (x, y, 0.3), "trash", (1, 1, rr.uniform(0.6, 1.4)), (0, 0, rr.random()))
        if mode == "pile":
            f0 = 1 + int(F*0.8*k/30); key(tb, "scale", 1, (0.01, 0.01, 0.01)); key(tb, "scale", f0, (0.01, 0.01, 0.01)); key(tb, "scale", f0 + 6, (1, 1, 1))
    camera((-14, -9, 6), (-4, -9, 4.5), (0, 0, 1.5), F, side, 28)

def scene_road(p, F, side):
    """ночное шоссе: машина, свет фар; drift — машину уводит, водитель «выключился»"""
    mode = p.get("mode", "drive"); world((0.012, 0.032, 0.022), 0.5); sun((0.7, 0.2, 0.6), 0.5); ground("grass", 200)
    cube(1, (0, 0, 0.01), "road", (200, 8, 0.02))
    dashes = []
    for k in range(40): dashes.append(cube(1, (-60 + k*4, 0, 0.03), mat("lane", 2.0), (1.8, 0.15, 0.02)))
    for k in (-1, 1): cube(1, (0, k*3.9, 0.03), mat("lane", 1.0), (200, 0.1, 0.02))
    car = empty((0, 0, 0)); body = cube(1, (0, 0, 0.6), "car", (3.6, 1.7, 0.7)); top = cube(1, (-0.2, 0, 1.15), "car", (2.0, 1.5, 0.55))
    hl = [ico(0.13, (1.82, dy, 0.65), mat("lamp", 10.0), 1) for dy in (-0.6, 0.6)]
    beam = cone(1.4, 7.0, (5.4, 0, 0.6), mat("lamp", 0.6), 12, (0, -math.pi/2, 0))
    for o in [body, top, beam] + hl: parent(o, car)
    sp = 0.9
    for f in range(1, F + 1, 3):
        drift = (max(0.0, f/F - 0.35)/0.65)**2*2.6 if mode == "drift" else 0.0
        key(car, "location", f, (f*sp*0.1, -1.9 + drift, 0)); key(car, "rotation_euler", f, (0, 0, 0.12*drift))
    camera((-8, -9, 4), (8, -8, 3.5), (6, -1, 0.8), F, side, 30)

def scene_drawer(p, F, side):
    """галлюцинация Триппа: открывает ящик — оттуда пламя (которого нет)"""
    world((0.012, 0.032, 0.022), 0.5); sun((0.7, 0.2, 0.6), 0.5); room(12, 12, 4)
    cube(1, (0, 2.5, 0.6), "wood", (2.2, 1.0, 1.2)); dr = cube(1, (0, 1.95, 0.85), "wood", (1.9, 0.9, 0.35))
    key(dr, "location", 1, (0, 1.95, 0.85)); key(dr, "location", int(F*0.25), (0, 1.3, 0.85))
    rr = random.Random(2); fl = []
    for k in range(14):
        c = cone(0.18 + rr.random()*0.15, 0.8 + rr.random()*0.7, (rr.uniform(-0.7, 0.7), 1.3 + rr.uniform(-0.25, 0.25), 1.4), mat("flame", 8.0), 6); fl.append(c)
        f0 = int(F*0.28)
        key(c, "scale", 1, (0.01, 0.01, 0.01)); key(c, "scale", f0, (0.01, 0.01, 0.01))
        for f in range(f0 + 2, F + 1, 2): key(c, "scale", f, (1, 1, 0.7 + 0.5*abs(math.sin(f*0.7 + k))))
    lf = lamp_light((0, 1.2, 2.2), 0.0, (1.0, 0.5, 0.15), 1.5)
    lf.data.energy = 0; lf.data.keyframe_insert("energy", frame=int(F*0.28))
    for f in range(int(F*0.3), F + 1, 2): lf.data.energy = 300 + 150*math.sin(f*0.9); lf.data.keyframe_insert("energy", frame=f)
    pr, J = person((0, -0.4, 0), "shirt", math.pi/2)
    key(J["armR"], "rotation_euler", int(F*0.25), (0, -1.3, 0)); key(J["armL"], "rotation_euler", int(F*0.3), (-2.4, 0, 0))
    camera((4, -5, 2.6), (2.5, -4, 2.2), (0, 1.5, 1.0), F, side, 30)

SCENES = dict(bedroom=scene_bedroom, clock=scene_clock, radio=scene_radio, lab=scene_lab, brain=scene_brain,
              city=scene_city, road=scene_road, drawer=scene_drawer)

# ---------- 3D из настоящих моделей Poly Haven (CC0): ночной стол с лампой, спальня, будильник ----------
def _ph_import(path, size, loc, rz=0.0, axis="max"):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new("ph", None); sc.collection.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    bpy.context.view_layer.update()
    def bbox():
        mn = [1e9]*3; mx = [-1e9]*3
        for o in new:
            if o.type != "MESH": continue
            for c in o.bound_box:
                w_ = o.matrix_world @ mathutils.Vector(c)
                for k in range(3): mn[k] = min(mn[k], w_[k]); mx[k] = max(mx[k], w_[k])
        return mn, mx
    mn, mx = bbox(); dims = [mx[k] - mn[k] for k in range(3)]
    ref = max(dims) if axis == "max" else dims[2]
    s_ = size/max(ref, 1e-4); root.scale = (s_, s_, s_); root.rotation_euler = (0, 0, rz); bpy.context.view_layer.update()
    mn, mx = bbox()
    root.location = (loc[0] - (mn[0] + mx[0])/2, loc[1] - (mn[1] + mx[1])/2, loc[2] - mn[2]); bpy.context.view_layer.update()
    mn, mx = bbox(); return root, mx[2]
def _ph(p, key):
    return (p.get("models") or {}).get(key)
def _night_room(w=9, d=9, h=3.6):
    world((0.012, 0.032, 0.022), 0.35)
    ground("floor", 40); cube(1, (-w/2, 0, h/2), "kwall", (0.15, d, h)); cube(1, (0, d/2, h/2), "kwall", (w, 0.15, h))
    win = cube(1, (-w/2 + 0.09, -1.0, 2.0), mat("moon", 0.8), (0.02, 1.4, 1.2))
    l = bpy.data.lights.new("moon", "AREA"); l.energy = 120; l.size = 1.5; l.color = (0.55, 0.75, 1.0)
    o = bpy.data.objects.new("moon", l); sc.collection.objects.link(o); o.location = (-w/2 + 0.6, -1.0, 2.0); o.rotation_euler = (0, math.radians(-90), 0)
def _warm(loc, e=60, size=0.25):
    l = bpy.data.lights.new("warm", "POINT"); l.energy = e; l.color = (1.0, 0.72, 0.4); l.shadow_soft_size = size
    o = bpy.data.objects.new("warm", l); sc.collection.objects.link(o); o.location = loc; return o

def scene_desk(p, F, side):
    """ночь, рабочий стол: лампа светит, будильник, книги, кружка — «ещё не спишь»"""
    _night_room()
    tbl = _ph(p, "table"); top = 0.75
    if tbl: _, top = _ph_import(tbl, 1.6, (0, 0.6, 0))
    else: cube(1, (0, 0.6, 0.72), "wood", (1.6, 0.8, 0.06)); [cyl(0.03, 0.72, (x, y, 0.36), "wood", 8) for x in (-0.7, 0.7) for y in (0.3, 0.9)]
    if _ph(p, "lamp"): _, lt = _ph_import(_ph(p, "lamp"), 0.5, (0.55, 0.75, top), -0.6, "z"); _warm((0.45, 0.6, lt - 0.05), 45)
    else: _warm((0.5, 0.7, top + 0.45), 45)
    if _ph(p, "clock"): _ph_import(_ph(p, "clock"), 0.16, (-0.2, 0.45, top), 0.4)
    if _ph(p, "book"): _ph_import(_ph(p, "book"), 0.3, (-0.55, 0.75, top), 0.2)
    if _ph(p, "mug"): _ph_import(_ph(p, "mug"), 0.11, (0.15, 0.35, top), 0.0)
    if _ph(p, "chair"): _ph_import(_ph(p, "chair"), 1.0, (0, -0.2, 0), math.pi, "z")
    camera((1.6, -2.2, top + 0.55), (1.1, -1.9, top + 0.45), (0, 0.55, top + 0.12), F, side, 40)

def scene_bedroom2(p, F, side):
    """спальня ночью: кровать, тумбочка, лампа, будильник"""
    _night_room()
    if _ph(p, "bed"): _, bt = _ph_import(_ph(p, "bed"), 2.1, (0.2, 0.9, 0), 0.0)
    else: bedframe((0.2, 0.9, 0)); bt = 0.7
    nt = 0.55
    if _ph(p, "nightstand"): _, nt = _ph_import(_ph(p, "nightstand"), 0.55, (-1.25, 1.6, 0), 0.0, "z")
    else: cube(1, (-1.25, 1.6, 0.27), "wood", (0.45, 0.4, 0.55))
    if _ph(p, "lamp"): _, lt = _ph_import(_ph(p, "lamp"), 0.45, (-1.3, 1.65, nt), 0.3, "z"); _warm((-1.3, 1.6, lt - 0.05), 35 if p.get("mode") != "sleep" else 12)
    else: _warm((-1.3, 1.6, nt + 0.4), 30)
    if _ph(p, "clock"): _ph_import(_ph(p, "clock"), 0.13, (-1.12, 1.45, nt), 0.5)
    camera((2.6, -2.6, 1.7), (2.0, -2.2, 1.5), (-0.2, 1.1, 0.6), F, side, 32)

def scene_clock2(p, F, side):
    """будильник крупно, медленный облёт, тёплый свет"""
    _night_room()
    cube(1, (0, 0.3, 0.37), "wood", (1.2, 0.8, 0.74))
    if _ph(p, "clock"): _ph_import(_ph(p, "clock"), 0.22, (0, 0.3, 0.74), 0.3)
    else: cyl(0.1, 0.05, (0, 0.3, 0.86), "white", 32, (math.pi/2, 0, 0))
    _warm((0.4, -0.1, 1.2), 35)
    camera((0.55, -0.6, 0.95), (-0.35, -0.6, 0.92), (0, 0.3, 0.84), F, side, 55)

SCENES.update(desk=scene_desk, bedroom2=scene_bedroom2, clock2=scene_clock2)

def style_post():
    st = STYLES.get(STYLE, {})
    meshes = [o for o in sc.objects if o.type == "MESH"]
    if st.get("outline"):
        m = bpy.data.materials.new("outline"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial"); mix = nt.nodes.new("ShaderNodeMixShader"); geo = nt.nodes.new("ShaderNodeNewGeometry")
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (0.02, 0.02, 0.03, 1)
        nt.links.new(geo.outputs["Backfacing"], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
        for o in meshes:
            if max(o.dimensions) > 30: continue
            o.data.materials.append(m); mod = o.modifiers.new("ol", "SOLIDIFY"); mod.thickness = 0.035; mod.offset = 1
            mod.use_flip_normals = True; mod.material_offset = len(o.data.materials) - 1
    if st.get("wire"):
        glow = bpy.data.materials.new("glow"); glow.use_nodes = True; b = glow.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (0.1, 0.9, 0.85, 1); b.inputs["Emission Color"].default_value = (0.15, 0.95, 0.9, 1); b.inputs["Emission Strength"].default_value = 4.0
        face = bpy.data.materials.new("face"); face.use_nodes = True; b2 = face.node_tree.nodes["Principled BSDF"]
        b2.inputs["Base Color"].default_value = (0.02, 0.06, 0.14, 1); b2.inputs["Emission Color"].default_value = (0.03, 0.2, 0.35, 1); b2.inputs["Emission Strength"].default_value = 0.6
        for o in meshes:
            o.data.materials.clear(); o.data.materials.append(face); o.data.materials.append(glow)
            if max(o.dimensions) > 30:
                mod = o.modifiers.new("w", "WIREFRAME"); mod.thickness = 0.02; mod.use_replace = False; mod.material_offset = 1; continue
            mod = o.modifiers.new("w", "WIREFRAME"); mod.thickness = 0.025; mod.use_replace = False; mod.material_offset = 1
def setup_render(outdir):
    sc.render.engine = "CYCLES"
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = "CUDA"; pr.get_devices()
    gpus = [d for d in pr.devices if d.type == "CUDA"]
    for d in pr.devices: d.use = (d.type == "CUDA")
    sc.cycles.device = "GPU" if gpus else "CPU"
    sc.cycles.samples = 16; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.05
    if STYLE == "toon": sc.cycles.transparent_max_bounces = 8
    sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1; sc.cycles.transmission_bounces = 1
    sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = "OPENIMAGEDENOISE"; sc.cycles.denoising_use_gpu = True
    except Exception: pass
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "PNG"; sc.render.filepath = os.path.join(outdir, "f_")
    return bool(gpus)

for job in JOBS:
    try:
        STYLE = job.get("style", "night"); VERTJ = bool(job.get("vert")); LENSK = 0.7 if VERTJ else 1.0; reset(job["frames"]); SCENES[job["scene"]](job.get("p", {}), job["frames"], job.get("side")); style_post()
        os.makedirs(job["dir"], exist_ok=True); g = setup_render(job["dir"])
        bpy.ops.render.render(animation=True)
        print(f"B3D_DONE {job['i']} gpu={g}", flush=True)
    except Exception as ex:
        print(f"B3D_FAIL {job['i']} {type(ex).__name__}: {str(ex)[:200]}", flush=True); traceback.print_exc()
'''
B3D_FPS = 30          # Blender рендерит 30 кадров/с, в сборке → 60
W, H = (1080, 1920) if VERT else (1920, 1080); SCL = 1080/720          # 1080p (то же, что в сборке)
def setup_blender():
    T = "/tmp/b3d"; os.makedirs(T, exist_ok=True)
    BL = glob.glob(f"{T}/blender-*/blender")
    if not BL:
        page = urllib.request.urlopen("https://download.blender.org/release/Blender4.2/", timeout=60).read().decode()
        ver = sorted(set(re.findall(r"blender-4\.2\.(\d+)-linux-x64\.tar\.xz", page)), key=int)[-1]
        url = f"https://download.blender.org/release/Blender4.2/blender-4.2.{ver}-linux-x64.tar.xz"
        print("Скачиваю Blender…", url, flush=True); urllib.request.urlretrieve(url, f"{T}/bl.tar.xz")
        subprocess.run(["tar", "-xf", f"{T}/bl.tar.xz", "-C", T], check=True); os.remove(f"{T}/bl.tar.xz")
        subprocess.run("timeout 120 apt-get -qq install -y libxi6 libxkbcommon0 libxrender1 libxxf86vm1 libxfixes3 libgl1 libsm6 > /dev/null 2>&1", shell=True)
        BL = glob.glob(f"{T}/blender-*/blender")
    return BL[0]
B3D_KEEP = {"PETER TRIPP · 1959", "RANDY GARDNER · 1963", "RANDY GARDNER · 1964", "8:00 AM · HOUR 0", "LIVE ON THE RADIO", "0 SURVIVORS", "NOBODY STEERING", "THE NIGHT CLEANING CREW", "ONLY AT NIGHT", "DAY 3",
            "PETER TRIPP, 1959", "THERE WAS NO FIRE", "DREAMING AWAKE", "13 HOURS", "THE NIGHT SHIFT", "SORTING THE DAY"}
def b3d_label(i, path):
    if VERT: return None
    lab = SPEC[i][1].get("label")
    if not lab or lab not in B3D_KEEP: return None        # подписываем только ключевые моменты
    from PIL import ImageDraw, ImageFont
    try: fnt = ImageFont.truetype(HUDF, int(40*SCL))
    except Exception:
        try: fnt = ImageFont.truetype(os.path.join(WORK, "Montserrat.ttf"), int(46*SCL)); fnt.set_variation_by_axes([800])
        except Exception: fnt = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(46*SCL))
    sp = SPOT[i] if i < len(SPOT) else None; cx = {"L": 0.72, "R": 0.28}.get(sp, 0.5)*W
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    bb = d.textbbox((0, 0), lab, font=fnt); tw, th = bb[2] - bb[0], bb[3] - bb[1]
    while tw > W*(0.5 if sp in ("L", "R") else 0.85) and fnt.size > 20:
        fnt = fnt.font_variant(size=fnt.size - 4)
        try: fnt.set_variation_by_axes([800])
        except Exception: pass
        bb = d.textbbox((0, 0), lab, font=fnt); tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x, y = int(W - tw - 70*SCL), int(60*SCL)
    d.rounded_rectangle([x - 26, y - 14, x + tw + 26, y + th + 26], radius=int(16*SCL), fill=(15, 23, 41, 190))
    d.rectangle([x - 26, y + th + 20, x + tw + 26, y + th + 26], fill=(63, 182, 176, 255))
    d.text((x, y - bb[1]), lab, font=fnt, fill=(255, 255, 255, 255)); im.save(path); return path
def render_b3d():
    jobs = []
    for i, (kind, params) in SPEC.items():
        if kind != "b3d" or i >= len(SH) or str(params.get("scene", "")).startswith("sil_"): continue
        if VERT and not (VK0 <= i <= VK1): continue
        out = os.path.join(WORK, CLIPDIR, f"s{i:03d}.mp4")
        if os.path.exists(out) and os.path.getsize(out) > 1000: continue
        p = {k: v for k, v in params.items() if k not in ("scene", "label", "fb")}
        if params["scene"] in ("desk", "bedroom2", "clock2"): p["models"] = PHM
        sp = SPOT[i] if i < len(SPOT) else None
        jobs.append(dict(i=i, scene=params["scene"], p=p, frames=int(math.ceil((DUR[i] + 0.4)*B3D_FPS)), side=sp if sp in ("L", "R") else None, style="night", vert=bool(VERT),
                         dir=os.path.join("/tmp/b3d_frames", f"s{i:03d}"), out=out))
    if not jobs: return
    try: BL = setup_blender()
    except Exception as ex: print("!!! Blender не скачался — 3D-кадры будут заменены графикой:", str(ex)[:120]); return
    lib = os.path.join(WORK, "_b3d_lib.py"); open(lib, "w").write(B3D_PY)
    try: ng = max(1, len([l for l in subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True).stdout.splitlines() if l.startswith("GPU")]))
    except Exception: ng = 1
    jobs.sort(key=lambda j: -j["frames"]); parts = [jobs[k::ng] for k in range(ng)]
    print(f"3D: {len(jobs)} сцен, {sum(j['frames'] for j in jobs)} кадров, видеокарт: {ng}", flush=True)
    import threading, time as _t
    t0 = _t.time(); procs = []
    def pump(pr, k):
        for line in pr.stdout:
            if line.startswith(("B3D_DONE", "B3D_FAIL")) or ("Error" in line and "EGL" not in line):
                print(f"  [видеокарта {k}] {line.strip()[:170]}  ({_t.time() - t0:.0f} c)", flush=True)
    for k, part in enumerate(parts):
        if not part: continue
        jf = os.path.join(WORK, f"_b3d_jobs{k}.json"); json.dump(part, open(jf, "w"))
        env = dict(os.environ, CUDA_VISIBLE_DEVICES=str(k))
        pr = subprocess.Popen([BL, "-b", "--python", lib, "--", jf], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
        th = threading.Thread(target=pump, args=(pr, k)); th.start(); procs.append((pr, th))
    for pr, th in procs: pr.wait(); th.join()
    ok = 0
    for j in jobs:
        n = len(glob.glob(os.path.join(j["dir"], "f_*.png")))
        if n < 3: continue
        try: lab = b3d_label(j["i"], os.path.join(j["dir"], "_label.png"))
        except Exception as ex: print(f"  подпись кадра {j['i']} не получилась: {ex}"); lab = None
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(B3D_FPS), "-i", os.path.join(j["dir"], "f_%04d.png")]
        if lab: cmd += ["-i", lab, "-filter_complex", f"[0:v]scale={W}:{H}:flags=lanczos,fps={FPS}[v];[v][1:v]overlay=0:0[o]", "-map", "[o]"]
        else: cmd += ["-vf", f"scale={W}:{H}:flags=lanczos,fps={FPS}"]
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", j["out"]]
        os.makedirs(os.path.dirname(j["out"]), exist_ok=True)
        if subprocess.run(cmd).returncode == 0: ok += 1
    print(f"3D готово: {ok} из {len(jobs)} сцен за {(_t.time() - t0)/60:.1f} мин (не получившиеся заменятся графикой)", flush=True)

B3D_DESC = {"desk": "a desk at night with a glowing desk lamp, an alarm clock and books", "bedroom2": "a dark bedroom at night with a bed, a nightstand and a lamp",
            "clock2": "an alarm clock on a table at night", "bedroom": "a cozy bedroom at night with a bed and a person", "clock": "a big clock", "radio": "a glass radio booth with a DJ at a microphone and city lights",
            "lab": "a laboratory with rat cages on shelves", "brain": "a 3D model of a human brain", "city": "a city street at night with buildings",
            "road": "a car driving on a highway at night", "drawer": "a room where flames come out of an open drawer"}
SIL_HTML = r'''<!DOCTYPE html><html><head><meta charset="utf-8"><style>html,body{margin:0;width:1920px;height:1080px;overflow:hidden;background:#000}</style></head><body>
<svg id="svg" width="1920" height="1080" viewBox="0 0 1920 1080" xmlns="http://www.w3.org/2000/svg">
<defs>
 <radialGradient id="wall" cx=".46" cy=".42" r=".75"><stop id="w0" offset="0" stop-color="#d9a964"/><stop id="w1" offset=".38" stop-color="#8a6a4a"/><stop id="w2" offset=".75" stop-color="#33393a"/><stop offset="1" stop-color="#1c2224"/></radialGradient>
 <filter id="fiber" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.75 0.09" numOctaves="3" seed="4"/><feColorMatrix type="matrix" values="0 0 0 0 0.5 0 0 0 0 0.45 0 0 0 0 0.4 0 0 0 0.2 0"/></filter>
 <filter id="cut" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency="0.05" numOctaves="2" seed="7" result="w"/><feDisplacementMap in="SourceGraphic" in2="w" scale="3" xChannelSelector="R" yChannelSelector="G" result="d"/><feDropShadow in="d" dx="4" dy="6" stdDeviation="5" flood-color="#000" flood-opacity=".45"/></filter>
 <filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="22"/></filter>
</defs>
<g id="cam">
 <rect x="-300" y="-300" width="2520" height="1680" fill="url(#wall)"/>
 <rect x="-300" y="-300" width="2520" height="1680" filter="url(#fiber)"/>
 <g id="back"></g><g id="shad" opacity=".34"></g><g id="glow"></g><g id="mid" filter="url(#cut)"></g><g id="fx"></g><g id="front" filter="url(#cut)"></g>
</g>
</svg>
<script>
{
const NS="http://www.w3.org/2000/svg",$=i=>document.getElementById(i),INK="#141414",CREAM="#f1e6cf";
const el=(p,t,a)=>{const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);p.appendChild(e);return e;};
const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),E=u=>{u=cl(u);return u*u*(3-2*u)},R=(a,x,y)=>`rotate(${a} ${x} ${y})`;
const Q=new URLSearchParams(location.search),SCENE=Q.get("scene")||"tripp",D=parseFloat(Q.get("dur")||"8");
function wall(c0,c1,c2){$("w0").setAttribute("stop-color",c0);$("w1").setAttribute("stop-color",c1);$("w2").setAttribute("stop-color",c2);}
const FLOOR=1046;
function desk(par,y=840){ // table: top slab + two legs + floor (legs of people under the table stay visible)
 el(par,"path",{fill:INK,d:`M-300 ${y} H2300 V${y+30} H-300Z`});
 [[240,y+28],[1860,y+28]].forEach(([x,yy])=>el(par,"path",{fill:INK,d:`M${x} ${yy} h34 l6 ${Math.max(60,FLOOR-yy)} h-46Z`}));
 el(par,"rect",{x:-300,y:Math.max(FLOOR,y+40),width:2700,height:600,fill:INK});}
// ---- head (neck pivot 820,520), facing right ----
function head(g,o={}){const h=el(g,"g",{});
 el(h,"path",{fill:INK,d:"M790 530 L795 480 L850 478 L860 528 Z"});
 el(h,"path",{fill:INK,d:"M780 485 Q735 450 742 380 Q750 300 830 285 Q900 278 925 330 Q935 352 930 372 L962 410 Q966 420 948 424 L944 432 L960 444 L955 452 L942 452 Z"});
 const jaw=el(h,"g",{});el(jaw,"path",{fill:INK,d:"M942 450 L950 462 Q954 476 940 482 L944 492 Q944 512 912 515 Q870 520 845 500 L800 480 L870 440 Z"});
 if(o.hat){el(h,"path",{fill:INK,d:"M735 330 H945 V345 H735Z M770 330 V170 H905 V330Z"});}
 else if(o.pony){el(h,"path",{fill:INK,d:"M742 400 Q722 330 770 296 Q830 262 900 290 Q930 306 928 340 Q890 318 850 322 Q800 330 790 392 Z"});el(h,"path",{fill:INK,d:"M752 330 Q700 330 690 390 Q684 440 712 470 Q706 420 730 380 Z"});el(h,"circle",{cx:752,cy:332,r:14,fill:INK});}
 else el(h,"path",{fill:INK,d:"M745 395 Q712 372 730 340 Q712 300 752 292 Q756 255 795 268 Q815 236 845 262 Q880 240 895 272 Q935 266 928 305 Q960 318 935 340 Q900 318 860 320 Q800 324 790 380 Z"});
 if(o.phones){el(h,"path",{fill:"none",stroke:INK,"stroke-width":16,d:"M770 390 Q790 230 915 300"});el(h,"ellipse",{fill:INK,cx:790,cy:405,rx:34,ry:44});}
 if(o.mic){el(h,"path",{fill:"none",stroke:INK,"stroke-width":7,"stroke-linecap":"round",d:"M792 430 Q850 530 978 482"});el(h,"ellipse",{cx:984,cy:480,rx:14,ry:11,fill:INK});}
 const eye=o.noeye?null:el(h,"ellipse",{cx:895,cy:372,rx:9,ry:10,fill:o.eyec||"#d9a964"});
 const lid=o.noeye?null:el(h,"rect",{x:880,y:355,width:32,height:0,fill:INK});
 return {h,jaw,eye,lid};}
// ---- brain inside the head (head coordinates): cerebrum with folds, cerebellum, brain stem ----
function brain(par,o={}){const g=el(par,"g",{}),B={g};
 const OUT="M772 392 C760 344 796 306 846 302 C902 298 936 334 932 374 C938 400 918 424 892 424 L846 426 C826 438 798 434 784 420 C774 412 770 402 772 392Z";
 el(g,"path",{d:"M832 424 Q838 450 842 474 L858 474 Q852 446 850 424Z",fill:o.stem||"#b9ae95"});                                  // brain stem
 el(g,"path",{d:"M786 414 Q790 438 818 440 Q842 438 846 424 Q824 420 800 410Z",fill:o.cb||"#c8bda3",stroke:"#8f8572","stroke-width":2}); // cerebellum
 B.out=el(g,"path",{d:OUT,fill:o.fill||"#ddd3b8",stroke:"#8f8572","stroke-width":3});
 const cp=el($("svg").querySelector("defs"),"clipPath",{id:"brc"+(o.id||"")});el(cp,"path",{d:OUT});B.clip="url(#brc"+(o.id||"")+")";
 B.inner=el(g,"g",{"clip-path":B.clip});
 B.front=el(B.inner,"path",{d:"M884 300 C918 310 940 340 934 376 L898 380 C902 350 894 322 878 304Z",fill:o.front||"#ddd3b8"});   // prefrontal (calm voice)
 const F=el(g,"g",{fill:"none",stroke:"#9c917b","stroke-width":3,"stroke-linecap":"round"});
 ["M800 330 q14 -10 26 2 q12 12 26 0","M860 318 q12 8 24 -2","M786 362 q16 -12 30 0 q14 12 30 -2 q14 -12 28 2","M886 350 q12 10 26 -2",
  "M792 396 q14 -10 28 2 q14 10 28 -2","M870 398 q14 -8 26 4","M846 304 q-6 40 6 70 q8 22 -4 50"].forEach(d=>el(F,"path",{d}));
 B.amg=[846,392];return B;}
// ---- seated person (hips ~720,860), with chair, thighs, shins and feet ----
function seated(par,o={}){const root=el(par,"g",{}),P={root};
 if(!o.nolegs){const lg=el(root,"g",{});P.legs=lg;
  el(lg,"path",{fill:INK,d:"M560 905 H790 V928 H560Z M585 926 h22 v120 h-22Z M748 926 h22 v120 h-22Z"});          // chair seat + legs
  el(lg,"path",{fill:INK,d:"M612 838 Q700 826 880 832 Q930 836 936 870 Q938 898 900 902 L640 908 Q600 906 600 874 Z"}); // thigh
  const sh=el(lg,"g",{});P.shin=sh;el(sh,"path",{fill:INK,d:"M872 862 Q900 852 930 866 L948 1018 L898 1022 Z"});           // shin
  el(sh,"path",{fill:INK,d:"M890 1010 L950 1008 Q1010 1012 1016 1036 L1018 1048 L888 1048 Z"});}                         // shoe
 const torso=el(root,"g",{});P.torso=torso;
 if(o.chair){el(torso,"path",{fill:INK,d:"M560 880 L575 620 Q570 590 600 585 L612 590 L600 880Z"});}
 el(torso,"path",{fill:INK,d:o.coat?"M592 880 Q575 700 635 595 Q690 512 790 508 Q858 512 888 556 Q915 600 908 690 L902 880 Z":"M600 878 Q585 700 640 600 Q690 520 790 515 Q850 518 880 560 Q905 600 900 680 L895 878 Z"});
 const arm=el(torso,"g",{});P.arm=arm;
 el(arm,"path",{fill:INK,d:"M786 568 Q852 552 874 606 L934 756 Q944 790 912 802 L880 798 L816 650 Z"});
 const fore=el(arm,"g",{});P.fore=fore;
 el(fore,"circle",{cx:905,cy:781,r:27,fill:INK});                                                                          // elbow: no gap when the forearm bends
 el(fore,"path",{fill:INK,d:"M884 760 Q900 748 925 760 L1074 784 Q1098 790 1092 812 L1076 820 L900 806 Q878 796 884 760Z"});
 el(fore,"path",{fill:INK,d:"M1068 780 Q1098 770 1118 786 Q1128 800 1112 812 L1076 822 Z"});                                    // hand
 const H=head(torso,o);Object.assign(P,{head:H.h,jaw:H.jaw,eye:H.eye,lid:H.lid});
 return P;}
// ---- standing person, feet at (0,0), height ~800, facing right ----
function standing(par,o={}){const root=el(par,"g",{}),P={root};
 const body=el(root,"g",{});P.body=body;
 P.legB=el(body,"path",{fill:INK,d:"M-46 -360 L-58 -14 L-70 0 H-4 L-6 -14 L8 -350Z"});
 P.legF=el(body,"path",{fill:INK,d:"M-4 -360 L18 -16 L14 0 H96 Q100 -16 80 -22 L62 -26 L50 -360Z"});
 if(o.dress)el(body,"path",{fill:INK,d:"M-60 -560 Q0 -590 50 -560 L110 -330 H-120 Z"});
 el(body,"path",{fill:INK,d:o.coat?"M-78 -350 Q-92 -540 -42 -600 Q0 -628 50 -608 Q96 -578 92 -496 L104 -240 H-98 Z":"M-72 -342 Q-86 -530 -40 -596 Q0 -625 50 -604 Q90 -574 86 -490 L78 -342 Z"});
 const arm=el(body,"g",{});P.arm=arm; // shoulder (10,-578)
 el(arm,"path",{fill:INK,d:"M-18 -592 Q24 -606 40 -576 L62 -392 Q64 -366 42 -366 L20 -370 L-2 -578Z"});
 el(arm,"path",{fill:INK,d:"M22 -380 Q50 -394 66 -376 Q76 -352 56 -338 Q34 -330 22 -348Z"});                                   // hand
 const hg=el(body,"g",{transform:"translate(-8 -600) scale(.88) translate(-820 -520)"});const H=head(hg,o);Object.assign(P,{head:H.h,jaw:H.jaw,eye:H.eye,lid:H.lid});
 return P;}
function place(g,x,y,s=1,flip=false){g.setAttribute("transform",`translate(${x} ${y}) scale(${flip?-s:s} ${s})`);}
function zText(par){const Z=[];const g=el(par,"g",{"font-family":"Georgia,DejaVu Serif,serif","font-weight":"700","font-style":"italic",fill:CREAM});for(let i=0;i<3;i++){const t=el(g,"text",{"font-size":64+i*28,opacity:0});t.textContent="Z";Z.push(t);}
 return (t,x,y,t0)=>Z.forEach((z,i)=>{const s=t0+i*0.5,u=((t-s)%2.4+2.4)%2.4/2.4;z.setAttribute("x",x+i*64+18*Math.sin(u*6));z.setAttribute("y",y-i*64-110*u);z.setAttribute("opacity",t>s?Math.sin(Math.PI*u):0);});}
function blink(P,t,extra=0){if(!P.lid)return;const b=((t%3.3)<.2)?1:0;P.lid.setAttribute("height",b?26:extra);}
const talk=t=>Math.max(0,Math.sin(t*10.5)*Math.sin(t*2.7+1));
const SC={};
// ======================= SCENES =======================
SC.tripp=()=>{const M=seated($("mid"),{phones:1}),S=seated($("shad"),{phones:1});
 // ON AIR + mic + mug
 el($("glow"),"ellipse",{cx:1480,cy:190,rx:330,ry:170,fill:"#ff5a3c",opacity:.35,filter:"url(#soft)",id:"rg"});
 const sign=el($("mid"),"g",{});el(sign,"rect",{x:1300,y:130,width:360,height:120,rx:14,fill:INK});el(sign,"rect",{x:1316,y:146,width:328,height:88,rx:8,fill:"#e04a3a"});
 const tx=el(sign,"text",{x:1480,y:212,"text-anchor":"middle","font-family":"Georgia,DejaVu Serif,serif","font-weight":"700","font-size":64,fill:INK});tx.textContent="ON AIR";
 el(sign,"path",{d:"M1400 130 V60 M1560 130 V60",stroke:INK,"stroke-width":8});
 el($("mid"),"path",{fill:"none",stroke:INK,"stroke-width":12,d:"M1120 -40 L1100 230 L1010 330"});el($("mid"),"rect",{x:975,y:315,width:56,height:104,rx:28,fill:INK,transform:"rotate(35 1003 367)"});
 const mug=el(M.fore,"g",{});el(mug,"path",{fill:INK,"fill-rule":"evenodd",d:"M1060 700 H1150 L1142 830 Q1140 845 1125 845 H1085 Q1070 845 1068 830 Z M1150 725 Q1195 725 1192 765 Q1188 800 1146 800 L1147 784 Q1175 784 1176 763 Q1177 741 1150 741 Z"});
 const st=[0,1,2].map(i=>el(mug,"path",{fill:"none",stroke:CREAM,"stroke-width":7,"stroke-linecap":"round",opacity:.8}));
 desk($("front"));const zz=zText($("fx"));
 return t=>{const u=t/D;
  const sipA=.55*D,sip=E((t-sipA)/.7)*(1-E((t-sipA-1.8)/.7)),tk=sip>0.05?0:talk(t);
  M.jaw.setAttribute("transform",R(9*tk,880,440));M.head.setAttribute("transform",R(2*Math.sin(t*1.3)-8*sip,820,520));
  M.arm.setAttribute("transform",R(-38*sip,820,600));M.fore.setAttribute("transform",R(-52*sip,905,780));mug.setAttribute("transform",R(30*sip,1100,790));
  st.forEach((p,i)=>{const x=1085+i*24,ph=t*2+i;p.setAttribute("d",`M${x} 690 q${-14*Math.sin(ph)} -26 0 -52 q${14*Math.sin(ph+1)} -26 0 -52`);});
  const wide=E((t-sipA-1.9)/.3);blink(M,t,Math.max(0,9-12*wide));M.eye.setAttribute("ry",10+3*wide);M.eye.setAttribute("rx",9+3*wide);
  const dr=E((t-.15*D)/(.3*D));S.root.setAttribute("transform","translate(300 -20) translate(760 860) scale(1.12) translate(-760 -860)");
  S.torso.setAttribute("transform",R(20*dr,720,860));S.head.setAttribute("transform",R(58*dr+3*Math.sin(t*1.6)*dr,820,520));
  S.jaw.setAttribute("transform",R(9*tk*(1-dr),880,440));S.arm.setAttribute("transform",R(30*dr,820,600));S.fore.setAttribute("transform",R(20*dr,905,780));
  zz(t,1380,600,.4*D);$("rg").setAttribute("opacity",.3+.1*Math.sin(t*1.8));};};
SC.offer=()=>{ // a hand slides an open briefcase with green money toward you
 const M=seated($("mid"),{chair:1});place(M.root,-180,0,1);
 el($("glow"),"ellipse",{id:"mg",cx:1250,cy:760,rx:300,ry:120,fill:"#4fd18b",opacity:0,filter:"url(#soft)"});
 const bc=el($("front"),"g",{});const lid=el(bc,"g",{});
 el(bc,"path",{fill:INK,d:"M-210 0 H210 V-120 H-210Z"});el(bc,"path",{fill:"none",stroke:INK,"stroke-width":12,d:"M-50 -120 V-150 H50 V-120"});
 const cash=el(bc,"g",{opacity:0}),bills=[];for(let r=0;r<2;r++)for(let c=0;c<5;c++){const x=-190+c*78,y=-118-r*30,g=el(cash,"g",{});el(g,"rect",{x,y:y-26,width:70,height:28,rx:3,fill:"#3fbf7a"});el(g,"rect",{x:x+26,y:y-22,width:18,height:20,rx:9,fill:"#2a8a56"});bills.push([g,x+35,y]);}
 el(lid,"path",{fill:INK,d:"M-210 -120 H210 V-140 H-210Z"});
 const hand=el($("front"),"g",{});el(hand,"path",{fill:INK,d:"M0 -20 Q-30 -60 10 -70 L80 -60 L900 -80 V40 L60 30 Q-10 30 0 -20Z"});
 desk($("front"));
 return t=>{const u=t/D,s=E(u/.35),op=E((u-.38)/.2);
  const x=1800-560*s;bc.setAttribute("transform",`translate(${x} 840)`);hand.setAttribute("transform",`translate(${x+215} 800)`);
  lid.setAttribute("transform",R(-105*op,-210,-130));$("mg").setAttribute("opacity",.55*op);bc.querySelector("g[opacity]")?.setAttribute("opacity",op);cash.setAttribute("opacity",op);bills.forEach(([g,x,y],k)=>{const p=E((u-.4-k*.022)/.06),j=Math.sin(Math.PI*p)*18;g.setAttribute("transform",`translate(0 ${-j}) translate(${x} ${y}) scale(${.4+.6*p}) translate(${-x} ${-y})`);});
  M.head.setAttribute("transform",R(-4*op+2*Math.sin(t*1.2),820,520));M.eye.setAttribute("ry",10+5*op);M.eye.setAttribute("rx",9+5*op);blink(M,t);
  M.jaw.setAttribute("transform",R(10*op,880,440));
  const reach=E((u-.55)/.18),jump=Math.sin(Math.PI*cl((u-.4)/.12));M.torso.setAttribute("transform",`translate(0 ${-28*jump}) `+R(12*reach,720,860));hand.setAttribute("transform",`translate(${x+215+260*E((u-.5)/.25)} 800)`);M.arm.setAttribute("transform",R(-22*reach,820,600));M.fore.setAttribute("transform",R(-14*reach,905,780));};};
SC.allnighter=()=>{ wall("#8c7a62","#4c4640","#22282b");
 const M=seated($("mid"),{});
 el($("glow"),"ellipse",{id:"lg",cx:1170,cy:720,rx:170,ry:150,fill:"#8fd3ff",opacity:.45,filter:"url(#soft)"});el($("glow"),"ellipse",{cx:960,cy:420,rx:90,ry:120,fill:"#8fd3ff",opacity:.25,filter:"url(#soft)"});
 const lap=el($("mid"),"g",{});el(lap,"path",{fill:INK,d:"M1090 840 L1260 600 L1280 612 L1120 840Z"});el(lap,"path",{fill:INK,d:"M1000 828 H1240 V840 H1000Z"});
 el(lap,"path",{fill:"#bfe6ff",d:"M1098 828 L1255 615 L1262 620 L1108 830Z",opacity:.9});
 // window with moon
 const w=el($("back"),"g",{});el(w,"rect",{x:260,y:120,width:300,height:360,fill:"#2a3340"});el(w,"circle",{cx:470,cy:210,r:42,fill:CREAM});
 el($("mid"),"path",{fill:INK,"fill-rule":"evenodd",d:"M240 100 H580 V500 H240Z M260 120 V480 H560 V120Z M400 120 V480 M260 300 H560"});el($("mid"),"path",{d:"M400 120 V480 M260 300 H560",stroke:INK,"stroke-width":14});
 // cans
 [0,1,2].forEach(i=>el($("mid"),"rect",{x:1320+i*70,y:760-(i==1?0:0),width:50,height:80,rx:8,fill:INK}));
 desk($("front"));
 const moon=w.querySelector("circle");
 return t=>{M.fore.setAttribute("transform",`translate(${9*Math.sin(t*14)} ${7*Math.abs(Math.sin(t*9))})`);M.arm.setAttribute("transform",R(3*Math.sin(t*7),820,600));M.torso.setAttribute("transform",R(2.5*Math.sin(t*1.4),720,860));moon.setAttribute("cy",210+40*t/D);moon.setAttribute("cx",470-60*t/D);
  const nod=E(((t%3.2)-2.2)/.4)*(1-E(((t%3.2)-2.7)/.2)),yw=E((t/D-.3)/.08)*(1-E((t/D-.5)/.08));M.head.setAttribute("transform",R(14*nod-10*yw,820,520));M.jaw.setAttribute("transform",R(26*yw,880,440));blink(M,t,8+6*nod+14*yw);
  $("lg").setAttribute("opacity",.38+.08*Math.sin(t*3));};};
SC.undertaker=()=>{ // doctor walks in; his shadow is an undertaker with a shovel
 const M=seated($("mid"),{phones:1});place(M.root,-260,0,1);
 const door=el($("back"),"g",{});el(door,"rect",{id:"dl",x:1420,y:180,width:300,height:866,fill:"#f3dcaa",opacity:0});
 el($("mid"),"path",{fill:INK,"fill-rule":"evenodd",d:"M1400 160 H1740 V1046 H1400Z M1420 180 V1046 H1720 V180Z"});
 const Dr=standing($("mid"),{coat:1});const bag=el(Dr.arm,"g",{});el(bag,"rect",{x:15,y:-370,width:110,height:80,rx:12,fill:INK});el(bag,"path",{d:"M70 -350 V-310 M50 -330 H90",stroke:"#e04a3a","stroke-width":12});
 const Sh=standing($("shad"),{coat:1,hat:1,noeye:1});const sv=el(Sh.arm,"g",{});el(sv,"path",{fill:INK,d:"M30 -700 L45 -700 L60 -330 L45 -330Z M20 -340 H90 L80 -250 Q55 -230 30 -250Z"});
 desk($("front"),900);
 return t=>{const u=t/D,w=E(u/.45),x=1820-520*w,step=Math.sin(t*7)*(1-E((u-.42)/.05));
  $("dl").setAttribute("opacity",.9*E(u/.12));place(Dr.root,x,1046,1.02,true);Dr.legF.setAttribute("transform",R(14*step,20,-330));Dr.legB.setAttribute("transform",R(-14*step,-20,-330));
  Sh.root.setAttribute("transform",`translate(${x-260} 1046) scale(-1.16 1.16)`);Sh.arm.setAttribute("transform",R(-35,10,-560));Sh.legF.setAttribute("transform",R(14*step,20,-330));Sh.legB.setAttribute("transform",R(-14*step,-20,-330));
  const sc=E((u-.3)/.15);M.torso.setAttribute("transform",`translate(${-40*sc} 0) `+R(-8*sc,720,860));M.eye.setAttribute("ry",10+6*sc);M.eye.setAttribute("rx",9+6*sc);
  M.jaw.setAttribute("transform",R(16*sc,880,440));M.root.setAttribute("transform",`translate(${-260+4*Math.sin(t*40)*sc} 0)`);if(M.lid)M.lid.setAttribute("height",0);};};
SC.alarm=()=>{ // 8 AM: sun in window, clock rings, sleeper sits up
 wall("#e2b77a","#9a7550","#3a3b38");
 el($("back"),"rect",{x:1180,y:140,width:420,height:380,fill:"#f6e2bf"});el($("glow"),"circle",{id:"sun",cx:1390,cy:520,r:110,fill:"#ff8a3c",filter:"url(#soft)"});
 const sun=el($("back"),"circle",{id:"sun2",cx:1390,cy:520,r:80,fill:"#ff8a3c"});
 el($("mid"),"path",{fill:INK,"fill-rule":"evenodd",d:"M1160 120 H1620 V540 H1160Z M1180 140 V520 H1600 V140Z"});el($("mid"),"path",{d:"M1390 140 V520 M1180 330 H1600",stroke:INK,"stroke-width":14});
 // bed
 el($("mid"),"path",{fill:INK,d:"M180 700 H1000 V860 H180Z M160 560 H200 V900 H160Z M980 640 H1020 V900 H980Z"});
 const P=seated($("mid"),{});place(P.root,102,71,.72);
 el($("front"),"path",{fill:INK,d:"M300 700 Q360 650 600 668 L990 650 L990 730 H300Z"}); // blanket
 const ck=el($("mid"),"g",{});el(ck,"circle",{cx:0,cy:0,r:55,fill:INK});el(ck,"circle",{cx:0,cy:0,r:42,fill:"#ff8a3c"});el(ck,"path",{d:"M0 0 V-30 M0 0 H22",stroke:INK,"stroke-width":7,"stroke-linecap":"round"});
 el(ck,"path",{fill:INK,d:"M-40 -40 a22 22 0 0 1 30 -22 Z M40 -40 a22 22 0 0 0 -30 -22Z M-35 45 L-45 65 M35 45 L45 65"});
 const ring=el($("fx"),"g",{fill:"none",stroke:CREAM,"stroke-width":7,"stroke-linecap":"round"});["M-80 -40 q-14 30 0 60","M-104 -60 q-24 50 0 100","M80 -40 q14 30 0 60","M104 -60 q24 50 0 100"].forEach(d=>el(ring,"path",{d}));
 el($("mid"),"rect",{x:1060,y:760,width:140,height:140,fill:INK});desk($("front"),900);
 return t=>{const u=t/D,up=E((u-.35)/.12);
  ck.setAttribute("transform",`translate(${1130+6*Math.sin(t*45)} 700) rotate(${4*Math.sin(t*37)})`);ring.setAttribute("transform","translate(1130 700)");ring.setAttribute("opacity",.6+.4*Math.sin(t*12));
  $("sun").setAttribute("cy",520-140*E(u));$("sun2").setAttribute("cy",520-140*E(u));
  P.root.setAttribute("transform",`translate(102 71) scale(.72) `+R(-90*(1-up),720,860));P.arm.setAttribute("opacity",up>.6?1:0);P.eye.setAttribute("ry",10+5*up);P.eye.setAttribute("rx",9+5*up);if(P.lid)P.lid.setAttribute("height",up>.5?0:26);};};
SC.desk=()=>{ wall("#9b8a6a","#4e4740","#202528");
 const M=seated($("mid"),{});
 el($("glow"),"path",{d:"M1260 330 L1050 840 L1520 840 Z",fill:"#ffd25a",opacity:.55,filter:"url(#soft)"});
 const lamp=el($("mid"),"g",{});el(lamp,"path",{fill:INK,d:"M1300 840 H1420 V820 H1300Z M1355 820 L1360 540 L1240 400 L1255 390 L1375 530 L1370 820Z"});el(lamp,"path",{fill:INK,d:"M1180 300 L1330 360 L1290 420 L1160 380Z"});
 el($("mid"),"path",{fill:"#ffe08a",d:"M1185 382 L1288 422 L1282 430 L1180 392Z"});
 // wall clock 1:00
 el($("mid"),"circle",{cx:420,cy:250,r:95,fill:INK});el($("mid"),"circle",{cx:420,cy:250,r:78,fill:"#cdbb95"});el($("mid"),"path",{d:"M420 250 V185 M420 250 L452 222",stroke:INK,"stroke-width":9,"stroke-linecap":"round"});const sec=el($("mid"),"path",{d:"M420 262 V182",stroke:"#9a3b2b","stroke-width":4});
 el($("mid"),"path",{fill:INK,d:"M1000 830 H1180 V842 H1000Z M1010 815 H1170 V830 H1010Z"});
 desk($("front"));
 return t=>{const c=(t%2.7)/2.7,dr=E((c-.2)/.5),jerk=E((c-.75)/.06);const a=34*dr*(1-jerk);
  M.head.setAttribute("transform",R(a,820,520));M.torso.setAttribute("transform",R(5*dr*(1-jerk),720,860));blink(M,t,6+20*dr*(1-jerk));
  sec.setAttribute("transform",R(t*60,420,250));M.fore.setAttribute("transform",`translate(${10*Math.sin(t*6)*(1-dr)} ${4*Math.abs(Math.sin(t*12))*(1-dr)})`);M.arm.setAttribute("transform",R(4*Math.sin(t*3)*(1-dr)+8*dr,820,600));};};
SC.ruler=()=>{ wall("#e0c08a","#8e7254","#30353a");
 const Sub=seated($("mid"),{});place(Sub.root,-120,0,1);
 const Sci=standing($("mid"),{coat:1});place(Sci.root,1500,920,1,true);
 el($("glow"),"rect",{id:"rgl",x:1040,y:180,width:60,height:500,fill:"#ffd23f",opacity:.35,filter:"url(#soft)"});
 const ru=el($("mid"),"g",{});el(ru,"rect",{x:-22,y:0,width:44,height:440,rx:6,fill:"#ffd23f",stroke:INK,"stroke-width":5});for(let i=1;i<11;i++)el(ru,"path",{d:`M-22 ${i*40} h${i%5?16:28}`,stroke:INK,"stroke-width":4});
 const top=el($("front"),"g",{});el(top,"path",{fill:INK,d:"M1095 185 Q1060 170 1040 195 L1058 222 Q1080 212 1098 220 L1470 400 L1490 350Z"});
 // subject hand open (cut-out "pinch") at bottom
 const hand=el($("front"),"g",{});el(hand,"path",{fill:INK,d:"M800 760 L1020 720 Q1050 715 1050 735 L1045 745 L1020 742 L1050 700 L1062 708 L1040 760 L1080 760 Q1090 775 1070 782 L820 800Z"});
 desk($("front"),900);
 return t=>{const u=t/D,dropT=.3*D,catchT=dropT+.55,ft=cl(t-dropT,0,catchT-dropT),y=200+0.5*3300*ft*ft;
  ru.setAttribute("transform",`translate(1065 ${y})`);$("rgl").setAttribute("y",y-60);
  const cg=E((t-catchT)/.12);hand.setAttribute("transform",`translate(0 ${-8*cg})`);
  Sub.eye.setAttribute("ry",10+4*cg);Sub.head.setAttribute("transform",R(10*E((t-dropT)/.4),820,520));blink(Sub,t);};};
SC.switchoff=()=>{ wall("#8f8472","#454240","#1d2124");
 const P=seated($("mid"),{noeye:1});P.arm.setAttribute("opacity",0);
 const br=el(P.head,"g",{transform:"translate(800 352) scale(.74) translate(-845 -375)"});   // brain drawn inside the skull, head coordinates
 const zones=[["M772 380 Q760 330 805 312 Q840 300 858 320 L850 380 Z"],["M858 320 Q880 300 905 318 Q925 335 918 362 L850 380 Z"],
  ["M772 380 L850 380 L842 432 Q800 440 780 418 Z"],["M850 380 L918 362 Q930 395 905 420 L842 432 Z"]];
 const Z_=zones.map(([d])=>{const g=el(br,"g",{});const gl=el(g,"path",{d,fill:"#ffd23f",filter:"url(#soft)",opacity:.8});const c=el(g,"path",{d,fill:"#ffd23f",stroke:INK,"stroke-width":3});return [gl,c];});
 [["M790 350 q15 -12 30 0 q15 12 30 0"],["M865 335 q12 10 26 0"],["M792 405 q14 -10 28 0 q14 10 28 0"],["M862 395 q12 -10 26 0"]].forEach(([d])=>el(br,"path",{d,fill:"none",stroke:"#b0861a","stroke-width":4,"stroke-linecap":"round"}));
 const eye=el(P.head,"ellipse",{cx:895,cy:372,rx:11,ry:12,fill:"#f1e6cf"});const pup=el(P.head,"circle",{cx:899,cy:373,r:5,fill:INK});
 return t=>{const u=t/D;
  P.root.setAttribute("transform",`translate(${-1150+40*u} -500) scale(2.3)`);
  Z_.forEach(([g,c],i)=>{const off=E((u-.15-i*.17)/.06);g.setAttribute("opacity",(.6+.3*Math.sin(t*5+i))*(1-off));c.setAttribute("fill",off>.5?"#4a4436":"#ffd23f");});
  pup.setAttribute("cx",899+2*Math.sin(t*0.9));P.head.setAttribute("transform",R(1.5*Math.sin(t*1.1)+14*E((u-.2)/.75),820,520));
  P.torso.setAttribute("transform",`translate(0 ${2*Math.sin(t*1.7)})`);};};
SC.phone=()=>{ wall("#7f7a70","#3e3c3c","#1b1e21");
 const P=seated($("mid"),{});P.arm.setAttribute("opacity",0);place(P.root,-500,-120,1.25);
 const ph=el($("front"),"g",{});el(ph,"rect",{x:0,y:0,width:330,height:620,rx:44,fill:INK});const scr=el(ph,"rect",{x:22,y:40,width:286,height:540,rx:26,fill:"#cfe6ff"});
 const bat=el(ph,"g",{});el(bat,"rect",{x:95,y:240,width:130,height:64,rx:10,fill:"none",stroke:INK,"stroke-width":9});el(bat,"rect",{x:225,y:258,width:12,height:28,fill:INK});const lvl=el(bat,"rect",{x:104,y:249,width:10,height:46,fill:"#e8322a"});
 const hnd=el($("front"),"path",{fill:INK,d:"M1160 1100 L1200 860 Q1220 820 1260 830 L1300 900 L1380 860 Q1420 850 1420 880 L1390 1100Z"});
 el($("glow"),"ellipse",{id:"pg",cx:1300,cy:500,rx:300,ry:330,fill:"#cfe6ff",opacity:.4,filter:"url(#soft)"});
 return t=>{const u=t/D,dim=Math.floor(cl(u/.8)*4)/4;ph.setAttribute("transform",`translate(1150 ${220+6*Math.sin(t*1.5)})`);
  scr.setAttribute("opacity",1-.8*dim);$("pg").setAttribute("opacity",.4*(1-.85*dim));lvl.setAttribute("opacity",.6+.4*Math.sin(t*4));
  blink(P,t,8+16*dim);P.head.setAttribute("transform",R(6*dim+3*Math.sin(t*1.3),820,520));const sg=E((u-.6)/.4);ph.setAttribute("transform",`translate(1150 ${220+6*Math.sin(t*1.5)+90*sg}) rotate(${10*sg} 165 310)`);hnd.setAttribute("transform",`translate(${20*sg} ${6*Math.sin(t*1.5)+90*sg}) rotate(${10*sg} 1300 900)`);};};
SC.car=()=>{ wall("#4e5a63","#2b3238","#15191c");
 const road=el($("front"),"g",{});el($("front"),"rect",{x:-300,y:860,width:2700,height:600,fill:INK});const dashes=el($("fx"),"g",{});
 for(let i=0;i<14;i++)el(dashes,"rect",{x:i*200,y:930,width:110,height:14,fill:CREAM,opacity:.7});
 const beam=el($("glow"),"path",{id:"beam",d:"M1340 760 L2000 640 L2000 900 Z",fill:"#fff2c0",opacity:.5,filter:"url(#soft)"});
 const poles=el($("back"),"g",{});for(let i=0;i<5;i++){const g=el(poles,"g",{});el(g,"rect",{x:0,y:330,width:16,height:540,fill:"#0e1114",opacity:.55});el(g,"path",{d:"M8 340 Q8 300 70 300 H120",stroke:"#0e1114","stroke-width":12,fill:"none",opacity:.55});el(g,"ellipse",{cx:120,cy:310,rx:28,ry:10,fill:"#ffe7a0",opacity:.8});}
 const car0=el($("mid"),"g",{transform:"translate(975 845) scale(1.3) translate(-975 -845)"});const car=el(car0,"g",{});el(car,"path",{fill:INK,"fill-rule":"evenodd",d:"M600 840 L603 760 Q606 738 640 735 L730 732 L800 628 Q812 615 835 615 H995 Q1012 615 1025 628 L1120 722 L1300 738 Q1350 745 1352 775 L1352 840Z M818 636 H902 V718 H758Z M918 636 H992 Q1002 636 1010 645 L1083 718 H918Z"});
 el(car,"rect",{x:1330,y:752,width:22,height:18,rx:4,fill:"#fff2c0"});
 const wh=[];[760,1200].forEach(x=>{const g=el(car,"g",{});el(g,"circle",{cx:x,cy:845,r:62,fill:INK});el(g,"circle",{cx:x,cy:845,r:24,fill:"#5a6168"});el(g,"rect",{x:x-4,y:785,width:8,height:120,fill:INK});wh.push([g,x]);});
 const drv=el(car,"g",{});const H=head(drv,{});drv.setAttribute("transform","translate(965 718) scale(.27) translate(-820 -520)");
 return t=>{const u=t/D;dashes.setAttribute("transform",`translate(${-((t*900)%200)} 0)`);wh.forEach(([g,x])=>g.setAttribute("transform",R(t*600,x,845)));
  const sl=E((u-.35)/.15);H.h.setAttribute("transform",R(50*sl,820,520));if(H.lid)H.lid.setAttribute("height",8+20*sl);
  car.setAttribute("transform",`translate(0 ${3*Math.sin(t*20)}) `+R(-2.5*sl*Math.sin(t*1.5),975,845));
  [...poles.children].forEach((g,i)=>g.setAttribute("transform",`translate(${2300-((t*1100+i*520)%2800)} 0)`));
  beam.setAttribute("transform",R(-3*sl*Math.sin(t*1.5),1340,760));};};
SC.rats=()=>{ wall("#c9d3cc","#6c7a74","#1d2523");
 el($("glow"),"path",{id:"lc",d:"M900 110 L520 840 L1300 840 Z",fill:"#eaf6ff",opacity:.5,filter:"url(#soft)"});
 el($("mid"),"path",{fill:INK,d:"M880 0 V70 M840 70 H960 L930 110 H870Z",stroke:INK,"stroke-width":10});
 el($("mid"),"path",{fill:"#f4fbff",d:"M872 108 H928 L920 118 H880Z"});
 const ck=el($("mid"),"g",{transform:"translate(1040 -10)"});el(ck,"circle",{cx:300,cy:230,r:85,fill:INK});el(ck,"circle",{cx:300,cy:230,r:70,fill:"#dfe6e1"});
 const hh=el(ck,"path",{d:"M300 230 V185",stroke:INK,"stroke-width":9,"stroke-linecap":"round"}),mh=el(ck,"path",{d:"M300 230 V170",stroke:INK,"stroke-width":5,"stroke-linecap":"round"});
 const W_=[];
 [[640,560],[1080,560]].forEach(([cx,cy],k)=>{const g=el($("mid"),"g",{});
  el(g,"rect",{x:cx-180,y:cy-170,width:360,height:280,fill:"none",stroke:INK,"stroke-width":10});
  for(let x=cx-150;x<cx+180;x+=30)el(g,"path",{d:`M${x} ${cy-170} V${cy+110}`,stroke:INK,"stroke-width":4,opacity:.8});
  el(g,"rect",{x:cx-195,y:cy+105,width:390,height:22,fill:INK});
  const wh=el(g,"g",{});el(wh,"circle",{cx,cy:cy-5,r:95,fill:"none",stroke:INK,"stroke-width":9});
  for(let a=0;a<6;a++)el(wh,"path",{d:`M${cx} ${cy-5} L${cx+95*Math.cos(a*Math.PI/3)} ${cy-5+95*Math.sin(a*Math.PI/3)}`,stroke:INK,"stroke-width":4});
  el(g,"path",{d:`M${cx} ${cy-5} L${cx-30} ${cy+105} M${cx} ${cy-5} L${cx+30} ${cy+105}`,stroke:INK,"stroke-width":8});
  const rat=el(g,"g",{});el(rat,"ellipse",{cx:0,cy:0,rx:36,ry:19,fill:INK});el(rat,"ellipse",{cx:34,cy:-6,rx:20,ry:13,fill:INK});
  el(rat,"circle",{cx:30,cy:-20,r:9,fill:INK});el(rat,"circle",{cx:42,cy:-9,r:3,fill:"#eaf6ff"});
  el(rat,"path",{d:"M-34 2 Q-70 10 -80 -12",fill:"none",stroke:INK,"stroke-width":5,"stroke-linecap":"round"});
  const lg=[0,1].map(j=>el(rat,"rect",{x:-18+j*28,y:12,width:7,height:16,fill:INK}));
  W_.push([wh,rat,lg,cx,cy,k]);});
 const Sci=standing($("mid"),{coat:1});const cb=el(Sci.arm,"g",{});el(cb,"rect",{x:35,y:-440,width:70,height:95,fill:INK});el(cb,"rect",{x:45,y:-425,width:50,height:65,fill:"#eaf6ff"});
 desk($("front"),860);
 return t=>{const u=t/D;
  W_.forEach(([wh,rat,lg,cx,cy,k])=>{const sp=(k?1.2:1)*(1-.25*u);wh.setAttribute("transform",R(-t*220*sp,cx,cy-5));
   rat.setAttribute("transform",`translate(${cx} ${cy+62-6*Math.abs(Math.sin(t*14+k))})`);lg.forEach((l,j)=>l.setAttribute("transform",R(28*Math.sin(t*14+j*Math.PI+k),-14+j*28,12)));});
  hh.setAttribute("transform",R(t*80,300,230));mh.setAttribute("transform",R(t*960,300,230));
  place(Sci.root,1560,1046,.95,true);Sci.arm.setAttribute("transform",R(-35-8*Math.sin(t*2),10,-560));
  Sci.head.setAttribute("transform",R(4*Math.sin(t*1.1),820,520));blink(Sci,t);
  $("lc").setAttribute("opacity",.45+.05*Math.sin(t*2));};};
SC.carshop=()=>{ wall("#e2c08e","#9a7a56","#33373a");
 const M=seated($("mid"),{chair:1});place(M.root,-180,0,1);
 const mug=el(M.fore,"g",{});el(mug,"path",{fill:INK,"fill-rule":"evenodd",d:"M1060 700 H1150 L1142 830 Q1140 845 1125 845 H1085 Q1070 845 1068 830 Z M1150 725 Q1195 725 1192 765 Q1188 800 1146 800 L1147 784 Q1175 784 1176 763 Q1177 741 1150 741 Z"});
 const st=[0,1,2].map(i=>el(mug,"path",{fill:"none",stroke:CREAM,"stroke-width":7,"stroke-linecap":"round",opacity:.8}));
 const bub=el($("fx"),"g",{opacity:0});
 [[760,250,16],[805,205,26],[870,160,38]].forEach(([x,y,r])=>el(bub,"circle",{cx:x,cy:y,r,fill:CREAM}));
 el(bub,"ellipse",{cx:1290,cy:250,rx:390,ry:200,fill:CREAM});
 [[1000,160,90],[1150,100,110],[1350,90,120],[1540,140,100],[1610,260,90],[1500,380,100],[1250,410,110],[1040,370,95],[960,260,80]].forEach(([x,y,r])=>el(bub,"circle",{cx:x,cy:y,r,fill:CREAM}));
 const car=el(bub,"g",{});
 el(car,"path",{fill:"#e0443a",d:"M-230 40 L-222 -5 Q-215 -25 -180 -30 L-110 -38 L-40 -88 Q-20 -100 20 -100 H90 Q120 -100 150 -70 L190 -38 L215 -32 Q240 -25 240 0 L240 40Z"});
 el(car,"path",{fill:"#f6dcc0",d:"M-25 -80 Q-12 -90 15 -90 H45 V-42 H-70Z M60 -90 H88 Q108 -90 130 -68 L158 -42 H60Z",opacity:.9});
 const wls=[-140,150].map(x=>{const g=el(car,"g",{});el(g,"circle",{cx:x,cy:42,r:40,fill:INK});el(g,"circle",{cx:x,cy:42,r:16,fill:"#9a9a9a"});el(g,"rect",{x:x-3,y:4,width:6,height:76,fill:"#9a9a9a"});return [g,x];});
 const shine=el(car,"path",{d:"M-200 -20 L-170 -20 L-120 30 L-150 30Z",fill:"#fff",opacity:.6});
 const spd=el(bub,"g",{stroke:"#c9a77a","stroke-width":8,"stroke-linecap":"round"});[[0,-40],[10,0],[-10,35]].forEach(([dx,dy])=>el(spd,"path",{d:`M${1000+dx} ${260+dy} h-90`}));
 desk($("front"));
 return t=>{const u=t/D,b=E((u-.12)/.15);
  bub.setAttribute("opacity",b);bub.setAttribute("transform",`translate(${(1-b)*-60} ${50+(1-b)*60})`);
  car.setAttribute("transform",`translate(${1290+18*Math.sin(t*1.3)} ${270+4*Math.sin(t*9)}) scale(${.9+.1*b})`);
  wls.forEach(([g,x])=>g.setAttribute("transform",R(t*500,x,42)));shine.setAttribute("transform",`translate(${((t*260)%600)} 0)`);
  spd.setAttribute("opacity",.5+.5*Math.sin(t*6));
  const dream=E((u-.2)/.2);M.head.setAttribute("transform",R(-10*dream+2*Math.sin(t*1.2),820,520));
  M.jaw.setAttribute("transform",R(5*dream,880,440));M.eye.setAttribute("ry",10-4*dream);M.eye.setAttribute("rx",9+3*dream);blink(M,t);
  const sip=E((u-.62)/.12)*(1-E((u-.86)/.1));M.arm.setAttribute("transform",R(-38*sip,820,600));M.fore.setAttribute("transform",R(-52*sip,905,780));mug.setAttribute("transform",R(30*sip,1100,790));
  st.forEach((p,i)=>{const x=1085+i*24,ph=t*2+i;p.setAttribute("d",`M${x} 690 q${-14*Math.sin(ph)} -26 0 -52 q${14*Math.sin(ph+1)} -26 0 -52`);});};};
// ======================= EP7 · JOHN =======================
const J={phones:1,mic:1};
function winMoon(x,y,w,h,moon=true){const g=el($("back"),"g",{});el(g,"rect",{x,y,width:w,height:h,fill:"#26303d"});
 if(moon)el(g,"circle",{cx:x+w*.7,cy:y+h*.28,r:Math.min(w,h)*.12,fill:CREAM});
 el($("mid"),"path",{fill:INK,"fill-rule":"evenodd",d:`M${x-20} ${y-20} H${x+w+20} V${y+h+20} H${x-20}Z M${x} ${y} V${y+h} H${x+w} V${y}Z`});
 el($("mid"),"path",{d:`M${x+w/2} ${y} V${y+h} M${x} ${y+h/2} H${x+w}`,stroke:INK,"stroke-width":12});return g;}
function wclock(x,y,r,hh,mm){el($("mid"),"circle",{cx:x,cy:y,r:r+16,fill:INK});el($("mid"),"circle",{cx:x,cy:y,r,fill:"#cdbb95"});
 const a=(hh%12+mm/60)*30,b=mm*6;el($("mid"),"path",{d:`M${x} ${y} L${x+r*.5*Math.sin(a*Math.PI/180)} ${y-r*.5*Math.cos(a*Math.PI/180)} M${x} ${y} L${x+r*.8*Math.sin(b*Math.PI/180)} ${y-r*.8*Math.cos(b*Math.PI/180)}`,stroke:INK,"stroke-width":9,"stroke-linecap":"round"});}
function mugAt(par,x,y,s=1){const g=el(par,"g",{transform:`translate(${x} ${y}) scale(${s})`});el(g,"path",{fill:INK,"fill-rule":"evenodd",d:"M-45 -130 H45 L38 -8 Q36 0 25 0 H-25 Q-36 0 -38 -8 Z M45 -105 Q88 -105 86 -66 Q83 -32 42 -32 L43 -48 Q70 -48 71 -67 Q72 -89 45 -89 Z"});return g;}
function steam(par,x,y){const st=[0,1,2].map(i=>el(par,"path",{fill:"none",stroke:CREAM,"stroke-width":7,"stroke-linecap":"round",opacity:.75}));
 return t=>st.forEach((p,i)=>{const xx=x+i*24,ph=t*2+i;p.setAttribute("d",`M${xx} ${y} q${-14*Math.sin(ph)} -26 0 -52 q${14*Math.sin(ph+1)} -26 0 -52`);});}
function monitor(par,x,y,w,h,col){const g=el(par,"g",{});el(g,"rect",{x:x-12,y:y-12,width:w+24,height:h+24,rx:10,fill:INK});const scr=el(g,"rect",{x,y,width:w,height:h,fill:col});
 el(g,"path",{fill:INK,d:`M${x+w/2-14} ${y+h+12} h28 l14 ${840-(y+h+12)-12} h-56Z M${x+w/2-70} 828 h140 v12 h-140Z`});return {g,scr};}

// HOOK: 3 a.m., John talks to the coffee machine
SC.coffee=()=>{ wall("#3d4a5c","#232b36","#11161c");
 winMoon(260,300,280,300);wclock(700,330,58,3,0);
 el($("glow"),"circle",{id:"cg",cx:1250,cy:380,r:160,fill:"#ff4a3a",opacity:.45,filter:"url(#soft)"});
 // counter with cabinets
 el($("mid"),"path",{fill:INK,d:"M980 640 H2300 V662 H980Z"});el($("mid"),"path",{fill:"#1b1f24",d:"M1000 662 H2300 V1100 H1000Z"});
 [1040,1300,1560].forEach(x=>{el($("mid"),"rect",{x,y:690,width:230,height:300,rx:6,fill:"none",stroke:INK,"stroke-width":8});el($("mid"),"rect",{x:x+190,y:830,width:12,height:50,rx:6,fill:INK});});
 // espresso machine
 const mc=el($("mid"),"g",{});
 el(mc,"path",{fill:INK,d:"M1120 640 V330 Q1120 290 1160 290 H1370 Q1410 290 1410 330 V640Z"});                   // body
 el(mc,"rect",{x:1135,y:250,width:260,height:44,rx:8,fill:INK});                                               // cup warmer tray
 mugAt(mc,1190,250,.45);mugAt(mc,1260,250,.45);
 el(mc,"rect",{x:1150,y:320,width:230,height:80,rx:10,fill:"#2b2f33"});                                       // panel
 const led=el(mc,"circle",{cx:1188,cy:360,r:16,fill:"#ff4a3a"});
 [1240,1290,1340].forEach(x=>el(mc,"circle",{cx:x,cy:360,r:13,fill:"#4a4f55"}));
 el(mc,"rect",{x:1190,y:430,width:150,height:34,rx:6,fill:"#2b2f33"});                                        // group head
 el(mc,"path",{fill:INK,d:"M1250 464 h30 v18 h-30Z M1340 440 h96 q10 0 10 10 q0 10 -10 10 h-96Z"});            // spout + handle
 el(mc,"rect",{x:1160,y:606,width:210,height:18,rx:4,fill:"#2b2f33"});                                        // drip tray
 const cup=mugAt($("mid"),1265,606,.62);const drip=el($("fx"),"rect",{x:1262,y:484,width:6,height:14,rx:3,fill:"#6b4a2e"});
 const sm=steam($("fx"),1242,522);
 const P=standing($("mid"),J);place(P.root,840,1040,1.0);
 el($("front"),"rect",{x:-300,y:1040,width:2700,height:400,fill:INK});
 return t=>{const tk=talk(t*.9);P.jaw.setAttribute("transform",R(10*tk,880,440));
  P.head.setAttribute("transform",R(8+3*Math.sin(t*1.1),820,520));P.body.setAttribute("transform",R(4+1.5*Math.sin(t*.8),0,-20));
  P.arm.setAttribute("transform",R(-58+3*Math.sin(t*2.1)*tk,10,-578));blink(P,t,12);
  const on=.55+.45*Math.sin(t*2.4);led.setAttribute("opacity",on);$("cg").setAttribute("opacity",.25+.25*on);sm(t);
  const dc=(t%1.1)/1.1;drip.setAttribute("y",484+110*dc*dc);drip.setAttribute("opacity",dc<.9?1:0);};};

// DAY 1: John at the dispatch desk, screens with moving trucks, phone buzzing
SC.dispatch=()=>{ wall("#7d8a96","#3c4650","#1a2026");
 el($("glow"),"ellipse",{cx:1350,cy:520,rx:520,ry:260,fill:"#7fc4ff",opacity:.35,filter:"url(#soft)"});
 const mons=[[980,330,290,185],[1310,300,330,210],[1680,330,280,185]].map(([x,y,w,h])=>monitor($("mid"),x,y,w,h,"#9fd3ff"));
 const dots=[];mons.forEach(({scr},k)=>{const x=+scr.getAttribute("x"),y=+scr.getAttribute("y"),w=+scr.getAttribute("width"),h=+scr.getAttribute("height");
  for(let i=0;i<4;i++)el($("mid"),"path",{d:`M${x+10} ${y+h*(i+.5)/4} H${x+w-10} M${x+w*(i+.5)/4} ${y+8} V${y+h-8}`,stroke:"#5f8fb8","stroke-width":3});
  for(let i=0;i<3;i++)dots.push([el($("mid"),"rect",{width:22,height:14,rx:3,fill:INK}),x,y,w,h,i+k*3]);});
 const P=seated($("mid"),J);place(P.root,-60,0,1);
 const ph=el($("mid"),"g",{});el(ph,"rect",{x:-60,y:-40,width:120,height:40,rx:10,fill:INK});el(ph,"rect",{x:-70,y:-70,width:140,height:26,rx:13,fill:INK});
 const ring=el($("fx"),"g",{fill:"none",stroke:CREAM,"stroke-width":6,"stroke-linecap":"round"});["M-95 -60 q-14 22 0 44","M95 -60 q14 22 0 44"].forEach(d=>el(ring,"path",{d}));
 desk($("front"));
 return t=>{dots.forEach(([d,x,y,w,h,i])=>{const u=((t*.07*(1+i%3*.4)+i*.37)%1),hz=i%2;
   d.setAttribute("x",hz?x+12+(w-46)*u:x+w*((i%4)+.5)/4-11);d.setAttribute("y",hz?y+h*((i%4)+.5)/4-7:y+10+(h-34)*u);});
  const look=Math.sin(t*.9);P.head.setAttribute("transform",R(-6+8*look,820,520));P.jaw.setAttribute("transform",R(8*talk(t),880,440));blink(P,t);
  P.fore.setAttribute("transform",`translate(${8*Math.sin(t*9)} ${4*Math.abs(Math.sin(t*13))})`);
  const buzz=(t%2.2)<1.1?1:0;ph.setAttribute("transform",`translate(${1530+5*Math.sin(t*60)*buzz} 828)`);ring.setAttribute("transform","translate(1530 800)");ring.setAttribute("opacity",buzz);};};

// DAY 1: the $500 bet; coworkers laugh, cash slapped on the desk
SC.bet=()=>{ wall("#c9b48c","#7c6a52","#2c2e2f");
 el($("glow"),"ellipse",{id:"bg",cx:1080,cy:820,rx:260,ry:90,fill:"#4fd18b",opacity:0,filter:"url(#soft)"});
 const P=seated($("mid"),J);place(P.root,-260,0,1);
 const A=standing($("mid"),{});place(A.root,1380,1046,1.1,true);
 const B=standing($("mid"),{});place(B.root,1660,1046,1.16,true);
 const cash=el($("front"),"g",{opacity:0});for(let k=0;k<5;k++){const g=el(cash,"g",{transform:`translate(${940+k*10} ${768-k*9}) rotate(${-6+k*3}) scale(1.4)`});el(g,"rect",{x:0,y:0,width:150,height:58,rx:5,fill:"#3fbf7a"});el(g,"circle",{cx:75,cy:29,r:18,fill:"#2a8a56"});}
 desk($("front"));
 return t=>{const u=t/D,slap=E((u-.32)/.08);
  [A,B].forEach((Q,i)=>{const lb=Math.abs(Math.sin(t*(7+i)))*E((u-.12)/.1);Q.body.setAttribute("transform",`translate(0 ${-6*lb}) `+R(-4*lb,0,-30));Q.jaw.setAttribute("transform",R(14*lb,880,440));Q.head.setAttribute("transform",R(-8*lb,820,520));blink(Q,t+i);});
  A.arm.setAttribute("transform",R(-70+45*slap,10,-560));cash.setAttribute("opacity",slap);$("bg").setAttribute("opacity",.5*slap);
  const hand=E((u-.62)/.12);P.head.setAttribute("transform",R(4-6*hand,820,520));P.jaw.setAttribute("transform",R(0,880,440));
  P.arm.setAttribute("transform",R(-118*hand,800,585));P.fore.setAttribute("transform",R(28*hand,905,780));blink(P,t,0);};};

// DAY 1 evening: red light, John brakes a beat too late
SC.redlight=()=>{ wall("#c47a4a","#6a3c34","#1d1a22");
 el($("back"),"circle",{cx:420,cy:470,r:120,fill:"#ffb066",opacity:.8});
 const sky=el($("back"),"g",{});[[200,620,260,300],[520,560,180,360],[760,600,220,320],[1500,580,240,340],[1800,620,300,300]].forEach(([x,y,w,h])=>el(sky,"rect",{x,y,width:w,height:h,fill:"#3a2a30",opacity:.8}));
 el($("front"),"rect",{x:-300,y:860,width:2700,height:600,fill:INK});
 el($("front"),"rect",{x:1470,y:880,width:120,height:14,fill:CREAM,opacity:.85});
 const tl=el($("mid"),"g",{});el(tl,"rect",{x:1640,y:160,width:22,height:700,fill:INK});el(tl,"rect",{x:1590,y:120,width:122,height:330,rx:22,fill:INK});
 const lamps=[0,1,2].map(i=>el(tl,"circle",{cx:1651,cy:180+i*100,r:36,fill:"#3a3a3a"}));
 el($("glow"),"circle",{id:"rg",cx:1651,cy:180,r:120,fill:"#ff3b2f",opacity:0,filter:"url(#soft)"});
 const car=el($("mid"),"g",{});el(car,"path",{fill:INK,"fill-rule":"evenodd",d:"M600 840 L603 760 Q606 738 640 735 L730 732 L800 628 Q812 615 835 615 H995 Q1012 615 1025 628 L1120 722 L1300 738 Q1350 745 1352 775 L1352 840Z M818 636 H902 V718 H758Z M918 636 H992 Q1002 636 1010 645 L1083 718 H918Z"});
 const wh=[760,1200].map(x=>{const g=el(car,"g",{});el(g,"circle",{cx:x,cy:845,r:62,fill:INK});el(g,"circle",{cx:x,cy:845,r:24,fill:"#5a6168"});el(g,"rect",{x:x-4,y:785,width:8,height:120,fill:INK});return [g,x];});
 const drv=el(car,"g",{});const H=head(drv,{});drv.setAttribute("transform","translate(965 718) scale(.27) translate(-820 -520)");
 const brk=el(car,"rect",{x:598,y:760,width:12,height:24,fill:"#ff3b2f",opacity:0});
 return t=>{const u=t/D,red=u>.25;lamps[0].setAttribute("fill",red?"#ff3b2f":"#3a3a3a");lamps[2].setAttribute("fill",red?"#3a3a3a":"#5ad16a");lamps[1].setAttribute("fill",(u>.18&&u<.25)?"#ffb340":"#3a3a3a");
  $("rg").setAttribute("opacity",red?.6:0);
  const tb=.42,tt=u*D,tBr=tb*D,v=(1180)/(tBr+.275);let x;
  if(tt<tBr)x=-1000+v*tt;else{const dtt=tt-tBr,dec=v/0.55;x=-1000+v*tBr+(dtt<.55?v*dtt-dec*dtt*dtt/2:v*.55/2);}
  const stop=tt>tBr&&tt<tBr+.9?Math.sin(Math.PI*cl((tt-tBr-.45)/.45))*(tt>tBr+.45?1:0):0;
  car.setAttribute("transform",`translate(${x} 0) `+R(2.2*stop,1352,840));brk.setAttribute("opacity",tt>tBr?1:0);
  wh.forEach(([g,xx])=>g.setAttribute("transform",R(x*.9,xx,845)));
  H.h.setAttribute("transform",R(tt>tBr+.4?-10*E((tt-tBr-.4)/.2):0,820,520));if(H.eye){H.eye.setAttribute("ry",tt>tBr+.4?15:10);}};};

// DAY 2 morning: third coffee, eyes like slits
SC.cups=()=>{ wall("#d8c9a0","#8a7a5c","#2e3032");
 winMoon(1380,120,380,360,false);el($("glow"),"ellipse",{cx:1570,cy:300,rx:260,ry:220,fill:"#fff1b8",opacity:.5,filter:"url(#soft)"});
 const P=seated($("mid"),J);place(P.root,-120,0,1);
 const m3=mugAt(P.fore,1040,800,.8);const sp=el(P.fore,"rect",{x:1030,y:660,width:10,height:120,rx:4,fill:INK});
 mugAt($("mid"),1240,840,.8);const tip=el($("mid"),"g",{transform:"translate(1420 840) rotate(-90)"});el(tip,"path",{fill:INK,d:"M-45 -130 H45 L38 -8 Q36 0 25 0 H-25 Q-36 0 -38 -8 Z"});
 mugAt($("mid"),1580,840,.8);const sm=steam($("fx"),1015,680);
 desk($("front"));
 return t=>{sp.setAttribute("transform",`translate(${14*Math.sin(t*4)} ${4*Math.cos(t*4)})`);
  const dr=.5+.5*Math.sin(t*.7);P.head.setAttribute("transform",R(8+10*dr,820,520));blink(P,t,14+6*dr);P.torso.setAttribute("transform",R(3*dr,720,860));
  P.fore.setAttribute("transform",`translate(-110 0)`);sm(t);};};

// DAY 2: a stapler hits the floor; John snaps
SC.stapler=()=>{ wall("#bfae8e","#6f604c","#26282a");
 el($("glow"),"ellipse",{id:"ag",cx:640,cy:380,rx:220,ry:170,fill:"#ff3b2f",opacity:0,filter:"url(#soft)"});
 const P=seated($("mid"),J);place(P.root,-260,0,1);
 const C=standing($("mid"),{});place(C.root,1450,1046,1.08,true);
 const st=el($("mid"),"g",{});el(st,"path",{fill:INK,d:"M-60 0 H60 V-22 H-60Z M-60 -26 L50 -40 L60 -28 L-60 -14Z"});
 const bang=el($("fx"),"g",{fill:"none",stroke:CREAM,"stroke-width":8,"stroke-linecap":"round",opacity:0});[[-90,-40,-140,-80],[0,-60,0,-120],[90,-40,140,-80],[-110,0,-170,0],[110,0,170,0]].forEach(([a,b,c,d])=>el(bang,"path",{d:`M${a} ${b} L${c} ${d}`}));
 const zig=el($("fx"),"path",{fill:"none",stroke:"#ff3b2f","stroke-width":9,"stroke-linejoin":"round",opacity:0,d:"M470 250 l30 -40 l20 30 l30 -45 l22 34 l30 -42"});
 desk($("front"));
 return t=>{const u=t/D,fall=cl((u-.18)/.07),y=560+480*fall*fall;
  st.setAttribute("transform",`translate(${1290-40*fall} ${y}) rotate(${70*fall})`);
  const hit=E((u-.25)/.02)*(1-E((u-.36)/.06));bang.setAttribute("opacity",hit);bang.setAttribute("transform",`translate(1250 1040) scale(${.7+.5*hit})`);
  C.arm.setAttribute("transform",R(-50*(1-fall)+25*E((u-.45)/.1),10,-560));
  const sn=E((u-.3)/.05);const hold=sn*(1-E((u-.8)/.15));
  P.torso.setAttribute("transform",`translate(${20*hold} ${-26*Math.sin(Math.PI*cl((u-.3)/.12))}) `+R(-6*hold,720,860));
  P.head.setAttribute("transform",R(-8*hold+3*Math.sin(t*30)*hold,820,520));P.jaw.setAttribute("transform",R(22*hold*(.6+.4*Math.abs(Math.sin(t*9))),880,440));
  P.arm.setAttribute("transform",R(-40*hold,820,600));P.fore.setAttribute("transform",R(-30*hold,905,780));if(P.eye){P.eye.setAttribute("ry",10+6*hold);P.eye.setAttribute("rx",9+5*hold);}
  zig.setAttribute("opacity",hold);zig.setAttribute("transform",`translate(${300} ${6*Math.sin(t*20)})`);$("ag").setAttribute("opacity",.55*hold);
  C.body.setAttribute("transform",R(-10*E((u-.45)/.1),0,-30));C.head.setAttribute("transform",R(-10*E((u-.45)/.1),820,520));if(C.eye)C.eye.setAttribute("ry",10+5*E((u-.45)/.1));};};

// DAY 2: the brain's alarm (amygdala) fires harder; the calm front part doesn't pick up
SC.alarm7=()=>{ wall("#7e7468","#3d3936","#18191b");
 const P=seated($("mid"),{noeye:1,nolegs:1});P.arm.setAttribute("opacity",0);
 const bg=el(P.head,"g",{transform:"translate(846 368) scale(.86) translate(-852 -366)"});const B=brain(bg,{id:"a7"});
 const ag=el(B.inner,"circle",{cx:B.amg[0],cy:B.amg[1],r:30,fill:"#ff3b2f",filter:"url(#soft)",opacity:.6});
 const amg=el(bg,"ellipse",{cx:B.amg[0],cy:B.amg[1],rx:8,ry:6,fill:"#ff3b2f"});
 const ring=el(bg,"g",{fill:"none",stroke:"#ff3b2f","stroke-width":2.5,"clip-path":B.clip});const rings=[0,1,2].map(()=>el(ring,"circle",{cx:B.amg[0],cy:B.amg[1],r:10}));
 const ph=el(bg,"g",{});el(ph,"rect",{x:-6,y:-11,width:12,height:22,rx:3,fill:INK});const phr=el(ph,"path",{d:"M-11 -7 q-5 7 0 14 M11 -7 q5 7 0 14",stroke:INK,"stroke-width":2,fill:"none"});
 const link=el(bg,"path",{d:"M852 390 Q880 372 905 346",fill:"none",stroke:"#f1e6cf","stroke-width":3,"stroke-dasharray":"5 5"});
 const eye=el(P.head,"ellipse",{cx:895,cy:372,rx:11,ry:12,fill:"#f1e6cf"});const pup=el(P.head,"circle",{cx:899,cy:373,r:5,fill:INK});
 const big=el($("fx"),"text",{x:1380,y:330,"font-family":"Georgia,DejaVu Serif,serif","font-weight":"700","font-size":120,fill:"#ff5a48",opacity:0});big.textContent="+60%";
 return t=>{const u=t/D,k=1+.9*E((u-.15)/.5);
  P.root.setAttribute("transform",`translate(${-1060+30*u} -470) scale(2.3)`);
  const pl=.5+.5*Math.sin(t*(5+4*k));amg.setAttribute("rx",7*k+2*pl);amg.setAttribute("ry",5*k+2*pl);ag.setAttribute("r",22*k+10*pl);ag.setAttribute("opacity",.45+.3*pl);
  rings.forEach((c,i)=>{const w=((t*1.2*k+i/3)%1);c.setAttribute("r",10+44*k*w);c.setAttribute("opacity",(1-w)*.9);});
  const ignore=E((u-.4)/.2);B.front.setAttribute("fill",ignore>.5?"#8a8473":"#e9e0c8");link.setAttribute("opacity",1-ignore);
  phr.setAttribute("opacity",(t%.6<.3)?1:.2);ph.setAttribute("transform",`translate(${912+1.5*Math.sin(t*50)} 336)`);
  big.setAttribute("opacity",E((u-.55)/.1));pup.setAttribute("cx",899+2*Math.sin(t));};};

// DAY 2: vending machine — chocolate, chips, more chocolate
SC.vending=()=>{ wall("#6f6a78","#383640","#17161b");
 el($("glow"),"rect",{x:1120,y:140,width:520,height:640,fill:"#ffd25a",opacity:.4,filter:"url(#soft)"});
 const vm=el($("mid"),"g",{});el(vm,"path",{fill:INK,d:"M1100 900 V120 H1660 V900Z"});el(vm,"rect",{x:1150,y:170,width:360,height:520,fill:"#f6e6b0"});
 const items=[];for(let r=0;r<4;r++)for(let c=0;c<4;c++){const x=1170+c*86,y=190+r*124;el(vm,"rect",{x:x-6,y:y+92,width:84,height:8,fill:INK});items.push([el(vm,"rect",{x,y:y+28,width:70,height:64,rx:8,fill:INK}),x,y+28]);}
 el(vm,"rect",{x:1540,y:220,width:80,height:220,rx:8,fill:"#2b2b2b"});el(vm,"rect",{x:1180,y:760,width:300,height:90,fill:"#2b2b2b"});
 const drops=[5,10,6].map(i=>items[i]);
 const P=standing($("mid"),{});place(P.root,820,1000,1.05);
 el($("front"),"rect",{x:-300,y:990,width:2700,height:400,fill:INK});
 return t=>{const u=t/D;
  drops.forEach(([e,x,y],k)=>{const s=.18+k*.24,f=cl((u-s)/.08);e.setAttribute("y",y+(780-y)*f*f);e.setAttribute("opacity",f>=1?(u>s+.14?0:1):1);});
  const press=[.15,.39,.63].some(s=>u>s-.03&&u<s+.02)?1:0;P.arm.setAttribute("transform",R(-75-6*press,10,-560));
  P.head.setAttribute("transform",R(4+4*Math.sin(t*1.3),820,520));blink(P,t,6);P.jaw.setAttribute("transform",R(4*Math.abs(Math.sin(t*3)),880,440));};};

// DAY 3: microsleeps — the world blacks out for a second, eyes open
SC.blackout=()=>{ wall("#6c7884","#343c44","#151a1f");
 el($("glow"),"ellipse",{cx:1300,cy:500,rx:380,ry:240,fill:"#7fc4ff",opacity:.35,filter:"url(#soft)"});
 const m=monitor($("mid"),1150,330,360,230,"#9fd3ff");for(let i=0;i<5;i++)el($("mid"),"rect",{x:1180,y:360+i*38,width:180+60*(i%3),height:16,rx:4,fill:"#5f8fb8"});
 const P=seated($("mid"),J);place(P.root,-60,0,1);desk($("front"));
 const blk=el($("front"),"rect",{x:-400,y:-400,width:2800,height:1900,fill:"#000",opacity:0});
 return t=>{const c=(t%2.6),off=c>1.6&&c<2.25?1:0,drop=E((c-1.6)/.3)*(1-E((c-2.25)/.08));
  blk.setAttribute("opacity",off);P.head.setAttribute("transform",R(18*drop,820,520));P.torso.setAttribute("transform",R(4*drop,720,860));
  if(P.lid)P.lid.setAttribute("height",4);if(P.eye)P.eye.setAttribute("ry",12);
  P.fore.setAttribute("transform",`translate(${(1-drop)*8*Math.sin(t*9)} 0)`);};};

// DAY 3: the truck goes to the wrong side of town (map from above)
SC.route=()=>{ wall("#e6dcc4","#b8aa8a","#6e6553");
 const g=el($("mid"),"g",{});for(let x=200;x<1800;x+=200)el(g,"rect",{x,y:80,width:26,height:920,fill:INK,opacity:.85});for(let y=140;y<1000;y+=170)el(g,"rect",{x:120,y,width:1700,height:22,fill:INK,opacity:.85});
 el(g,"path",{d:"M150 820 Q600 760 900 500 Q1100 300 1500 220",fill:"none",stroke:"#5a8f4a","stroke-width":60,opacity:.35,"stroke-linecap":"round"});
 const pin=el($("fx"),"g",{transform:"translate(613 321)"});el(pin,"path",{fill:"#e8322a",d:"M0 0 C-40 -50 -40 -100 0 -100 C40 -100 40 -50 0 0Z"});el(pin,"circle",{cx:0,cy:-68,r:14,fill:CREAM});
 const pg=el($("glow"),"circle",{cx:613,cy:271,r:90,fill:"#e8322a",opacity:.4,filter:"url(#soft)"});
 const want=el($("fx"),"path",{d:"M1413 831 V491 H613 V321",fill:"none",stroke:"#e8322a","stroke-width":10,"stroke-dasharray":"30 22",opacity:0});
 const tr=el($("fx"),"g",{});el(tr,"rect",{x:-40,y:-22,width:60,height:44,rx:6,fill:INK});el(tr,"rect",{x:20,y:-18,width:26,height:36,rx:5,fill:INK});el(tr,"rect",{x:24,y:-12,width:12,height:24,fill:"#9fd3ff"});
 const path=[[1413,831],[1413,661],[1413,491],[1813,491],[1813,831]];
 const segL=[];let L=0;for(let i=1;i<path.length;i++){const d=Math.hypot(path[i][0]-path[i-1][0],path[i][1]-path[i-1][1]);segL.push(d);L+=d;}
 return t=>{const u=t/D;want.setAttribute("opacity",E(u/.1)*.9);
  let s=E(cl((u-.08)/.85))*L,i=0;while(i<segL.length-1&&s>segL[i]){s-=segL[i];i++;}
  const f=Math.min(1,s/segL[i]),a=path[i],b=path[i+1],x=a[0]+(b[0]-a[0])*f,y=a[1]+(b[1]-a[1])*f,ang=Math.atan2(b[1]-a[1],b[0]-a[0])*180/Math.PI;
  tr.setAttribute("transform",`translate(${x} ${y}) rotate(${ang}) scale(1.3)`);
  const bl=.5+.5*Math.sin(t*6);pin.setAttribute("transform",`translate(613 ${321-8*bl})`);pg.setAttribute("opacity",.25+.3*bl);};};

// DAY 4: the walls breathe, the carpet crawls
SC.walls=()=>{ wall("#6e5f7e","#3a3346","#17141c");
 const pat=el($("back"),"g",{});const dia=[];for(let r=0;r<9;r++)for(let c=0;c<14;c++){const x=-200+c*170+(r%2)*85,y=-120+r*140;dia.push([el(pat,"path",{d:"M0 -38 L30 0 L0 38 L-30 0Z",fill:"#a98fd0",opacity:.35}),x,y]);}
 el($("glow"),"ellipse",{id:"pg",cx:1300,cy:420,rx:600,ry:300,fill:"#b48cff",opacity:.2,filter:"url(#soft)"});
 const P=seated($("mid"),{});place(P.root,-200,40,1);
 el($("mid"),"path",{fill:INK,d:"M300 900 V620 Q300 560 360 560 H420 Q460 560 460 620 V760 H800 V900Z"});
 const rug=el($("front"),"g",{});el($("front"),"rect",{x:-300,y:900,width:2700,height:500,fill:INK});const st=[];for(let i=0;i<16;i++)st.push(el(rug,"path",{fill:"none",stroke:"#5a4a72","stroke-width":10}));
 return t=>{const u=t/D;dia.forEach(([p,x,y],i)=>{const b=1+.28*Math.sin(t*1.6+Math.hypot(x-1300,y-420)/260);p.setAttribute("transform",`translate(${x} ${y+8*Math.sin(t*1.6+x/300)}) scale(${b}) rotate(${10*Math.sin(t*.8+i)})`);});
  st.forEach((p,i)=>{const y=930+i*30,ph=t*3+i*.6;p.setAttribute("d",`M-300 ${y} Q400 ${y+18*Math.sin(ph)} 1000 ${y} T2300 ${y}`);});
  $("pg").setAttribute("opacity",.15+.12*Math.sin(t*1.6));
  const look=Math.sin(t*.7);P.head.setAttribute("transform",R(-12*look-6,820,520));if(P.eye){P.eye.setAttribute("ry",14);P.eye.setAttribute("rx",12);}if(P.lid)P.lid.setAttribute("height",0);
  P.torso.setAttribute("transform",R(-3*look,720,860));P.arm.setAttribute("transform",R(14,820,600));P.fore.setAttribute("transform",R(58,905,780));};};

// DAY 4 (1959): Tripp opens a drawer — flames that aren't there
SC.drawer=()=>{ wall("#7a5a48","#3e2f2a","#191514");
 const fg=el($("glow"),"ellipse",{cx:1260,cy:600,rx:330,ry:260,fill:"#ff7a2a",opacity:0,filter:"url(#soft)"});
 const P=seated($("mid"),{phones:1});place(P.root,-300,0,1);
 const dk=el($("mid"),"g",{});el(dk,"rect",{x:1000,y:620,width:520,height:300,fill:INK});
 const dr=el($("mid"),"g",{});el(dr,"rect",{x:1030,y:660,width:460,height:110,fill:"#2b2522",stroke:INK,"stroke-width":8});el(dr,"rect",{x:1220,y:700,width:80,height:16,rx:8,fill:"#6a5a50"});
 const fl=el($("fx"),"g",{opacity:0});const fls=[0,1,2,3,4,5].map(i=>el(fl,"path",{fill:i%2?"#ffb23f":"#ff5a1f"}));
 desk($("front"),920);
 return t=>{const u=t/D,op=E((u-.2)/.12),fire=E((u-.3)/.08);
  dr.setAttribute("transform",`translate(${150*op} ${0})`);fl.setAttribute("opacity",fire);fg.setAttribute("opacity",.6*fire);
  fls.forEach((p,i)=>{const x=1120+i*70+150*op,h=(160+90*Math.sin(t*9+i*1.7))*(.6+.4*fire),w=55;
   p.setAttribute("d",`M${x-w} 670 Q${x-w*1.1} ${670-h*.5} ${x+12*Math.sin(t*7+i)} ${670-h} Q${x+w*1.1} ${670-h*.5} ${x+w} 670Z`);});
  const back=E((u-.33)/.08);P.torso.setAttribute("transform",`translate(${-60*back} 0) `+R(-10*back,720,860));
  P.arm.setAttribute("transform",R(-30*op*(1-back)-60*back,820,600));P.fore.setAttribute("transform",R(-40*back,905,780));
  if(P.eye){P.eye.setAttribute("ry",10+7*back);P.eye.setAttribute("rx",9+6*back);}P.jaw.setAttribute("transform",R(18*back,880,440));};};

// DAY 5: the reflection lags behind
SC.mirror=()=>{ wall("#5f6f72","#2f3a3c","#131819");
 el($("glow"),"rect",{x:1140,y:180,width:460,height:640,fill:"#8fe0d8",opacity:.25,filter:"url(#soft)"});
 const cp=el($("svg").querySelector("defs"),"clipPath",{id:"mc"});el(cp,"rect",{x:1180,y:200,width:380,height:600,rx:180});
 el($("back"),"rect",{x:1180,y:200,width:380,height:600,rx:180,fill:"#cfe4e1"});
 const ref=el($("back"),"g",{"clip-path":"url(#mc)"});const Rf=standing(ref,{});
 el($("mid"),"rect",{x:1160,y:180,width:420,height:640,rx:200,fill:"none",stroke:INK,"stroke-width":30});
 const P=standing($("mid"),{});
 el($("front"),"rect",{x:-300,y:1000,width:2700,height:400,fill:INK});
 const mot=t=>[8*Math.sin(t*1.3)+(Math.sin(t*.45)>.6?-18:0),20*Math.sin(t*.9)];
 return t=>{const [a,b]=mot(t),[a2,b2]=mot(t-.7);
  place(P.root,760+b*.5,1004,1.0);P.head.setAttribute("transform",R(a,820,520));P.arm.setAttribute("transform",R(-20+b,10,-560));blink(P,t);
  Rf.root.setAttribute("transform",`translate(${1400-b2*.4} 1060) scale(-.84 .84)`);Rf.head.setAttribute("transform",R(a2,820,520));Rf.arm.setAttribute("transform",R(-20+b2,10,-560));blink(Rf,t-.7);};};

// DAY 5 (1964): a schoolboy at the blackboard can't add 7 + 4
SC.board=()=>{ wall("#8e8a7a","#4a4840","#1c1c1a");
 const bb=el($("mid"),"g",{});el(bb,"rect",{x:820,y:150,width:900,height:520,fill:INK});el(bb,"rect",{x:850,y:180,width:840,height:460,fill:"#2f5a44"});
 const ch=el($("mid"),"g",{"font-family":"Georgia,DejaVu Serif,serif","font-size":150,fill:CREAM,opacity:.92});
 const tx=el(ch,"text",{x:880,y:470});tx.textContent="7 + 4 = ";const q=el(ch,"text",{x:1470,y:470});
 const P=standing($("mid"),{});
 el($("front"),"rect",{x:-300,y:1000,width:2700,height:400,fill:INK});
 return t=>{const c=(t%2.4)/2.4,qs=["?","12","?","9","?"];q.textContent=qs[Math.floor(t/2.4)%qs.length];q.setAttribute("opacity",c>.15&&c<.85?1:0);
  place(P.root,560,1004,1.0);const scr=Math.sin(t*9)*(c>.85||c<.15?1:0);
  P.arm.setAttribute("transform",R(c<.85&&c>.15?-120:-160+10*scr,10,-560));P.head.setAttribute("transform",R(-6+4*Math.sin(t*.8),820,520));blink(P,t,6);};};

// DAY 6: 100°F outside and John is shivering
SC.shiver=()=>{ wall("#e0a060","#8a5a3a","#2a2420");
 el($("back"),"rect",{x:1240,y:120,width:480,height:420,fill:"#ffe2a0"});const sun=el($("back"),"circle",{cx:1560,cy:260,r:90,fill:"#ff8a1f"});
 el($("glow"),"circle",{id:"sg",cx:1560,cy:260,r:220,fill:"#ff8a1f",opacity:.55,filter:"url(#soft)"});
 const heat=el($("back"),"g",{fill:"none",stroke:"#ffb35a","stroke-width":6,opacity:.8});const hl=[0,1,2].map(()=>el(heat,"path",{}));
 el($("mid"),"path",{fill:INK,"fill-rule":"evenodd",d:"M1220 100 H1740 V560 H1220Z M1240 120 V540 H1720 V120Z"});el($("mid"),"path",{d:"M1480 120 V540 M1240 330 H1720",stroke:INK,"stroke-width":14});
 const th=el($("mid"),"g",{transform:"translate(1110 260)"});el(th,"rect",{x:-18,y:-90,width:36,height:200,rx:18,fill:INK});el(th,"circle",{cx:0,cy:120,r:34,fill:INK});el(th,"rect",{x:-7,y:-80,width:14,height:200,fill:"#ff3b2f"});el(th,"circle",{cx:0,cy:120,r:24,fill:"#ff3b2f"});
 const P=seated($("mid"),{coat:1});place(P.root,-160,0,1);
 el(P.torso,"path",{fill:INK,d:"M590 860 Q560 680 630 585 Q700 505 800 510 L820 600 L640 860Z"});
 const m=mugAt(P.fore,1050,800,.8);const drops=[0,1,2].map(()=>el($("fx"),"circle",{r:7,fill:"#cdbb95",opacity:0}));
 desk($("front"));
 return t=>{const sh=Math.sin(t*38),sh2=Math.sin(t*31+1);
  P.root.setAttribute("transform",`translate(${-160+3*sh} ${2*sh2})`);P.head.setAttribute("transform",R(4+1.5*sh2,820,520));P.jaw.setAttribute("transform",R(3*Math.abs(Math.sin(t*25)),880,440));
  P.fore.setAttribute("transform",`translate(${6*sh} ${4*sh2})`);blink(P,t,8);
  drops.forEach((d,i)=>{const c=((t*.8+i/3)%1);d.setAttribute("cx",880+6*i+12*c);d.setAttribute("cy",700+170*c*c);d.setAttribute("opacity",c<.9?.9:0);});
  hl.forEach((p,i)=>{const x=1300+i*120;p.setAttribute("d",`M${x} 520 q20 -40 0 -80 q-20 -40 0 -80 q20 -40 0 -80`);p.setAttribute("transform",`translate(${8*Math.sin(t*2+i)} ${-((t*40+i*30)%60)})`);});
  $("sg").setAttribute("opacity",.45+.12*Math.sin(t*1.5));};};

// DAY 7: video call with coworkers, $500 on screen; then he falls asleep mid-sentence
function callScene(fall){ wall("#5a6070","#2c2f38","#121318");
 el($("glow"),"ellipse",{id:"lg",cx:1380,cy:560,rx:330,ry:230,fill:"#9fd3ff",opacity:.4,filter:"url(#soft)"});
 el($("glow"),"circle",{id:"lamp",cx:330,cy:300,r:200,fill:"#ffd25a",opacity:.45,filter:"url(#soft)"});
 el($("mid"),"path",{fill:INK,d:"M300 520 L380 300 H280 Z M320 520 H360 V900 H320Z"});
 el($("mid"),"path",{fill:INK,d:"M120 760 H1000 V920 H120Z M100 620 H150 V940 H100Z"});
 const pil=el($("mid"),"path",{fill:"#c9c2b0",d:"M160 700 Q150 650 200 640 H420 Q460 650 450 700 Q440 740 400 742 H200 Q160 740 160 700Z"});
 const lap=el($("mid"),"g",{});el(lap,"rect",{x:1180,y:380,width:420,height:280,rx:14,fill:INK});const scr=el(lap,"rect",{x:1200,y:400,width:380,height:240,fill:"#bfe0ff"});
 el(lap,"path",{fill:INK,d:"M1150 660 H1640 L1660 690 H1130Z"});el($("mid"),"path",{fill:INK,d:"M1120 690 H1680 V900 H1620 V720 H1180 V900 H1120Z"});
 [[1290,480],[1490,480]].forEach(([x,y])=>{el(lap,"circle",{cx:x,cy:y,r:30,fill:"#5a7a99"});el(lap,"path",{fill:"#5a7a99",d:`M${x-55} ${y+95} Q${x-50} ${y+38} ${x} ${y+38} Q${x+50} ${y+38} ${x+55} ${y+95}Z`});});
 const cash=el(lap,"g",{opacity:0});el(cash,"rect",{x:1310,y:560,width:160,height:62,rx:6,fill:"#3fbf7a"});el(cash,"circle",{cx:1390,cy:591,r:20,fill:"#2a8a56"});
 const P=seated($("mid"),{});place(P.root,320,40,.95);P.arm.setAttribute("opacity",0);
 el($("front"),"rect",{x:-300,y:960,width:2700,height:400,fill:INK});
 const zz=zText($("fx"));
 return t=>{const u=t/D;cash.setAttribute("opacity",E(u/.2));
  if(!fall){P.head.setAttribute("transform",R(8+6*Math.abs(Math.sin(t*1.2)),820,520));blink(P,t,14);P.jaw.setAttribute("transform",R(5*talk(t),880,440));return;}
  const f=E((u-.18)/.3);P.torso.setAttribute("transform",R(-82*f,640,860));P.head.setAttribute("transform",R(8-10*f,820,520));if(P.lid)P.lid.setAttribute("height",f>.3?26:14);
  P.jaw.setAttribute("transform",R(6*talk(t)*(1-f),880,440));
  const dim=E((u-.5)/.35);$("lamp").setAttribute("opacity",.45*(1-dim));$("lg").setAttribute("opacity",.4*(1-.7*dim));scr.setAttribute("opacity",1-.6*dim);
  $("cam").setAttribute("opacity",1-.45*dim);zz(t,520,560,.6*D);};}
SC.call=()=>callScene(false);SC.fall=()=>callScene(true);

// FINAL: the brain's night shift — tiny cleaners mop out the week's junk
SC.nightshift=()=>{ wall("#33475a","#1c2733","#0c1117");
 const P=seated($("mid"),{noeye:1,nolegs:1});P.arm.setAttribute("opacity",0);
 const bg=el(P.head,"g",{transform:"translate(846 368) scale(.86) translate(-852 -366)"});const B=brain(bg,{id:"ns"});
 const rr=(s=>()=>(s=(s*9301+49297)%233280)/233280)(5);const junk=[];for(let i=0;i<34;i++)junk.push(el(B.inner,"rect",{x:778+rr()*150,y:306+rr()*116,width:6,height:6,fill:"#c9a227"}));
 const wave=el(B.inner,"path",{fill:"#5fd0c4",opacity:.55});
 const crew=[0,1,2].map(i=>{const g=el(B.inner,"g",{});el(g,"circle",{cx:0,cy:-14,r:3.2,fill:INK});el(g,"rect",{x:-2.6,y:-11,width:5.2,height:11,rx:2,fill:INK});el(g,"path",{d:"M2 -8 L9 3 M6 3 H13",stroke:INK,"stroke-width":1.6});return g;});
 el(P.head,"path",{d:"M884 372 q11 6 22 0",stroke:"#f1e6cf","stroke-width":4,fill:"none"});
 const zz=zText($("fx"));
 return t=>{const u=t/D,front=760+190*E(u/.85);
  P.root.setAttribute("transform",`translate(${-1060+20*u} -470) scale(2.3)`);
  wave.setAttribute("d",`M740 290 H${front} Q${front+8*Math.sin(t*4)} 370 ${front} 450 H740Z`);
  junk.forEach(j=>{const x=+j.getAttribute("x");j.setAttribute("opacity",x<front-6?0:1);});
  crew.forEach((g,i)=>{const y=340+i*30,x=front-8+6*Math.sin(t*6+i*2);g.setAttribute("transform",`translate(${x} ${y}) scale(1.8)`);});
  P.torso.setAttribute("transform",`translate(0 ${3*Math.sin(t*1.1)})`);zz(t,1350,420,.3);};};

// FINAL: keep what matters, toss the rest
SC.folders=()=>{ wall("#3a4a5e","#1f2834","#0e1218");
 el($("glow"),"ellipse",{cx:1500,cy:330,rx:260,ry:160,fill:"#5fd0c4",opacity:.35,filter:"url(#soft)"});
 const box=el($("mid"),"g",{});el(box,"path",{fill:INK,d:"M1330 420 H1680 L1650 640 H1360Z"});const kt=el(box,"text",{x:1505,y:560,"text-anchor":"middle","font-family":"Georgia,DejaVu Serif,serif","font-weight":"700","font-size":70,fill:"#5fd0c4"});kt.textContent="KEEP";
 const bin=el($("mid"),"g",{});el(bin,"path",{fill:INK,d:"M1380 760 H1620 L1590 1000 H1410Z M1360 735 H1640 V760 H1360Z"});
 const P=seated($("mid"),{});place(P.root,-420,40,1);P.arm.setAttribute("opacity",0);if(P.lid)P.lid.setAttribute("height",26);
 const fs=[];for(let i=0;i<10;i++){const g=el($("fx"),"g",{});el(g,"path",{fill:i%3==0?"#5fd0c4":CREAM,d:"M-40 -28 H-10 L0 -38 H40 V28 H-40Z"});fs.push(g);}
 return t=>{fs.forEach((g,i)=>{const c=((t*.32+i/10)%1),keep=i%3==0,x0=560,y0=320,x1=1505,y1=keep?470:780,x=x0+(x1-x0)*c,y=y0+(y1-y0)*c-260*Math.sin(Math.PI*c);
   g.setAttribute("transform",`translate(${x} ${y}) rotate(${keep?0:200*c}) scale(${1-.3*c})`);g.setAttribute("opacity",c<.95?1:0);});
  P.torso.setAttribute("transform",`translate(0 ${3*Math.sin(t*1.1)})`);};};

// END CARD: the dog from the last video learning a trick
SC.dog=()=>{ wall("#d9b56e","#8a6a3e","#2e2a24");
 el($("glow"),"circle",{cx:1250,cy:520,r:260,fill:"#ffd23f",opacity:.4,filter:"url(#soft)"});
 const dg=el($("mid"),"g",{});const body=el(dg,"path",{fill:INK,d:"M-130 0 Q-150 -120 -60 -150 L60 -160 Q110 -165 120 -120 L130 0 H90 L85 -60 L-40 -60 L-60 0Z"});
 const hd=el(dg,"g",{});el(hd,"path",{fill:INK,d:"M80 -150 Q70 -230 140 -240 Q200 -242 225 -200 L260 -190 Q270 -170 245 -160 L180 -150 Q150 -110 110 -120Z M120 -235 L105 -300 L150 -245Z"});
 const tail=el(dg,"path",{fill:"none",stroke:INK,"stroke-width":18,"stroke-linecap":"round",d:"M-130 -100 Q-200 -160 -190 -230"});
 const paw=el(dg,"path",{fill:INK,d:"M90 -110 L160 -70 L150 -50 L80 -90Z"});
 const P=standing($("mid"),{});place(P.root,1500,1000,1.05,true);
 const tr=el($("fx"),"circle",{r:16,fill:"#c98a3a"});
 el($("front"),"rect",{x:-300,y:990,width:2700,height:400,fill:INK});
 return t=>{const c=(t%3)/3,sit=E(c/.2),pw=E((c-.3)/.1)*(1-E((c-.75)/.1));
  dg.setAttribute("transform",`translate(1000 990) scale(1.5)`);paw.setAttribute("transform",R(-60*pw,90,-100));
  body.setAttribute("transform",`translate(0 ${0}) `+R(-12*sit,-60,0));hd.setAttribute("transform",R(6*Math.sin(t*2)-8*sit,120,-150));
  tail.setAttribute("transform",R(18*Math.sin(t*12),-130,-100));
  const toss=cl((c-.78)/.2);tr.setAttribute("cx",1430-260*toss);tr.setAttribute("cy",560-160*Math.sin(Math.PI*toss)+120*toss);tr.setAttribute("opacity",c>.78?1:0);
  P.arm.setAttribute("transform",R(c>.3&&c<.75?-80:-30-50*toss,10,-560));P.head.setAttribute("transform",R(6,820,520));blink(P,t);};};

// ======================= EP7 v2 · JOHN & MIA =======================
function kid(par,o={}){const K=standing(par,{pony:1,dress:1,...o});return K;}
function phoneIcon(par,x,y,s=1,glow="#cfe6ff"){const g=el(par,"g",{transform:`translate(${x} ${y}) scale(${s})`});el(g,"rect",{x:-34,y:-62,width:68,height:124,rx:12,fill:INK});const scr=el(g,"rect",{x:-27,y:-52,width:54,height:100,rx:6,fill:glow});return {g,scr};}
function redBike(par,x,y,s=1){const g=el(par,"g",{transform:`translate(${x} ${y}) scale(${s})`});const C="#e0443a";
 const wh=[-110,110].map(cx=>{const w=el(g,"g",{});el(w,"circle",{cx,cy:0,r:70,fill:"none",stroke:INK,"stroke-width":12});el(w,"circle",{cx,cy:0,r:8,fill:INK});
  for(let a=0;a<6;a++)el(w,"path",{d:`M${cx} 0 L${cx+64*Math.cos(a*Math.PI/3)} ${64*Math.sin(a*Math.PI/3)}`,stroke:INK,"stroke-width":3});return [w,cx];});
 el(g,"path",{d:"M-110 0 L-20 -90 L80 -90 L110 0 M-20 -90 L10 0 L80 -90 M-20 -90 L-34 -128 M-58 -132 H-6 M80 -90 L92 -150 L130 -158",fill:"none",stroke:C,"stroke-width":14,"stroke-linecap":"round","stroke-linejoin":"round"});
 el(g,"path",{d:"M100 -150 H176 L166 -100 H110 Z",fill:"none",stroke:C,"stroke-width":8});                                      // basket
 for(let i=0;i<3;i++)el(g,"path",{d:`M${116+i*20} -146 V-104`,stroke:C,"stroke-width":4});
 return {g,wh};}

// SETUP: John at the desk; a photo of Mia next to the screens
SC.photo=()=>{ wall("#c9b48c","#7c6a52","#2c2e2f");
 el($("glow"),"ellipse",{cx:1300,cy:650,rx:260,ry:180,fill:"#ffd28a",opacity:.45,filter:"url(#soft)"});
 const m=monitor($("mid"),1420,330,330,210,"#9fd3ff");
 const fr=el($("mid"),"g",{transform:"translate(1240 840)"});el(fr,"path",{fill:INK,d:"M-110 0 L-96 -230 H96 L110 0Z"});el(fr,"rect",{x:-84,y:-214,width:168,height:196,fill:"#f3dcaa"});
 const K=kid(el(fr,"g",{transform:"translate(-6 -22) scale(.24)"}),{});
 el(fr,"path",{fill:INK,d:"M60 0 L40 30 H-40 L-60 0Z"});
 const P=seated($("mid"),J);place(P.root,-80,0,1);desk($("front"));
 return t=>{const u=t/D,reach=E((u-.25)/.25)*(1-E((u-.8)/.15));
  P.arm.setAttribute("transform",R(-6*reach,820,600));P.fore.setAttribute("transform",R(-6*reach,905,780));
  P.head.setAttribute("transform",R(6+4*E((u-.2)/.2),820,520));blink(P,t,8);K.head.setAttribute("transform",R(2*Math.sin(t),820,520));};};

// SETUP: Mia presses her nose to the bike-shop window
SC.bikewindow=()=>{ wall("#6a5a7a","#352d40","#141218");
 el($("glow"),"rect",{x:900,y:220,width:900,height:560,fill:"#ffcf7a",opacity:.45,filter:"url(#soft)"});
 el($("back"),"rect",{x:940,y:250,width:820,height:520,fill:"#f6dcb0"});
 const bk=redBike($("back"),1360,690,1.25);
 const tag=el($("back"),"g",{});el(tag,"path",{d:"M1520 460 L1560 400",stroke:INK,"stroke-width":3});el(tag,"rect",{x:1530,y:460,width:110,height:56,rx:6,fill:CREAM,stroke:INK,"stroke-width":3});
 const pt=el(tag,"text",{x:1585,y:500,"text-anchor":"middle","font-family":"Georgia,DejaVu Serif,serif","font-weight":"700","font-size":30,fill:INK});pt.textContent="$480";
 el($("mid"),"path",{fill:INK,"fill-rule":"evenodd",d:"M900 210 H1800 V1046 H900Z M940 250 V770 H1760 V250Z"});
 el($("mid"),"rect",{x:880,y:150,width:940,height:70,fill:INK});const sg=el($("mid"),"text",{x:1350,y:200,"text-anchor":"middle","font-family":"Georgia,DejaVu Serif,serif","font-weight":"700","font-size":44,fill:"#ffcf7a"});sg.textContent="BIKES";
 const fog=el($("fx"),"ellipse",{cx:920,cy:560,rx:26,ry:18,fill:"#fff",opacity:0});
 const M=kid($("mid"),{});place(M.root,760,1046,.62);
 el($("front"),"rect",{x:-300,y:1046,width:2700,height:400,fill:INK});
 return t=>{const u=t/D,lean=E(u/.25);M.body.setAttribute("transform",R(7*lean,0,-20));M.head.setAttribute("transform",R(-6*lean,820,520));blink(M,t,4);
  const br=.5+.5*Math.sin(t*1.6);fog.setAttribute("opacity",.35*lean*br);fog.setAttribute("rx",20+12*br);
  tag.setAttribute("transform",R(4*Math.sin(t*1.2),1560,400));};};

// DAY 1: superman mode — backlog melts, papers fly to the done tray
SC.euphoria=()=>{ wall("#e6cf8a","#a08450","#3a3428");
 el($("glow"),"ellipse",{cx:1250,cy:480,rx:520,ry:300,fill:"#fff1a0",opacity:.45,filter:"url(#soft)"});
 const m1=monitor($("mid"),1000,330,300,190,"#9fd3ff"),m2=monitor($("mid"),1340,310,330,210,"#9fd3ff");
 const ticks=[];[[1000,330,300,190],[1340,310,330,210]].forEach(([x,y,w,h])=>{for(let i=0;i<4;i++)ticks.push(el($("mid"),"path",{d:`M${x+30} ${y+40+i*40} l14 14 l26 -28`,fill:"none",stroke:"#2a8a56","stroke-width":8,"stroke-linecap":"round",opacity:0}));});
 const stack=el($("mid"),"g",{});const sheets=[];for(let i=0;i<14;i++)sheets.push(el(stack,"rect",{x:1720,y:822-i*9,width:150,height:9,fill:i%2?CREAM:"#e6dcc4",stroke:INK,"stroke-width":2}));
 const fly=[0,1,2,3,4].map(()=>el($("fx"),"rect",{width:90,height:60,fill:CREAM,stroke:INK,"stroke-width":3,opacity:0}));
 const P=seated($("mid"),J);place(P.root,-40,0,1);desk($("front"));
 return t=>{const u=t/D;sheets.forEach((sh,i)=>sh.setAttribute("opacity",i<14-Math.floor(13*u)?1:0));
  ticks.forEach((k,i)=>k.setAttribute("opacity",E((u-.08-i*.1)/.05)));
  fly.forEach((f,i)=>{const c=((t*.9+i/5)%1),x=1790-760*c,y=780-300*Math.sin(Math.PI*c);f.setAttribute("x",x);f.setAttribute("y",y);f.setAttribute("opacity",c<.95?1:0);f.setAttribute("transform",R(360*c,x+45,y+30));});
  P.fore.setAttribute("transform",`translate(${12*Math.sin(t*22)} ${6*Math.abs(Math.sin(t*17))})`);P.head.setAttribute("transform",R(-4+5*Math.sin(t*3),820,520));
  P.jaw.setAttribute("transform",R(8*Math.abs(Math.sin(t*4)),880,440));P.torso.setAttribute("transform",`translate(0 ${-4*Math.abs(Math.sin(t*3))})`);blink(P,t);};};

// DAY 2: split screen — he snaps at Mia and hangs up
SC.miacall=()=>{ wall("#8a7f74","#463f3a","#1a1817");
 el($("back"),"rect",{x:960,y:-300,width:1300,height:1700,fill:"#c9b8e0",opacity:.55});
 const mia=el($("mid"),"g",{});el(mia,"path",{fill:INK,d:"M1180 860 H1820 V900 H1180Z M1200 900 h30 v150 h-30Z M1770 900 h30 v150 h-30Z"});  // bed
 const st=el(mia,"g",{});[[1500,240,"#ffd23f"],[1600,200,"#ff8fb1"],[1700,260,"#8fd3ff"]].forEach(([x,y,c])=>el(st,"path",{d:`M${x} ${y-24} l7 17 l18 1 l-14 11 l5 18 l-16 -10 l-16 10 l5 -18 l-14 -11 l18 -1Z`,fill:c,opacity:.9}));
 const M=kid(mia,{});place(M.root,1420,1046,.66);
 const mph=phoneIcon(mia,0,0,.45,"#2b2f33");
 const P=seated($("mid"),J);place(P.root,-200,0,1);
 el($("front"),"path",{fill:INK,d:"M-300 840 H948 V870 H-300Z M240 868 h34 l6 178 h-46Z"});el($("front"),"rect",{x:-300,y:1046,width:2700,height:400,fill:INK});
 const jph=phoneIcon($("mid"),0,0,.55,"#2b2f33");
 el($("front"),"rect",{x:948,y:-300,width:24,height:1700,fill:INK});
 const zig=el($("fx"),"path",{fill:"none",stroke:"#ff3b2f","stroke-width":8,"stroke-linejoin":"round",opacity:0,d:"M820 240 l26 -34 l18 26 l26 -38 l18 28"});
 return t=>{const u=t/D,hang=E((u-.5)/.08),sad=E((u-.55)/.2);
  const tk=talk(t)*(u<.5?1:0);P.jaw.setAttribute("transform",R(14*tk,880,440));P.head.setAttribute("transform",R(-6*(1-hang)+10*sad,820,520));
  P.arm.setAttribute("transform",R(-75*(1-hang),820,600));P.fore.setAttribute("transform",R(-95*(1-hang),905,780));
  jph.g.setAttribute("transform",`translate(${(1-hang)*588+hang*840} ${(1-hang)*418+hang*826}) scale(.5) rotate(${hang*90})`);
  zig.setAttribute("opacity",(u>.2&&u<.5)?1:0);
  const mt=talk(t*1.2)*(u<.2?1:0);M.jaw.setAttribute("transform",R(10*mt,880,440));M.head.setAttribute("transform",R(12*sad,820,520));M.arm.setAttribute("transform",R(-140+60*sad,10,-578));
  mph.g.setAttribute("transform",`translate(1452 ${600+6*sad}) scale(.42) rotate(-20)`);M.arm.setAttribute("transform",R(-140,10,-578));blink(M,t,6*sad);blink(P,t);};};

// DAY 5: Mia calls again; the phone rings, he just stares
SC.missed=()=>{ wall("#4a4f5a","#262a31","#101216");
 el($("glow"),"ellipse",{id:"pg",cx:1260,cy:790,rx:200,ry:120,fill:"#cfe6ff",opacity:.5,filter:"url(#soft)"});
 const ph=el($("mid"),"g",{});el(ph,"rect",{x:-110,y:-24,width:220,height:48,rx:12,fill:INK});const scr=el(ph,"rect",{x:-100,y:-18,width:200,height:36,rx:8,fill:"#cfe6ff"});
 const nm=el(ph,"text",{x:0,y:12,"text-anchor":"middle","font-family":"Georgia,DejaVu Serif,serif","font-weight":"700","font-size":30,fill:INK});nm.textContent="MIA";
 const ring=el($("fx"),"g",{fill:"none",stroke:CREAM,"stroke-width":6,"stroke-linecap":"round"});["M-150 -30 q-16 30 0 60","M150 -30 q16 30 0 60"].forEach(d=>el(ring,"path",{d}));
 const P=seated($("mid"),{});place(P.root,-60,0,1);P.arm.setAttribute("opacity",0);desk($("front"));
 return t=>{const buzz=(t%1.8)<1.2?1:0;ph.setAttribute("transform",`translate(${1260+5*Math.sin(t*60)*buzz} ${810}) rotate(${2*Math.sin(t*50)*buzz})`);
  ring.setAttribute("transform","translate(1260 810)");ring.setAttribute("opacity",buzz);$("pg").setAttribute("opacity",.3+.25*buzz);
  P.head.setAttribute("transform",R(16+1*Math.sin(t*.6),820,520));if(P.eye){P.eye.setAttribute("ry",12);}if(P.lid)P.lid.setAttribute("height",6);};};

// DAY 7: John wheels the red bike out of the shop
SC.bikeshop=()=>{ wall("#e0b070","#946a40","#30281f");
 el($("back"),"rect",{x:1240,y:200,width:600,height:620,fill:"#f6dcb0"});
 el($("mid"),"path",{fill:INK,"fill-rule":"evenodd",d:"M1210 170 H1870 V1046 H1210Z M1240 200 V1046 H1840 V200Z"});
 const bk=redBike($("mid"),0,0,1.0);
 const P=standing($("mid"),{});
 el($("front"),"rect",{x:-300,y:1046,width:2700,height:400,fill:INK});
 return t=>{const u=t/D,x=1500-900*E(u/.9),sway=3*Math.sin(t*1.7)+2*Math.sin(t*3.1);
  place(P.root,x+180,1046,.9,true);P.body.setAttribute("transform",R(sway,0,-20));P.legF.setAttribute("transform",R(12*Math.sin(t*6),20,-350));P.legB.setAttribute("transform",R(-12*Math.sin(t*6),-20,-350));
  P.arm.setAttribute("transform",R(-55,10,-578));P.head.setAttribute("transform",R(8+4*Math.sin(t*1.3),820,520));blink(P,t,10);
  bk.g.setAttribute("transform",`translate(${x} 976) scale(.95)`);bk.wh.forEach(([w,cx])=>w.setAttribute("transform",R(-(1500-x)*.8,cx,0)));};};

// DAY 7: Mia's party — balloons, cake, she sees the bike
SC.party=()=>{ wall("#9fc6e0","#5f86a0","#22313c");
 el($("back"),"circle",{cx:380,cy:220,r:90,fill:"#fff1b8"});
 const fence=el($("back"),"g",{});for(let x=-200;x<2300;x+=70)el(fence,"rect",{x,y:640,width:46,height:420,rx:8,fill:"#3a4f5c",opacity:.6});
 const balloons=[["#ff5a5a",300,330],["#ffd23f",380,300],["#7fd1ff",460,340],["#ff8fb1",1440,320],["#9b5bff",1520,290]].map(([c,x,y])=>{const g=el($("mid"),"g",{});el(g,"path",{d:`M${x} ${y+60} Q${x+10} ${y+180} ${x-6} ${y+300}`,stroke:INK,"stroke-width":3,fill:"none"});el(g,"ellipse",{cx:x,cy:y,rx:42,ry:54,fill:c});return [g,x,y];});
 el($("mid"),"path",{fill:INK,d:"M260 840 H620 V860 H260Z M290 860 h18 v186 h-18Z M572 860 h18 v186 h-18Z"});                     // table
 el($("mid"),"path",{fill:INK,d:"M360 840 V770 H520 V840Z"});el($("mid"),"rect",{x:352,y:760,width:176,height:16,rx:6,fill:"#ff8fb1"});
 const fl=[0,1,2,3,4,5,6,7].map(i=>el($("fx"),"ellipse",{cx:378+i*18,cy:738,rx:5,ry:9,fill:"#ffb23f"}));[0,1,2,3,4,5,6,7].forEach(i=>el($("mid"),"rect",{x:375+i*18,y:742,width:6,height:22,fill:CREAM}));
 const bk=redBike($("mid"),1250,976,.95);
 const M=kid($("mid"),{});const K2=kid($("mid"),{pony:0});place(K2.root,700,1046,.58);
 const P=standing($("mid"),{});place(P.root,1700,1046,.86,true);
 el($("front"),"rect",{x:-300,y:1046,width:2700,height:400,fill:INK});
 return t=>{const u=t/D,run=E((u-.1)/.4),x=880+300*run,jump=u>.55?Math.abs(Math.sin(t*7))*26:0;
  place(M.root,x,1046-jump,.62);M.legF.setAttribute("transform",R(18*Math.sin(t*10)*(run<1?1:0),20,-350));M.legB.setAttribute("transform",R(-18*Math.sin(t*10)*(run<1?1:0),-20,-350));
  M.arm.setAttribute("transform",R(u>.55?-150:-20,10,-578));M.jaw.setAttribute("transform",R(u>.55?16:0,880,440));
  balloons.forEach(([g,bx,by],i)=>g.setAttribute("transform",`translate(${6*Math.sin(t*1.2+i)} ${5*Math.sin(t*1.7+i)})`));
  fl.forEach((f,i)=>f.setAttribute("ry",8+3*Math.sin(t*14+i)));
  K2.arm.setAttribute("transform",R(-120+20*Math.sin(t*6),10,-578));P.head.setAttribute("transform",R(10+3*Math.sin(t),820,520));blink(P,t,12);P.body.setAttribute("transform",R(2*Math.sin(t*1.3),0,-20));};};

// DAY 7: on the couch watching her ride — then he tips over, asleep
function couchScene(fallAsleep){ wall("#c7a27a","#7a5f46","#251e18");
 el($("back"),"rect",{x:1180,y:180,width:620,height:420,fill:"#bfe3f2"});const sun=el($("glow"),"rect",{id:"wg",x:1150,y:150,width:680,height:480,fill:"#fff1c0",opacity:.45,filter:"url(#soft)"});
 const kid2=el($("back"),"g",{});const bk=redBike(kid2,0,0,.36);const Mk=kid(kid2,{});
 el($("mid"),"path",{fill:INK,"fill-rule":"evenodd",d:"M1160 160 H1820 V620 H1160Z M1180 180 V600 H1800 V180Z"});el($("mid"),"path",{d:"M1490 180 V600",stroke:INK,"stroke-width":12});
 el($("mid"),"path",{fill:INK,d:"M260 900 V720 Q260 660 320 660 H1000 Q1060 660 1060 720 V900Z M240 900 H1080 V980 H240Z M270 980 h30 v66 h-30Z M1020 980 h30 v66 h-30Z"});
 el($("mid"),"path",{fill:"#8a6f58",d:"M300 760 Q300 720 340 720 H500 Q530 724 528 760Z"});                                     // cushion
 const P=seated($("mid"),{});place(P.root,0,30,1);P.arm.setAttribute("opacity",0);
 el($("front"),"rect",{x:-300,y:1046,width:2700,height:400,fill:INK});
 const zz=zText($("fx"));
 return t=>{const u=t/D,bx=1200+((t*140)%700);kid2.setAttribute("transform",`translate(${bx} 560)`);bk.g.setAttribute("transform","translate(0 0) scale(.36)");
  Mk.root.setAttribute("transform","translate(10 -20) scale(.24)");Mk.arm.setAttribute("transform",R(-140,10,-578));
  if(!fallAsleep){P.head.setAttribute("transform",R(4+10*E((u-.6)/.4),820,520));blink(P,t,10+12*E((u-.5)/.5));P.jaw.setAttribute("transform",R(6*talk(t)*(1-u),880,440));return;}
  const f=E((u-.12)/.3);P.torso.setAttribute("transform",R(-78*f,640,860));P.head.setAttribute("transform",R(10-14*f,820,520));if(P.lid)P.lid.setAttribute("height",f>.2?26:16);
  const dim=E((u-.45)/.4);$("cam").setAttribute("opacity",1-.5*dim);$("wg").setAttribute("opacity",.45*(1-dim));zz(t,560,520,.5*D);};}
SC.couch=()=>couchScene(false);SC.couchfall=()=>couchScene(true);

// FINAL: morning — the drawing on the nightstand: DADDY, SLEEP MORE
SC.drawing=()=>{ wall("#e8d6b0","#a88f68","#3a3226");
 el($("glow"),"ellipse",{cx:1100,cy:520,rx:520,ry:320,fill:"#fff1c0",opacity:.5,filter:"url(#soft)"});
 el($("mid"),"path",{fill:INK,d:"M560 760 H1640 V800 H560Z M600 800 h40 v246 h-40Z M1560 800 h40 v246 h-40Z"});                     // nightstand
 const pap=el($("mid"),"g",{transform:"translate(1100 600) rotate(-4)"});el(pap,"rect",{x:-300,y:-200,width:600,height:380,fill:"#fbf6ea",stroke:INK,"stroke-width":4});
 const txt=el(pap,"text",{x:0,y:-120,"text-anchor":"middle","font-family":"Comic Sans MS,Comic Neue,DejaVu Sans,sans-serif","font-weight":"700","font-size":52,fill:"#3a6fd8"});txt.textContent="DADDY, SLEEP MORE";
 const dr=el(pap,"g",{fill:"none","stroke-linecap":"round","stroke-linejoin":"round"});
 const lines=[["M-202.2 -32.599999999999994 a32.2 32.2 0 1 0 64.4 0 a32.2 32.2 0 1 0 -64.4 0", "#222"], ["M-170 -0.3999999999999915 L-170 82.4 M-170 82.4 L-206.8 156.0 M-170 82.4 L-133.2 156.0 M-239.0 27.200000000000003 L-101.0 27.200000000000003", "#222"], ["M-35.0 -45.0 a35.0 35.0 0 1 0 70.0 0 a35.0 35.0 0 1 0 -70.0 0", "#e0443a"], ["M0 -10.0 L0 80.0 M0 80.0 L-40.0 160.0 M0 80.0 L40.0 160.0 M-75.0 20.0 L75.0 20.0", "#e0443a"], ["M147.6 10.799999999999997 a22.400000000000002 22.400000000000002 0 1 0 44.800000000000004 0 a22.400000000000002 22.400000000000002 0 1 0 -44.800000000000004 0", "#3a6fd8"], ["M170 33.2 L170 90.8 M170 90.8 L144.4 142.0 M170 90.8 L195.6 142.0 M122.0 52.400000000000006 L218.0 52.400000000000006", "#3a6fd8"]];
 const paths=lines.map(([d,c])=>{const p=el(dr,"path",{d,stroke:c,"stroke-width":7});const L=900;p.setAttribute("stroke-dasharray",L);p.setAttribute("stroke-dashoffset",L);return p;});
 return t=>{const u=t/D;paths.forEach((p,i)=>p.setAttribute("stroke-dashoffset",900*(1-E((u-.05-i*.06)/.2))));txt.setAttribute("opacity",E((u-.02)/.1));};};

// END CARD: WATCH NEXT — dog does the trick, a frame for the previous video
SC.endcard=()=>{ wall("#2e3c4c","#1a2430","#0b0f14");
 el($("glow"),"rect",{x:1000,y:240,width:760,height:430,fill:"#ffd23f",opacity:.25,filter:"url(#soft)"});
 const fr=el($("mid"),"g",{});el(fr,"rect",{x:1020,y:260,width:720,height:405,rx:18,fill:"#0b0f14",stroke:CREAM,"stroke-width":8});
 el(fr,"path",{d:"M1340 400 L1440 462 L1340 524Z",fill:"#ffd23f",opacity:.9});
 const lb=el($("mid"),"text",{x:1380,y:220,"text-anchor":"middle","font-family":"Georgia,DejaVu Serif,serif","font-weight":"700","font-size":64,fill:"#ffd23f"});lb.textContent="WATCH NEXT";
 const dg=el($("mid"),"g",{});const body=el(dg,"path",{fill:INK,d:"M-130 0 Q-150 -120 -60 -150 L60 -160 Q110 -165 120 -120 L130 0 H90 L85 -60 L-40 -60 L-60 0Z"});
 const hd=el(dg,"g",{});el(hd,"path",{fill:INK,d:"M90 -140 Q80 -160 100 -175 L120 -150Z"});el(hd,"circle",{cx:150,cy:-200,r:48,fill:INK});
 el(hd,"path",{fill:INK,d:"M176 -226 Q232 -224 246 -200 Q252 -178 230 -172 L178 -168Z"});el(hd,"circle",{cx:246,cy:-200,r:9,fill:INK});
 el(hd,"path",{fill:INK,d:"M120 -236 Q96 -226 98 -190 Q100 -160 118 -150 Q126 -190 140 -226Z"});el(hd,"circle",{cx:172,cy:-212,r:6,fill:"#f1e6cf"});
 const tail=el(dg,"path",{fill:"none",stroke:INK,"stroke-width":18,"stroke-linecap":"round",d:"M-130 -100 Q-200 -160 -190 -230"});
 const paw=el(dg,"path",{fill:INK,d:"M90 -110 L160 -70 L150 -50 L80 -90Z"});
 el($("front"),"rect",{x:-300,y:1046,width:2700,height:400,fill:INK});
 return t=>{const c=(t%2.6)/2.6,pw=E((c-.25)/.12)*(1-E((c-.75)/.12));dg.setAttribute("transform","translate(520 1046) scale(1.6)");
  paw.setAttribute("transform",R(-60*pw,90,-100));tail.setAttribute("transform",R(18*Math.sin(t*12),-130,-100));hd.setAttribute("transform",R(5*Math.sin(t*2)-6*pw,120,-150));
  lb.setAttribute("opacity",.75+.25*Math.sin(t*3));};};

// DAY 5 (1963): count backward by sevens — 93, 86, 79, 72, 65… then nothing
SC.count=()=>{ wall("#8e8a7a","#4a4840","#1c1c1a");
 const bb=el($("mid"),"g",{});el(bb,"rect",{x:760,y:150,width:1000,height:560,fill:INK});el(bb,"rect",{x:790,y:180,width:940,height:500,fill:"#2f5a44"});
 const nums=["100","93","86","79","72","65","..."].map((n,i)=>{const x=850+(i%3)*300,y=300+Math.floor(i/3)*160;const tx=el($("mid"),"text",{x,y,"font-family":"Georgia,DejaVu Serif,serif","font-size":100,fill:CREAM,opacity:0});tx.textContent=n;return tx;});
 const P=standing($("mid"),{});
 el($("front"),"rect",{x:-300,y:1004,width:2700,height:400,fill:INK});
 return t=>{const u=t/D;nums.forEach((n,i)=>n.setAttribute("opacity",E((u-.04-i*.11)/.04)*(i==6?.6+.4*Math.sin(t*4):.92)));
  place(P.root,520,1004,1.0);const stuck=u>.7;P.arm.setAttribute("transform",R(stuck?-160+8*Math.sin(t*9):-118,10,-578));P.head.setAttribute("transform",R(stuck?-10:-4,820,520));blink(P,t,stuck?8:4);};};

// ===== EP7 v3: Sarah in the hospital =====
function hospRoom(){ wall("#b9c9c6","#6f8582","#1f2a2a");
 el($("back"),"rect",{x:1450,y:180,width:300,height:260,fill:"#dfeceb"});el($("mid"),"path",{fill:INK,"fill-rule":"evenodd",d:"M1430 160 H1770 V460 H1430Z M1450 180 V440 H1750 V180Z"});}
function monitorBeep(x,y){const g=el($("mid"),"g",{});el(g,"rect",{x,y,width:230,height:150,rx:12,fill:INK});el(g,"rect",{x:x+14,y:y+14,width:202,height:122,rx:6,fill:"#0e2a22"});
 const ln=el(g,"path",{fill:"none",stroke:"#5af08a","stroke-width":5,"stroke-linejoin":"round"});el($("mid"),"rect",{x:x+105,y:y+150,width:20,height:896-y,fill:INK});
 return t=>{let d=`M${x+14} ${y+80}`;for(let i=0;i<=40;i++){const xx=x+14+i*5,ph=((i/40)+t*.6)%1;const yy=ph>.45&&ph<.5?y+30:ph>.5&&ph<.55?y+115:y+80;d+=` L${xx} ${yy}`;}ln.setAttribute("d",d);};}
SC.hospital=()=>{ hospRoom();
 el($("glow"),"ellipse",{cx:900,cy:640,rx:520,ry:240,fill:"#dff4ff",opacity:.35,filter:"url(#soft)"});
 const bed=el($("mid"),"g",{});el(bed,"path",{fill:INK,d:"M520 760 H1260 V800 H520Z M540 800 h30 v246 h-30Z M1210 800 h30 v246 h-30Z M500 560 h40 v240 h-40Z"});
 el(bed,"path",{fill:"#e9eef0",d:"M560 700 Q560 668 600 668 H1240 Q1262 670 1262 700 V762 H560Z"});                          // blanket
 const S=standing($("mid"),{pony:1});S.root.setAttribute("transform","translate(1130 700) rotate(-90) scale(.62)");S.legF.setAttribute("opacity",0);S.legB.setAttribute("opacity",0);
 el($("mid"),"path",{fill:"#e9eef0",d:"M760 690 Q760 660 800 660 H1250 Q1262 662 1262 690 V762 H760Z"});
 el($("mid"),"path",{fill:INK,d:"M300 220 V1046 M300 230 h80",stroke:INK,"stroke-width":10});el($("mid"),"path",{fill:"#cfe6ff",d:"M345 240 h50 v90 q-25 18 -50 0Z"});
 const beep=monitorBeep(1320,520);
 const M=kid($("mid"),{});place(M.root,1360,1046,.62,true);
 el($("front"),"rect",{x:-300,y:1046,width:2700,height:400,fill:INK});
 return t=>{beep(t);M.arm.setAttribute("transform",R(-48,10,-578));M.head.setAttribute("transform",R(10+3*Math.sin(t*.8),820,520));blink(M,t,6);blink(S,t,24);};};
SC.pay=()=>{ wall("#c9d6d4","#7a8c8a","#222b2b");
 el($("back"),"rect",{x:900,y:150,width:620,height:110,fill:INK});const sg=el($("back"),"text",{x:1210,y:225,"text-anchor":"middle","font-family":"Georgia,DejaVu Serif,serif","font-weight":"700","font-size":56,fill:"#dfeceb"});sg.textContent="BILLING";
 const C=standing($("mid"),{pony:1});place(C.root,1380,1046,.95,true);
 el($("mid"),"path",{fill:INK,d:"M900 700 H1700 V1046 H900Z"});
 const cash=el($("mid"),"g",{opacity:0});for(let k=0;k<4;k++)el(cash,"rect",{x:960+k*8,y:668-k*9,width:150,height:40,rx:5,fill:"#3fbf7a",stroke:"#2a8a56","stroke-width":3});
 const P=standing($("mid"),{});place(P.root,560,1046,1.0);
 el($("front"),"rect",{x:-300,y:1046,width:2700,height:400,fill:INK});
 return t=>{const u=t/D,give=E((u-.2)/.2);P.arm.setAttribute("transform",R(-70*give+30*E((u-.5)/.2),10,-578));cash.setAttribute("opacity",E((u-.35)/.05));
  P.body.setAttribute("transform",R(3*Math.sin(t*1.4)+4*give,0,-20));P.head.setAttribute("transform",R(10+4*Math.sin(t*1.1),820,520));blink(P,t,12);
  C.head.setAttribute("transform",R(6*Math.sin(t*.7),820,520));blink(C,t);};};
SC.hug=()=>{ wall("#c9d6d4","#7a8c8a","#222b2b");
 for(let i=0;i<4;i++){el($("back"),"rect",{x:100+i*560,y:260,width:220,height:786,fill:"#8fa3a0"});el($("back"),"rect",{x:-200+i*560,y:60,width:300,height:22,rx:10,fill:"#fffbe8"});}
 el($("glow"),"ellipse",{cx:900,cy:200,rx:900,ry:200,fill:"#fffbe8",opacity:.3,filter:"url(#soft)"});
 const P=standing($("mid"),{});const M=kid($("mid"),{});
 el($("front"),"rect",{x:-300,y:1046,width:2700,height:400,fill:INK});
 return t=>{const u=t/D,run=E(u/.45),x=1700-760*run,jump=u>.45?Math.sin(Math.PI*cl((u-.45)/.2))*160:0,up=u>.45?1:0;
  place(P.root,760,1046,1.0);P.arm.setAttribute("transform",R(-60-60*E((u-.35)/.15),10,-578));P.head.setAttribute("transform",R(8,820,520));blink(P,t,up?20:0);
  place(M.root,x-up*40,1046-jump-up*260*E((u-.5)/.15),.62,true);M.legF.setAttribute("transform",R(20*Math.sin(t*11)*(1-up),20,-350));M.legB.setAttribute("transform",R(-20*Math.sin(t*11)*(1-up),-20,-350));
  M.arm.setAttribute("transform",R(-150,10,-578));};};
function chairScene(sleep){ wall("#aebcba","#66787a","#1c2526");
 for(let i=0;i<4;i++)el($("back"),"rect",{x:-200+i*560,y:60,width:300,height:22,rx:10,fill:"#fffbe8"});
 el($("glow"),"ellipse",{id:"cl",cx:900,cy:200,rx:900,ry:220,fill:"#fffbe8",opacity:.3,filter:"url(#soft)"});
 const ch=el($("mid"),"g",{});for(let i=0;i<4;i++){const x=300+i*330;el(ch,"path",{fill:"#4a6670",d:`M${x} 880 h260 v26 h-260Z M${x+10} 700 h240 v20 h-240Z`});el(ch,"path",{fill:INK,d:`M${x+20} 906 h16 v140 h-16Z M${x+224} 906 h16 v140 h-16Z`});}
 const P=seated($("mid"),{});place(P.root,0,40,1);P.arm.setAttribute("opacity",0);
 el($("front"),"rect",{x:-300,y:1046,width:2700,height:400,fill:INK});const zz=zText($("fx"));
 return t=>{const u=t/D;if(!sleep){P.head.setAttribute("transform",R(6+14*E((u-.4)/.6),820,520));blink(P,t,12+14*E((u-.4)/.6));return;}
  const f=E((u-.12)/.3);P.torso.setAttribute("transform",R(18*f,720,860));P.head.setAttribute("transform",R(18+30*f,820,520));if(P.lid)P.lid.setAttribute("height",f>.2?26:16);
  const dim=E((u-.45)/.4);$("cam").setAttribute("opacity",1-.5*dim);$("cl").setAttribute("opacity",.3*(1-dim));zz(t,560,560,.5*D);};}
SC.chair=()=>chairScene(false);SC.chairfall=()=>chairScene(true);
// ======================= EP8 · ICE AGE (Naya) =======================
const BONE="#e9dcc0",FUR="#3a2c22";
function fireAt(par,x,y,s=1,id="f"){ // flames + glow; returns upd(t,level 0..1)
 const gl=el($("glow"),"ellipse",{cx:x,cy:y-60*s,rx:260*s,ry:200*s,fill:"#ff9a3c",opacity:.5,filter:"url(#soft)"});
 const g=el(par,"g",{transform:`translate(${x} ${y}) scale(${s})`});
 el(g,"path",{fill:INK,d:"M-90 0 L-60 -26 L60 -26 L90 0Z"});[-50,-10,30].forEach((a,i)=>el(g,"rect",{x:a,y:-34,width:46,height:12,rx:6,fill:BONE,transform:`rotate(${i%2?14:-12} ${a+23} -28)`}));
 const fl=[["#ffb347",1],["#ff7b2e",.78],["#ffe38a",.48]].map(([c,k])=>el(g,"path",{fill:c}));
 const co=el(g,"ellipse",{cx:0,cy:-26,rx:60,ry:10,fill:"#ff5a1e",opacity:0});
 return (t,lv=1)=>{fl.forEach((p,i)=>{const k=[1,.78,.48][i]*lv,h=(150+30*Math.sin(t*9+i*2))*k,w=60*k+6,sw=14*Math.sin(t*6+i);
   p.setAttribute("d",`M${-w} -26 Q${-w*.9} ${-26-h*.45} ${sw-w*.2} ${-26-h*.7} Q${sw} ${-26-h} ${sw+w*.15} ${-26-h*.65} Q${w*.95} ${-26-h*.4} ${w} -26Z`);p.setAttribute("opacity",lv>.05?1:0);});
  co.setAttribute("opacity",cl(1.2-lv)*(.6+.4*Math.sin(t*5)));gl.setAttribute("opacity",(.15+.45*lv)*(.85+.15*Math.sin(t*7)));gl.setAttribute("rx",(120+160*lv)*s);};}
function snowFx(n=140,seed=3){const fl=[];let r=seed;const rnd=()=>{r=(r*9301+49297)%233280;return r/233280;};
 for(let i=0;i<n;i++)fl.push({e:el($("fx"),"ellipse",{rx:2+rnd()*4,ry:1.5+rnd()*2,fill:"#eef4ff",opacity:.5+rnd()*.5}),x:rnd()*2400-200,y:rnd()*1200,v:.6+rnd()*.8});
 return (t,wind=1)=>fl.forEach(f=>{const x=((f.x+t*620*wind*f.v)%2500+2500)%2500-260,y=((f.y+t*110*f.v+30*Math.sin(t*2+f.x))%1200+1200)%1200-60;
  f.e.setAttribute("cx",x);f.e.setAttribute("cy",y);f.e.setAttribute("rx",(2+4*f.v)*(1+1.6*wind*f.v));});}
function hills(par,y=880,c=INK){el(par,"path",{fill:c,d:`M-300 ${y} Q200 ${y-70} 600 ${y-20} Q1000 ${y+30} 1400 ${y-50} Q1800 ${y-90} 2300 ${y-10} V1400 H-300Z`});}
function boneDome(par,x,y,s=1,door=true){const g=el(par,"g",{transform:`translate(${x} ${y}) scale(${s})`});
 el(g,"path",{fill:INK,d:"M-330 0 Q-320 -300 0 -330 Q320 -300 330 0Z"});
 for(let i=0;i<9;i++){const a=-150+i*37.5;el(g,"path",{fill:"none",stroke:"#2b2724","stroke-width":10,d:`M${a} 0 Q${a*0.85} -170 ${a*0.35} -310`});}           // tusk ribs on the hide
 for(let i=0;i<7;i++)el(g,"path",{fill:"#2b2724",d:`M${-320+i*95} 0 q20 -60 45 -50 q30 8 30 50Z`});                                             // jaw bones at the base
 const tk=[[-120,1],[120,-1]].map(([cx,f])=>el(g,"path",{fill:"none",stroke:BONE,"stroke-width":18,"stroke-linecap":"round",d:`M${cx} 0 Q${cx+f*-40} -150 ${cx+f*80} -230`}));
 let dr=null;if(door){dr=el(g,"path",{fill:"#ffb04a",d:"M-60 0 Q-60 -140 0 -150 Q60 -140 60 0Z"});}
 return {g,door:dr};}
function mammoth(par,x,y,s=1,flip=false){const g=el(par,"g",{});
 el(g,"path",{fill:INK,d:"M-230 -120 Q-250 -330 -60 -360 Q60 -400 150 -330 Q230 -280 240 -170 L235 -110 H-230Z"});               // body + hump
 el(g,"path",{fill:INK,d:"M140 -340 Q260 -380 300 -290 Q330 -220 300 -150 Q290 -60 320 0 L295 0 Q262 -60 262 -140 L230 -170Z"});    // head + trunk
 el(g,"path",{fill:"none",stroke:BONE,"stroke-width":16,"stroke-linecap":"round",d:"M265 -190 Q340 -100 250 -60 Q200 -50 205 -95"});       // tusk
 el(g,"path",{fill:INK,d:"M-250 -170 Q-280 -120 -262 -80 L-248 -150Z"});                                                          // tail
 for(let i=0;i<12;i++)el(g,"path",{fill:INK,d:`M${-220+i*38} -125 l10 40 l12 -38Z`});                                              // shaggy fringe
 const legs=[-180,-90,60,150].map(cx=>el(g,"path",{fill:INK,d:`M${cx-30} -130 H${cx+30} L${cx+26} 0 H${cx-26}Z`}));
 return {g,set:(t,px,walk=1)=>{g.setAttribute("transform",`translate(${px} ${y}) scale(${flip?-s:s} ${s})`);legs.forEach((l,i)=>l.setAttribute("transform",R(9*walk*Math.sin(t*3+(i%2?Math.PI:0)),[-180,-90,60,150][i],-130)));}};}
function bundle(par,x,y,s=1){const g=el(par,"g",{transform:`translate(${x} ${y}) scale(${s})`});
 el(g,"path",{fill:FUR,d:"M-70 10 Q-80 -50 -20 -62 Q50 -70 72 -20 Q80 20 40 34 Q-40 44 -70 10Z"});el(g,"circle",{cx:46,cy:-46,r:24,fill:"#2a201a"});
 for(let i=0;i<7;i++)el(g,"path",{fill:"#4d3a2c",d:`M${-60+i*18} ${-50+(i%2)*6} l8 -10 l6 12Z`});return g;}
function naya(par,o={}){const P=seated(par,{pony:1,coat:1,...o});P.arm.setAttribute("opacity",0);       // arms wrapped around the baby
 const ar=el(P.torso,"path",{fill:INK,d:"M790 570 Q860 560 880 640 Q900 720 860 760 L800 770 Q770 740 800 720 L840 700 Q850 650 812 610Z"});
 P.baby=bundle(P.torso,880,700,1.1);el(P.torso,"path",{fill:INK,d:"M820 720 Q900 760 960 720 Q975 740 950 760 Q880 790 812 760Z"});return P;}
function interior(){wall("#c08a56","#6e4830","#1a120c");
 el($("back"),"path",{fill:"#6b4a33",opacity:.55,d:"M-300 1046 Q-200 -120 960 -160 Q2120 -120 2220 1046Z"});
 for(let i=0;i<8;i++)el($("back"),"path",{fill:"none",stroke:"#4a3426","stroke-width":26,d:`M${-100+i*300} 1046 Q${300+i*90} 200 ${960} ${-120+i*10}`,opacity:.8});
 el($("front"),"rect",{x:-300,y:1046,width:2700,height:400,fill:INK});}
SC.blizzard=()=>{ wall("#5f7894","#2e3d52","#0e141d");
 hills($("back"),930,"#1f2a38");const D1=boneDome($("mid"),1250,1000,1.15);el($("glow"),"ellipse",{id:"dg",cx:1250,cy:900,rx:200,ry:160,fill:"#ffb04a",opacity:.5,filter:"url(#soft)"});
 el($("front"),"path",{fill:INK,d:"M-300 1000 Q400 960 960 1010 Q1500 1050 2300 990 V1400 H-300Z"});const sn=snowFx(170,5);
 return t=>{sn(t,1.2+.4*Math.sin(t*.8));$("dg").setAttribute("opacity",.35+.15*Math.sin(t*5));D1.door.setAttribute("fill",Math.sin(t*7)>.6?"#ffc46a":"#ffb04a");};};
SC.steppe=()=>{ wall("#9fb3c7","#5d7085","#1e2732");
 hills($("back"),860,"#4a5a6c");el($("back"),"circle",{cx:420,cy:300,r:70,fill:"#e8eef4",opacity:.7});
 const m1=mammoth($("mid"),0,1010,.85),m2=mammoth($("mid"),0,960,.55),m3=mammoth($("back"),0,900,.35);
 const gr=[];for(let i=0;i<26;i++)gr.push(el($("front"),"path",{fill:INK,d:""}));el($("front"),"rect",{x:-300,y:1030,width:2700,height:400,fill:INK});const sn=snowFx(70,9);
 return t=>{const u=t/D;m1.set(t,300+320*u);m2.set(t,1100+200*u,.8);m3.set(t,1550+100*u,.6);sn(t,.9);
  gr.forEach((g,i)=>{const x=-200+i*95,b=18*Math.sin(t*2.2+i);g.setAttribute("d",`M${x} 1034 q${10+b} -50 ${16+b*1.6} -80 q-4 40 4 80 q${12+b} -36 ${26+b} -54 q-8 30 -2 54Z`);});};};
SC.fireout=()=>{ interior();const F=fireAt($("mid"),1120,980,1.2);const N=naya($("mid"),{});place(N.root,-160,40,.95);
 el($("back"),"path",{fill:"#2c3e55",d:"M1700 1046 Q1700 760 1840 740 Q1980 760 1980 1046Z"});const sn=()=>{};
 return t=>{const u=t/D,lv=cl(1-.85*E(u/.85))*(.75+.25*Math.sin(t*3.1)*Math.sin(t*5.3));F(t,lv);sn(t,1.6);
  N.head.setAttribute("transform",R(14+3*Math.sin(t*.9),820,520));N.torso.setAttribute("transform",R(2*Math.sin(t*1.3),720,860));blink(N,t,12);
  $("w0").setAttribute("stop-color",lv>.4?"#c08a56":"#7a5236");};};
SC.naya=()=>{ interior();const F=fireAt($("mid"),1200,990,1.1);const N=naya($("mid"),{});place(N.root,-120,40,1);
 return t=>{F(t,.8);N.torso.setAttribute("transform",R(4*Math.sin(t*1.4),720,860));N.head.setAttribute("transform",R(16+3*Math.sin(t*1.4+.6),820,520));blink(N,t,14);};};
SC.wind=()=>{ wall("#7d93ab","#3d4e63","#121a24");hills($("back"),900,"#2a3646");
 const P=standing($("mid"),{coat:1,hat:0});const sn=snowFx(190,4);el($("front"),"path",{fill:INK,d:"M-300 1030 Q900 1000 2300 1040 V1400 H-300Z"});
 const hood=el(P.head,"path",{fill:INK,d:"M735 420 Q700 300 790 250 Q880 220 940 290 L900 300 Q840 270 790 300 Q750 340 770 430Z"});
 return t=>{const u=t/D;place(P.root,500+500*u,1032,1.0);P.body.setAttribute("transform",R(12+2*Math.sin(t*2),0,-20));
  P.legF.setAttribute("transform",R(16*Math.sin(t*3.2),20,-350));P.legB.setAttribute("transform",R(-16*Math.sin(t*3.2),-20,-350));
  P.arm.setAttribute("transform",R(-20+4*Math.sin(t*14),10,-578));P.head.setAttribute("transform",`translate(${2*Math.sin(t*23)} 0) `+R(10,820,520));blink(P,t,10);sn(t,1.8);};};
SC.sew=()=>{ interior();const F=fireAt($("mid"),1500,990,.9);
 const M=seated($("mid"),{pony:1,coat:1});place(M.root,-60,40,1);
 const hide=el(M.fore,"g",{});el(hide,"path",{fill:"#5a4232",d:"M1010 700 Q1120 660 1240 700 L1250 820 Q1130 850 1000 820Z"});for(let i=0;i<10;i++)el(hide,"path",{fill:"#3a2a20",d:`M${1005+i*25} 822 l10 18 l8 -16Z`});
 const nd=el($("fx"),"g",{});el(nd,"path",{d:"M0 0 L110 -6",stroke:BONE,"stroke-width":7,"stroke-linecap":"round"});const th=el($("fx"),"path",{fill:"none",stroke:CREAM,"stroke-width":2.5});
 return t=>{F(t,.7);const c=(t%1.6)/1.6,up=Math.sin(Math.PI*c);M.arm.setAttribute("transform",R(-18-22*up,820,600));M.fore.setAttribute("transform",R(-10-16*up,905,780));
  const nx=1110+40*up,ny=760-120*up;nd.setAttribute("transform",`translate(${nx-110} ${ny}) rotate(${-30*up})`);th.setAttribute("d",`M1110 760 Q${nx-40} ${ny+40} ${nx} ${ny}`);
  M.head.setAttribute("transform",R(18,820,520));blink(M,t,14);};};
SC.cave=()=>{ wall("#6a7d92","#2c3644","#0b0f14");
 el($("mid"),"path",{fill:INK,"fill-rule":"evenodd",d:"M-300 -300 H2300 V1400 H-300Z M-300 520 Q100 460 360 560 Q700 680 1100 640 Q1500 600 1700 700 Q1840 780 1760 900 Q1500 1000 1100 960 Q700 930 380 900 Q100 880 -300 940Z"});
 const F=fireAt($("mid"),1500,915,.55);const ppl=[1380,1440,1590].map((x,i)=>{const P=seated($("mid"),{pony:i==1});place(P.root,x-500*.42,915-860*.42,.42,i==2);return P;});
 const sn=()=>{};el($("glow"),"ellipse",{cx:1400,cy:860,rx:420,ry:160,fill:"#ff9a3c",opacity:.35,filter:"url(#soft)"});
 return t=>{F(t,.8);sn(t,1.5);ppl.forEach((P,i)=>blink(P,t+i,8));};};
SC.bonehouse=()=>{ wall("#8fa3b8","#4a5a6c","#151c24");hills($("back"),930,"#2a3646");el($("front"),"rect",{x:-300,y:1040,width:2700,height:400,fill:INK});
 const g=el($("mid"),"g",{transform:"translate(1000 1040) scale(1.25)"});
 const jaws=[];for(let i=0;i<7;i++)jaws.push(el(g,"path",{fill:BONE,d:`M${-320+i*95} 0 q20 -60 45 -50 q30 8 30 50Z`,opacity:0}));
 const ribs=[];for(let i=0;i<9;i++){const a=-150+i*37.5;ribs.push(el(g,"path",{fill:"none",stroke:BONE,"stroke-width":14,"stroke-linecap":"round",d:`M${a} 0 Q${a*0.85} -170 ${a*0.35} -310`,"stroke-dasharray":"400","stroke-dashoffset":"400"}));}
 const hide=el(g,"path",{fill:FUR,opacity:0,d:"M-330 0 Q-320 -300 0 -330 Q320 -300 330 0Z"});const door=el(g,"path",{fill:"#ffb04a",opacity:0,d:"M-60 0 Q-60 -140 0 -150 Q60 -140 60 0Z"});
 const P=standing($("mid"),{coat:1});const sk=snowFx(50,8);
 return t=>{const u=t/D;jaws.forEach((j,i)=>j.setAttribute("opacity",E((u-.02-i*.03)/.05)));ribs.forEach((r,i)=>r.setAttribute("stroke-dashoffset",400*(1-E((u-.22-i*.035)/.08))));
  hide.setAttribute("opacity",.92*E((u-.62)/.14));door.setAttribute("opacity",E((u-.8)/.08));place(P.root,380,1040,.9);P.arm.setAttribute("transform",R(-40-20*Math.sin(t*3)*(u<.6),10,-578));blink(P,t,4);sk(t,.7);};};
SC.lightning=()=>{ wall("#3c4a63","#1d2433","#07090e");hills($("back"),900,"#141a24");
 const tree=el($("mid"),"path",{fill:INK,d:"M1250 1040 L1262 760 L1180 640 L1200 630 L1268 720 L1280 560 L1300 560 L1302 700 L1380 600 L1396 612 L1310 760 L1318 1040Z"});
 const bolt=el($("fx"),"path",{fill:"#fff6c8",d:"M1300 -40 L1240 220 L1300 230 L1230 470 L1290 480 L1280 600 L1360 360 L1300 350 L1370 120 L1310 110Z",opacity:0});
 const F=fireAt($("mid"),1285,640,.8);const G=fireAt($("mid"),1150,1040,.7);el($("front"),"rect",{x:-300,y:1040,width:2700,height:400,fill:INK});
 const P=standing($("mid"),{coat:1});const br=el(P.arm,"g",{});el(br,"path",{d:"M40 -370 L70 -230",stroke:INK,"stroke-width":14,"stroke-linecap":"round"});const B=fireAt(br,70,-230,.4);
 return t=>{const u=t/D,hit=u>.22&&u<.28,fl=E((u-.26)/.1);bolt.setAttribute("opacity",hit?1:0);$("w0").setAttribute("stop-color",hit?"#e8ecf5":"#3c4a63");
  F(t,fl);G(t,E((u-.35)/.15));place(P.root,200+500*E((u-.4)/.35),1040,.95);P.legF.setAttribute("transform",R(14*Math.sin(t*4)*(u<.75),20,-350));P.legB.setAttribute("transform",R(-14*Math.sin(t*4)*(u<.75),-20,-350));
  const lift=E((u-.78)/.1);P.arm.setAttribute("transform",R(-40-80*lift,10,-578));br.setAttribute("opacity",lift);B(t,lift);blink(P,t,lift?0:6);};};
SC.ember=()=>{ wall("#2f3b52","#161d2a","#06080c");hills($("back"),920,"#10151e");el($("front"),"rect",{x:-300,y:1040,width:2700,height:400,fill:INK});
 const P=standing($("mid"),{coat:1});const br=el(P.arm,"g",{});el(br,"path",{d:"M40 -370 L70 -230",stroke:INK,"stroke-width":14,"stroke-linecap":"round"});const B=fireAt(br,70,-230,.45);
 const sp=[];for(let i=0;i<18;i++)sp.push(el($("fx"),"circle",{r:5,fill:"#ffb04a",opacity:0}));
 return t=>{const u=t/D,x=400+900*u;place(P.root,x,1040,1);P.legF.setAttribute("transform",R(15*Math.sin(t*3),20,-350));P.legB.setAttribute("transform",R(-15*Math.sin(t*3),-20,-350));
  P.arm.setAttribute("transform",R(-120,10,-578));P.body.setAttribute("transform",R(4,0,-20));B(t,.9);blink(P,t,4);
  sp.forEach((s,i)=>{const a=((t*.9+i/18)%1);s.setAttribute("cx",x+281+30*Math.sin(i*2.3+t)-140*a);s.setAttribute("cy",1040-860-180*a);s.setAttribute("opacity",(1-a)*.9);});};};
SC.spark=()=>{ wall("#4a3426","#22170f","#080504");
 const hA=el($("mid"),"g",{}),hB=el($("mid"),"g",{});
 el(hA,"path",{fill:INK,d:"M-500 120 Q-200 60 -40 40 Q20 30 30 -10 Q30 -60 -30 -70 L-200 -60 Q-400 -40 -500 -40Z"});el(hA,"path",{fill:"#8a8f96",d:"M-60 -120 L60 -130 L80 -40 L-50 -30Z"});   // flint
 el(hB,"path",{fill:INK,d:"M500 120 Q200 60 40 40 Q-20 30 -30 -10 Q-30 -60 30 -70 L200 -60 Q400 -40 500 -40Z"});el(hB,"path",{fill:"#c9a74a",d:"M-40 -110 Q20 -150 70 -100 Q90 -50 40 -30 Q-30 -20 -50 -60Z"}); // pyrite
 const nest=el($("mid"),"g",{transform:"translate(960 960)"});for(let i=0;i<14;i++)el(nest,"path",{fill:"none",stroke:"#7a6a4a","stroke-width":5,d:`M${-140+i*20} 0 Q${-60+i*8} ${-60-(i%3)*10} ${140-i*20} -6`});
 const F=fireAt(nest,0,0,.8);const sp=[];for(let i=0;i<26;i++)sp.push(el($("fx"),"circle",{r:5,fill:"#ffe38a",opacity:0}));
 const hits=[.18,.36,.54];
 return t=>{const u=t/D;let k=0;hits.forEach(h=>{const d=u-h;if(d>-.08&&d<.02)k=Math.max(k,1-Math.abs(d+.03)/.05);});
  hA.setAttribute("transform",`translate(${820+30*k} 560) rotate(${-10+6*k})`);hB.setAttribute("transform",`translate(${1100-60*k} ${520+40*k}) rotate(${12-10*k})`);
  let ls=-1;hits.forEach(h=>{if(u>h)ls=h;});const sa=ls<0?99:(u-ls)/.06;
  sp.forEach((s,i)=>{const a=cl(sa),ang=(-.2-i*.12),dist=40+i*16;s.setAttribute("cx",960+Math.cos(ang)*dist*a*3);s.setAttribute("cy",620-Math.sin(ang)*dist*a*1.5+300*a*a);s.setAttribute("opacity",sa<1?(1-a):0);});
  F(t,E((u-.6)/.3));};};
SC.oldman=()=>{ interior();const F=fireAt($("mid"),1150,990,1.15);const M=seated($("mid"),{coat:1});place(M.root,-120,40,1);
 const bn=el(M.fore,"rect",{x:1060,y:780,width:120,height:26,rx:13,fill:BONE});const hump=el(M.torso,"path",{fill:INK,d:"M650 640 Q680 560 760 540 L700 700Z"});
 return t=>{const u=t/D,c=(t%3.4)/3.4,rc=Math.sin(Math.PI*cl(c/.6)),flare=E((c-.45)/.1)*(1-E((c-.75)/.25));
  M.arm.setAttribute("transform",R(18*rc,820,600));M.fore.setAttribute("transform",R(10*rc,905,780));bn.setAttribute("opacity",c<.5?1:0);
  F(t,.65+.35*flare+.15*E((u-.1)/.4));M.torso.setAttribute("transform",R(8,720,860));M.head.setAttribute("transform",R(12,820,520));blink(M,t,10);};};
SC.marrow=()=>{ interior();const F=fireAt($("mid"),1650,990,.8);const M=seated($("mid"),{coat:1});place(M.root,-100,40,1);
 el($("mid"),"path",{fill:"#2b2724",d:"M1020 1046 Q1030 960 1110 950 Q1200 950 1210 1046Z"});
 const b1=el($("mid"),"g",{}),b2=el($("mid"),"g",{});el(b1,"rect",{x:1040,y:925,width:80,height:30,rx:12,fill:BONE});el(b2,"rect",{x:1120,y:925,width:80,height:30,rx:12,fill:BONE});
 const mw=el($("mid"),"ellipse",{cx:1120,cy:940,rx:14,ry:10,fill:"#f3e2b0",opacity:0});const st=el(M.fore,"circle",{cx:1100,cy:800,r:34,fill:"#55504a"});
 return t=>{F(t,.7);const c=(t%1.7)/1.7,up=c<.7?E(c/.7):1-E((c-.7)/.12),hitN=Math.floor(t/1.7),open=hitN>=2;
  M.arm.setAttribute("transform",R(-35*up,820,600));M.fore.setAttribute("transform",R(-30*up+15,905,780));
  b1.setAttribute("transform",open?R(-14,1080,940):"");b2.setAttribute("transform",open?R(14,1160,940):"");mw.setAttribute("opacity",open?1:0);blink(M,t,6);};};
SC.women=()=>{ interior();const F=fireAt($("mid"),960,1000,.95);
 const A=standing($("mid"),{pony:1,dress:1,coat:1}),B=standing($("mid"),{pony:1,dress:1,coat:1}),Cc={};
 place(A.root,420,1046,.95);place(B.root,1500,1046,.95,true);
 const bb=bundle($("fx"),0,0,.9);
 return t=>{const u=t/D,p=E((u-.2)/.5),x=420+150+(1500-150-570)*p,y=1046-560-120*Math.sin(Math.PI*p);F(t,.75);
  bb.setAttribute("transform",`translate(${x} ${y}) scale(.9)`);A.arm.setAttribute("transform",R(-70*(1-p)-20,10,-578));B.arm.setAttribute("transform",R(-70*p-20,10,-578));
  A.head.setAttribute("transform",R(10,820,520));B.head.setAttribute("transform",R(10,820,520));blink(A,t,6);blink(B,t+1,6);};};
SC.spring=()=>{ wall("#f3d9a8","#c49a6c","#4a3a30");
 el($("glow"),"ellipse",{cx:1500,cy:300,rx:500,ry:260,fill:"#fff2c8",opacity:.6,filter:"url(#soft)"});el($("back"),"circle",{cx:1500,cy:330,r:110,fill:"#fff1d0"});
 hills($("back"),880,"#8a7a5a");const H=boneDome($("mid"),420,1040,1.0,true);H.door.setAttribute("fill","#3a2a20");
 el($("front"),"rect",{x:-300,y:1040,width:2700,height:400,fill:INK});for(let i=0;i<20;i++)el($("front"),"path",{fill:INK,d:`M${-100+i*120} 1042 q8 -50 18 -70 q-2 40 6 70Z`});
 const P=standing($("mid"),{pony:1,dress:1,coat:1});const bb=bundle(P.arm,60,-430,.7);
 const birds=[0,1,2,3].map(i=>el($("fx"),"path",{fill:"none",stroke:INK,"stroke-width":5,"stroke-linecap":"round"}));
 return t=>{const u=t/D,w=E(u/.45),lift=E((u-.5)/.2);place(P.root,760+480*w,1040,1);P.legF.setAttribute("transform",R(14*Math.sin(t*3.4)*(w<.98),20,-350));P.legB.setAttribute("transform",R(-14*Math.sin(t*3.4)*(w<.98),-20,-350));
  P.arm.setAttribute("transform",R(-40-110*lift,10,-578));P.head.setAttribute("transform",R(-18*lift,820,520));blink(P,t,0);
  birds.forEach((b,i)=>{const x=700+i*160+t*60,y=260+i*40+10*Math.sin(t*2+i),f=14*Math.sin(t*9+i);b.setAttribute("d",`M${x-26} ${y+f*.4} Q${x-12} ${y-10+f} ${x} ${y} Q${x+12} ${y-10+f} ${x+26} ${y+f*.4}`);});};};
SC.endcard8=()=>{ wall("#2e3c4c","#1a2430","#0b0f14");
 el($("glow"),"rect",{x:1000,y:240,width:760,height:430,fill:"#ffd23f",opacity:.25,filter:"url(#soft)"});
 const fr=el($("mid"),"g",{});el(fr,"rect",{x:1020,y:260,width:720,height:405,rx:18,fill:"#9aa6a4",stroke:CREAM,"stroke-width":8});
 const inner=el(fr,"g",{transform:"translate(1020 260) scale(.375)"});el(inner,"rect",{x:0,y:0,width:1920,height:1080,fill:"#aebcba"});
 for(let i=0;i<3;i++){const x=200+i*560;el(inner,"path",{fill:"#4a6670",d:`M${x} 880 h260 v26 h-260Z M${x+10} 700 h240 v20 h-240Z`});}
 const J=seated(inner,{});place(J.root,500,40,1);J.arm.setAttribute("opacity",0);J.head.setAttribute("transform",R(48,820,520));J.torso.setAttribute("transform",R(18,720,860));J.lid.setAttribute("height",26);
 el(inner,"rect",{x:0,y:1046,width:1920,height:40,fill:INK});
 const lb=el($("mid"),"text",{x:1380,y:220,"text-anchor":"middle","font-family":"Georgia,DejaVu Serif,serif","font-weight":"700","font-size":64,fill:"#ffd23f"});lb.textContent="WATCH NEXT";
 const sb=el($("mid"),"text",{x:1380,y:730,"text-anchor":"middle","font-family":"Georgia,DejaVu Serif,serif","font-weight":"700","font-size":46,fill:CREAM});sb.textContent="7 DAYS WITHOUT SLEEP";
 const zz=zText($("fx"));const F=fireAt($("mid"),640,1000,.7);const N=naya($("mid"),{});place(N.root,-420,90,.9);
 el($("front"),"rect",{x:-300,y:1046,width:2700,height:400,fill:INK});
 return t=>{F(t,.7);zz(t,1560,600,.3);lb.setAttribute("opacity",.75+.25*Math.sin(t*3));N.head.setAttribute("transform",R(-6+2*Math.sin(t),820,520));blink(N,t,4);};};
const CAMS8={blizzard:"drift",steppe:"pan",fireout:"in",naya:"in",wind:"pan",sew:"in",cave:"pan",bonehouse:"out",lightning:"drift",ember:"pan",spark:"in",oldman:"in",marrow:"in",women:"drift",spring:"out",endcard8:"drift"};
const upd=(SC[SCENE]||SC.tripp)();
const DIR=(SCENE.length%2)?1:-1;
const CAMS={stapler:"shake",shiver:"shake",car:"shake",blackout:"in",alarm7:"in",mirror:"in",coffee:"in",drawing:"in",photo:"in",missed:"in",walls:"drift",
 nightshift:"drift",fall:"out",couchfall:"out",party:"pan",route:"pan",bikewindow:"in",euphoria:"pan",redlight:"pan",bet:"out",miacall:"drift",endcard:"drift",dog:"drift"};
const CAM=Q.get("cam")||CAMS[SCENE]||CAMS8[SCENE]||(SCENE.length%3==0?"out":"in");
window.seek=t=>{const u=E(t/D);let z=1+0.07*u,dx=DIR*36*(u-.5),jx=0,jy=0,rot=0;
 if(CAM=="in"){z=1+0.11*u;dx=DIR*24*(u-.5);}
 else if(CAM=="out"){z=1.12-0.11*u;dx=-DIR*24*(u-.5);}
 else if(CAM=="pan"){z=1.07;dx=DIR*90*(u-.5);}
 else if(CAM=="drift"){z=1.05+0.025*Math.sin(t*.7);dx=26*Math.sin(t*.45);}
 else if(CAM=="shake"){z=1.04+0.05*u;dx=DIR*20*(u-.5);jx=5*Math.sin(t*13.1)+3*Math.sin(t*21.7);jy=4*Math.sin(t*17.3+1)+2*Math.sin(t*29.1);rot=.35*Math.sin(t*9.3);}
 jx+=1.6*Math.sin(t*1.9);jy+=1.2*Math.sin(t*1.3+2);                                                                     // лёгкое «ручное» дыхание камеры всегда
 $("cam").setAttribute("transform",`translate(${960+jx} ${540+jy}) rotate(${rot}) scale(${z}) translate(-960 -540)`);
  $("back").setAttribute("transform",`translate(${dx*0.3} 0)`);$("shad").setAttribute("transform",`translate(${dx*0.45} 0)`);$("glow").setAttribute("transform",`translate(${dx*0.7} 0)`);
 $("mid").setAttribute("transform",`translate(${dx} ${2*Math.sin(t*1.6)})`);$("fx").setAttribute("transform",`translate(${dx} 0)`);$("front").setAttribute("transform",`translate(${dx*1.5} 0)`);
 upd(t);};
window.seek(0);window.READY=true;
}
</script></body></html>
'''
SIL_DESC = {"sil_offer": "a paper silhouette of a man at a table; a hand slides an open briefcase with green money toward him",
            "sil_allnighter": "a paper silhouette of a man at a laptop late at night, a window with the moon",
            "sil_tripp": "a paper silhouette of a radio DJ at a microphone under a red ON AIR sign, drinking coffee, while his shadow on the wall falls asleep",
            "sil_undertaker": "a paper silhouette: a doctor with a medical bag enters through a door; his shadow on the wall looks like an undertaker with a top hat and a shovel",
            "sil_alarm": "a paper silhouette of a man sitting up in bed, a ringing orange alarm clock, sunrise in the window",
            "sil_desk": "a paper silhouette of a sleepy man at a desk at night under a yellow desk lamp, a wall clock",
            "sil_ruler": "a paper silhouette of a reaction test: a scientist drops a yellow ruler and a seated man tries to catch it",
            "sil_switchoff": "a big paper silhouette of a head in profile with yellow lights inside the head turning off",
            "sil_phone": "a paper silhouette of a sleepy man and a phone showing a red almost-empty battery",
            "sil_car": "a paper silhouette of a car driving at night with headlights, the driver's head drooping asleep"}
SIL_CHECK = {"sil_offer": "Is there an open briefcase with green money in it?", "sil_allnighter": "Is there a person sitting at a laptop?",
             "sil_tripp": "Is there a red sign with the words ON AIR?", "sil_undertaker": "Is there an open door with a person standing next to it?",
             "sil_alarm": "Is there a bed and an orange alarm clock?", "sil_desk": "Is there a desk lamp shining yellow light?",
             "sil_ruler": "Is there a yellow ruler?", "sil_switchoff": "Is there a head in profile with a brain drawn inside it?",
             "sil_phone": "Is there a phone screen showing a battery icon?", "sil_car": "Is there a car with a headlight beam shining forward from its front?"}
SIL_DESC.update({"sil_rats": "a paper silhouette of a lab: two cages with rats running in wheels under a lamp, a scientist with a clipboard", "sil_carshop": "a paper silhouette of a man with coffee dreaming of a red sports car in a thought bubble"})
SIL_DESC.update({"sil_coffee": "a paper silhouette of a man at night talking to a coffee machine with a red light", "sil_dispatch": "a paper silhouette of a dispatcher with a headset at a desk with three glowing screens",
 "sil_bet": "a paper silhouette of an office: two coworkers laughing, green cash on a desk", "sil_redlight": "a paper silhouette of a car braking late at a red traffic light at sunset",
 "sil_cups": "a paper silhouette of a sleepy man with coffee cups on a desk", "sil_stapler": "a paper silhouette: a stapler falls, a seated man shouts at his coworker",
 "sil_alarm7": "a big paper silhouette of a head in profile with a red glowing alarm spot inside the brain", "sil_vending": "a paper silhouette of a man at a vending machine with snacks",
 "sil_blackout": "a paper silhouette of a man at a computer monitor", "sil_route": "a map from above with a red pin and a small truck", "sil_walls": "a paper silhouette of a man in a room with a purple diamond wallpaper",
 "sil_drawer": "a paper silhouette of a man leaning back from a desk drawer full of orange flames", "sil_mirror": "a paper silhouette of a man looking at his reflection in an oval mirror",
 "sil_board": "a paper silhouette of a boy at a green chalkboard with 7 + 4 written on it", "sil_shiver": "a paper silhouette of a man in a coat with a mug, a hot sun in the window, a thermometer",
 "sil_call": "a paper silhouette of a man on a bed in front of a laptop with a video call", "sil_fall": "a paper silhouette of a man lying asleep on a bed, a laptop glowing",
 "sil_nightshift": "a big paper silhouette of a head in profile with a light brain being washed by teal water", "sil_folders": "a paper silhouette of a man, paper folders flying into a box labeled KEEP and a bin",
 "sil_dog": "a paper silhouette of a dog raising its paw for a man with a treat"})
SIL_CHECK.update({"sil_rats": "Is there a cage with a running wheel?", "sil_carshop": "Is there a red car inside a thought bubble?"})
SIL_FPS = 30                                                                # силуэты рисуем 30 к/с, в сборке → 60
def render_sil():
    """бумажные силуэты: каждая сцена — HTML-анимация, браузер без окна рисует её покадрово, FFmpeg склеивает в видео"""
    jobs = [(i, p_["scene"][4:]) for i, (k_, p_) in SPEC.items() if k_ == "b3d" and str(p_.get("scene", "")).startswith("sil_") and i < len(SH)
            and not (VERT and not (VK0 <= i <= VK1))]
    jobs = [(i, sc) for i, sc in jobs if not (os.path.exists(os.path.join(WORK, CLIPDIR, f"s{i:03d}.mp4")) and os.path.getsize(os.path.join(WORK, CLIPDIR, f"s{i:03d}.mp4")) > 1000)]
    if not jobs: return
    try:
        import playwright  # noqa
    except Exception:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "playwright"], check=False)
    r_ = subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "chromium"], capture_output=True, text=True)
    if r_.returncode != 0: subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], capture_output=True, text=True)
    os.makedirs(WORK, exist_ok=True); html = os.path.join(WORK, "_sil.html"); open(html, "w").write(SIL_HTML)
    # браузер запускаем ОТДЕЛЬНОЙ программой: внутри Jupyter/Colab/Kaggle синхронный Playwright падает (там уже крутится asyncio)
    jf = os.path.join(WORK, "_sil_jobs.json"); json.dump([dict(i=i, sc=sc, d=DUR[i] + 0.4) for i, sc in jobs], open(jf, "w"))
    rs = os.path.join(WORK, "_sil_render.py")
    open(rs, "w").write(r'''
import sys, os, json, math, subprocess, time
from playwright.sync_api import sync_playwright
html, jf, outdir, fps, ofps, W, H = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]), int(sys.argv[7])
jobs = json.load(open(jf)); t0 = time.time(); ok = 0
with sync_playwright() as pw:
    br = pw.chromium.launch(args=["--no-sandbox"]); pg = br.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=(H/1080 if H > W else 1))
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    for j in jobs:
        i, sc, d_ = j["i"], j["sc"], j["d"]; n = int(math.ceil(d_*fps)); fd = os.path.join("/tmp/sil_frames", "s%03d" % i); os.makedirs(fd, exist_ok=True)
        errs.clear(); pg.goto("file://" + html + "?scene=%s&dur=%.2f" % (sc, d_)); pg.wait_for_function("window.READY===true", timeout=20000)
        for k in range(n):
            pg.evaluate("seek(%.4f)" % (k/fps)); pg.screenshot(path=os.path.join(fd, "f_%05d.jpg" % k), type="jpeg", quality=93)
        if errs: print("  силуэт %d (%s): ошибка в сцене — %s" % (i, sc, errs[0][:120]), flush=True); continue
        out = os.path.join(outdir, "s%03d.mp4" % i); os.makedirs(outdir, exist_ok=True)
        vf_ = "scale=%d:%d:flags=lanczos,fps=%d" % (W, H, ofps)
        if H > W:                                   # шортс 9:16: сцена нарисована в высоком разрешении, вырезаем вертикальное окно там, где действие
            import numpy as np
            from PIL import Image
            prof = None
            for k in sorted({0, n//3, (2*n)//3, n - 1}):
                a = np.asarray(Image.open(os.path.join(fd, "f_%05d.jpg" % k)).convert("L"), np.float32)
                p_ = (np.abs(a - np.median(a)) > 40).sum(0).astype(np.float64); prof = p_ if prof is None else prof + p_
            ih_, iw_ = a.shape; cw_ = int(round(ih_*W/H)) // 2 * 2
            cs_ = np.convolve(prof, np.ones(cw_), "valid"); xs_ = np.arange(len(cs_)); c0_ = (iw_ - cw_)/2
            cs_ = cs_ + cs_.max()*0.25*(1 - np.abs(xs_ - c0_)/max(1, c0_))      # при равенстве — ближе к центру
            x_ = int(np.argmax(cs_))
            sm_ = np.convolve(prof, np.ones(41)/41, "same"); on_ = np.where(sm_ > sm_.max()*0.12)[0]
            l_, r_ = (int(on_[0]), int(on_[-1])) if len(on_) else (x_, x_ + cw_)
            if r_ - l_ <= cw_ + 40:                 # всё действие влезает — окно стоит
                x_ = int(min(max(0, (l_ + r_)/2 - cw_/2), iw_ - cw_)); xe_ = "%d" % x_
            else:                                   # действие шире кадра — камера плавно едет слева направо
                xa_ = int(min(max(0, l_ - 30), iw_ - cw_)); xb_ = int(min(max(0, r_ + 30 - cw_), iw_ - cw_)); D_ = max(1.0, n/fps)
                xe_ = "%d+%d*(0.5-0.5*cos(PI*min(max((t-0.4)/%.2f,0),1)))" % (xa_, xb_ - xa_, max(0.5, D_ - 1.2))
            vf_ = "crop=%d:%d:'%s':0,scale=%d:%d:flags=lanczos,fps=%d" % (cw_, ih_, xe_, W, H, ofps)
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(fd, "f_%05d.jpg"), "-vf", vf_,
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", out]
        if subprocess.run(cmd).returncode == 0: ok += 1
        subprocess.run(["rm", "-rf", fd])
        print("  силуэт %d (%s) готов, %d кадров (%.0f c)" % (i, sc, n, time.time() - t0), flush=True)
    br.close()
print("Силуэты: %d из %d сцен за %.1f мин" % (ok, len(jobs), (time.time() - t0)/60), flush=True)
''')
    r_ = subprocess.run([sys.executable, rs, html, jf, os.path.join(WORK, CLIPDIR), str(SIL_FPS), str(FPS), str(W), str(H)], capture_output=True, text=True)
    print(r_.stdout[-3000:], flush=True)
    if r_.returncode != 0: print("!!! силуэты: браузер упал —", r_.stderr[-600:], flush=True)
B3D_BAD = set()
def b3d_gate():
    qd = os.path.join(WORK, "_qa_b3d"); os.makedirs(qd, exist_ok=True); items = []
    for i, (k_, p_) in SPEC.items():
        if k_ != "b3d" or i >= len(SH): continue
        out = os.path.join(WORK, CLIPDIR, f"s{i:03d}.mp4")
        if not os.path.exists(out): B3D_BAD.add(i); continue
        fp = os.path.join(qd, f"{i}.jpg"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{DUR[i]*0.6:.2f}", "-i", out, "-frames:v", "1", "-vf", "scale=896:-2", fp])
        if not os.path.exists(fp): continue
        items.append(dict(key=str(i), image=fp, q=(f"This frame from an explainer video should show: {SIL_DESC.get(p_['scene']) or B3D_DESC.get(p_['scene'], p_['scene'])}. "
                     "Rate from 0 to 10 how clearly a viewer recognizes that and how good it looks (0 = random blocks or junk, 10 = clear and good-looking). Answer with one number.")))
    for it in list(items):                                                  # силуэты: вопрос «есть ли главное в кадре?» (ДА/НЕТ)
        sc0 = SPEC[int(it["key"])][1]["scene"]
        if sc0 in SIL_CHECK: items.append(dict(key=it["key"] + "c", image=it["image"], kind="yesno", q=SIL_CHECK[sc0] + " Answer YES or NO."))
    res = vlm(items, "3D-сцены и силуэты")
    if res is None: return
    chk = {k_[:-1]: str(v_).strip().upper().startswith("YES") for k_, v_ in res.items() if k_.endswith("c")}
    items = [it for it in items if not it["key"].endswith("c")]
    sil_bad = [it for it in items if SPEC[int(it["key"])][1]["scene"].startswith("sil_") and (vscore(res.get(it["key"])) < 4 or chk.get(it["key"]) is False)]
    sil_n = sum(1 for it in items if SPEC[int(it["key"])][1]["scene"].startswith("sil_"))
    trust_sil = len(sil_bad) <= 0.5*max(1, sil_n)
    if not trust_sil: print("Проверка силуэтов: модель забраковала больше половины — ей не доверяю, оставляю все", flush=True)
    for it in items:
        sc_ = vscore(res.get(it["key"])); i = int(it["key"]); is_sil = SPEC[i][1]["scene"].startswith("sil_")
        if is_sil:
            if sc_ < 4 or chk.get(it["key"]) is False: print(f"  (нейросеть сомневается в силуэте {i}, оценка {sc_} — сцену оставляю, она проверена по кадрам)", flush=True)
            sc_ = 10
        if sc_ < 7:
            B3D_BAD.add(i); os.remove(os.path.join(WORK, CLIPDIR, f"s{i:03d}.mp4"))
        print(f"  3D кадр {i} ({SPEC[i][1]['scene']}): оценка {sc_}/10", "✓ оставляю" if sc_ >= 7 else ("→ заменяю стоком" if i in REAL_SRC else "→ заменяю графикой"), flush=True)
PH_WANT = {"table": [r"^(?!.*(lamp|chair)).*\b(desk|table)\b"], "lamp": [r"desk lamp", r"\blamp\b"], "clock": [r"alarm clock", r"\bclock\b"],
           "book": [r"\bbooks?\b"], "mug": [r"\bmug\b", r"\bcup\b"], "chair": [r"\bchair\b"], "bed": [r"^(?!.*(lamp|side|table)).*\bbed\b"],
           "nightstand": [r"nightstand", r"bedside", r"\bcabinet\b", r"drawer"]}
def ph_models():
    """настоящие 3D-модели с Poly Haven (CC0): стол, лампа, будильник, книги, кружка, стул, кровать, тумбочка"""
    try: idx = json.loads(http_get("https://api.polyhaven.com/assets?type=models", timeout=60))
    except Exception as ex: print("Poly Haven недоступен:", str(ex)[:80]); return {}
    out = {}
    for key, pats in PH_WANT.items():
        best = None
        for pat in pats:
            for aid, a in sorted(idx.items(), key=lambda kv: -kv[1].get("download_count", 0)):
                if re.search(pat, str(a.get("name", "")).lower()) and not re.search(r"street|outdoor|broken|garden|grandfather|wall", str(a.get("name", "")).lower()):
                    best = aid; break
            if best: break
        if not best: continue
        try:
            fl = json.loads(http_get(f"https://api.polyhaven.com/files/{best}", timeout=60)).get("gltf", {})
            res = "1k" if "1k" in fl else (sorted(fl)[0] if fl else None)
            if not res: continue
            info = fl[res]["gltf"]; d_ = os.path.join(WORK, "_ph", best); os.makedirs(d_, exist_ok=True)
            main = os.path.join(d_, os.path.basename(info["url"]))
            if not os.path.exists(main): http_get(info["url"], main, 120)
            for rel, inc in (info.get("include") or {}).items():
                fp = os.path.join(d_, rel); os.makedirs(os.path.dirname(fp), exist_ok=True)
                if not os.path.exists(fp): http_get(inc["url"], fp, 120)
            out[key] = main; print(f"  3D-модель «{key}»: {idx[best].get('name', best)}", flush=True)
        except Exception as ex: print(f"  модель {key} не скачалась:", str(ex)[:80])
    print("Модели Poly Haven (CC0, Powered by Poly Haven):", len(out), "из", len(PH_WANT), flush=True)
    return out
PHM = ph_models() if any(k_ == "b3d" and not str(p_.get("scene", "")).startswith("sil_") for k_, p_ in SPEC.values()) else {}
pick_real()
try: render_sil()
except Exception as ex: print('!!! силуэтный блок упал — эти кадры заменятся стоком/графикой:', type(ex).__name__, str(ex)[:200])
try: render_b3d()
except Exception as ex: print('!!! 3D-блок упал — эти кадры заменятся графикой:', type(ex).__name__, str(ex)[:150])
try: b3d_gate()
except Exception as ex: print('!!! проверка 3D не прошла:', str(ex)[:120])
HYB = 0
for i, (k_, p_) in SPEC.items():                                           # длинная анимация → первые ~5 с анимации + сток «для воздуха»
    out = os.path.join(WORK, CLIPDIR, f"s{i:03d}.mp4")
    if k_ != "b3d" or i in B3D_BAD or i not in REAL_SRC or DUR[i] <= 6.5 or not os.path.exists(out) or os.path.exists(out + ".hyb"): continue
    T1 = min(5.0, max(3.5, DUR[i]*0.5)); D2 = DUR[i] + 0.4 - T1; n = max(1, min(len(REAL_SRC[i]), int(math.ceil(D2/3.5))))
    P_ = _pieces(REAL_SRC[i][:n], D2); T1 += max(0.0, D2 - sum(a_*k_ for _, _, a_, k_ in P_))   # если стока мало — анимация идёт дольше, без стоп-кадра
    vf = lambda k_: f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setpts={k_:.3f}*(PTS-STARTPTS),fps={FPS},setsar=1"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-t", f"{T1:.2f}", "-i", out]
    for src, off, a_, k_ in P_: cmd += ["-ss", f"{off:.2f}", "-t", f"{a_:.2f}", "-i", src]
    fc = f"[0:v]{vf(1.0)}[v0];" + ";".join(f"[{k + 1}:v]{vf(P_[k][3])}[v{k + 1}]" for k in range(n)) + ";" + "".join(f"[v{k}]" for k in range(n + 1)) + f"concat=n={n + 1}:v=1:a=0[o]"
    tmp = out[:-4] + "_h.mp4"
    if subprocess.run(cmd + ["-filter_complex", fc, "-map", "[o]", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", tmp]).returncode == 0:
        os.replace(tmp, out); open(out + ".hyb", "w").close(); HYB += 1
print("Длинных анимаций с добавленным стоком:", HYB, flush=True)
CLIPS = []
for i in range(len(SH)):
    if VERT and not (VK0 <= i <= VK1): CLIPS.append(None); continue          # шортс: рендерим только свой кусок
    out = os.path.join(WORK, CLIPDIR, f"s{i:03d}.mp4"); os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.exists(out) and os.path.getsize(out) > 1000: CLIPS.append(out); continue
    ok = False
    if VERT and i in REAL:                                                    # реальное видео: берём готовое 16:9 и режем по центру на весь экран 9:16
        src = os.path.join(WORK, "clips_john", f"s{i:03d}.mp4")
        if os.path.exists(src):
            ok = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vf", f"crop=ih*9/16:ih,scale={W}:{H}:flags=lanczos,fps={FPS}",
                                 "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", out]).returncode == 0
        if ok: CLIPS.append(out); continue
    if i in REAL or (i in B3D_BAD and i in REAL_SRC):
        try: ok = real_clip(i, out)
        except Exception as ex: print(f"  реальный кадр {i} не получился: {str(ex)[:80]}")
        if ok: CLIPS.append(out); continue
    for attempt, cls in enumerate([CUSTOM[i] if i < len(CUSTOM) else make_scene(i), Fallback]):
        try:
            if cls is Fallback: Fallback.IDX = i
            config.output_file = f"s{i:03d}_{attempt}"
            sc = cls(); sc.render()
            subprocess.run(["cp", str(sc.renderer.file_writer.movie_file_path), out], check=True); ok = True; break
        except Exception as ex:
            print(f"!!! кадр {i} (попытка {attempt+1}) упал: {type(ex).__name__}: {str(ex)[:140]}")
    CLIPS.append(out if ok else None)
    if i % 10 == 0: print(f"сцены: {i+1}/{len(SH)}")
print("Сцен готово:", sum(c is not None for c in CLIPS), "из", len(SH), "| реальных видео с Pixabay:", len(LIC))
GFX = set(i for i in range(len(SH)) if not (i in REAL_SRC and (i in REAL or i in B3D_BAD)) and not (SPEC.get(i, ("",))[0] == "b3d" and i not in B3D_BAD))
import csv
with open(os.path.join(WORK, "stock_used.csv"), "w", newline="") as fh: csv.writer(fh).writerows([["query", "page", "author"]] + LIC)
with open(os.path.join(WORK, "qa_report.csv"), "w", newline="") as fh: csv.writer(fh).writerows([["что проверяли", "кадр", "ответ нейросети"]] + QA_LOG)


# ---------- 5. ведущий: кеинг с «размешиванием» зелёного (стекло купола — настоящее полупрозрачное), цельные кадры без склеек ----------
# Говорит — цельный кадр со ртом (A1..A6). Молчит — эмоция (0 спокойный, 7 улыбка, 8 удивление). Косые взгляды (9, 10) не используем.
EMO = {"neutral": 0, "calm": 0, "serious": 0, "confident": 0, "thinking": 0, "curious": 0, "confused": 0, "skeptical": 0, "sly": 0, "teasing": 0,
       "happy": 7, "joy": 7, "amused": 7, "surprised": 8, "amazed": 8, "shock": 8, "scared": 8}
HOST_DIR = None
_a0 = files("A0.png")
if _a0: HOST_DIR = os.path.dirname(_a0[0])
def ff_key(a):
    """хромакей FFmpeg: chromakey + despill (убирает зелёный отсвет) + сжатие края на 1 px + лёгкое сглаживание"""
    import tempfile
    a8 = np.clip(a, 0, 255).astype(np.uint8)
    border = np.concatenate([a8[:8].reshape(-1, 3), a8[-8:].reshape(-1, 3), a8[:, :8].reshape(-1, 3), a8[:, -8:].reshape(-1, 3)])
    G = np.median(border, 0).astype(int); hexc = "0x%02X%02X%02X" % tuple(G)
    d = tempfile.mkdtemp(); i_, o_ = os.path.join(d, "i.png"), os.path.join(d, "o.png"); Image.fromarray(a8).save(i_)
    fc = (f"[0:v]format=rgba,chromakey={hexc}:0.16:0.06,despill=type=green:mix=0.6:expand=0.2,split[k][k2];"
          f"[k2]alphaextract,erosion,gblur=sigma=0.7[al];[k][al]alphamerge,format=rgba[o]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", i_, "-filter_complex", fc, "-map", "[o]", o_], check=True)
    r = np.asarray(Image.open(o_).convert("RGBA")).astype(np.float32); subprocess.run(["rm", "-rf", d])
    return r[..., :3], r[..., 3]/255
def dome_line(fg, al):
    """строка, где кончается стеклянный купол и начинается лоб"""
    R_, G_, B_ = fg[..., 0], fg[..., 1], fg[..., 2]
    skin = (al > 0.9) & (R_ > 150) & (R_ - B_ > 45) & (R_ > G_) & (G_ > B_)
    ys = np.where(al > 0.5)[0]
    if not len(ys): return None
    cols, w = skin.sum(1), (al > 0.5).sum(1)
    for y in range(ys.min(), fg.shape[0]):
        if w[y] > 0 and cols[y] > 0.35*w[y]: return y
    return None
def unmix_key(a):
    a = a.astype(np.float32)
    border = np.concatenate([a[:8].reshape(-1, 3), a[-8:].reshape(-1, 3), a[:, :8].reshape(-1, 3), a[:, -8:].reshape(-1, 3)])
    G = np.median(border, 0); kbg = max(40.0, G[1] - max(G[0], G[2]))
    k = a[..., 1] - np.maximum(a[..., 0], a[..., 2])
    alpha = 1 - np.clip((k - 6)/(kbg*0.92 - 6), 0, 1)
    solid = ndimage.binary_erosion(alpha > 0.97, iterations=2)
    lab_, n = ndimage.label(alpha > 0.04)
    if n:
        sz = ndimage.sum(np.ones_like(alpha), lab_, range(1, n + 1)); keep = np.isin(lab_, 1 + np.where(sz > 0.02*sz.max())[0])
        alpha *= ndimage.binary_dilation(keep, iterations=3)
    alpha = np.where(solid, 1.0, alpha); am = np.maximum(alpha, 0.02)[..., None]
    a_hard = np.clip((alpha - 0.38)/0.34, 0, 1); a_hard = a_hard*a_hard*(3 - 2*a_hard)       # вокселям нужен чёткий край, а не мыльный ореол
    alpha_out = ndimage.gaussian_filter(a_hard, 0.6)
    fg = np.clip((a - (1 - am)*G)/am, 0, 255)                                   # вычитаем зелёный, просвечивающий сквозь край/стекло
    gx = fg[..., 1] - np.maximum(fg[..., 0], fg[..., 2]); fg[..., 1] = np.where(gx > 0, fg[..., 1] - gx*0.85, fg[..., 1])
    return fg, np.clip(alpha_out, 0, 1), np.clip(alpha, 0, 1)
def glass_fix(fg, alpha, rgb):
    """купол = стеклянная колба: светлый холодный оттенок, яркий ободок, мягкий блик слева-сверху; сквозь стекло видно фон"""
    hsv = np.asarray(Image.fromarray(rgb.astype(np.uint8)).convert("HSV")).astype(np.float32)
    H_, S_, V_ = hsv[..., 0]*360/255, hsv[..., 1]/255, hsv[..., 2]/255
    glass = (H_ > 75) & (H_ < 200) & (S_ > 0.04) & (S_ < 0.55) & (V_ > 0.45) & (alpha > 0.3)
    glass = ndimage.binary_opening(glass, iterations=1); lab_, n = ndimage.label(glass)
    if n:
        sz = ndimage.sum(np.ones_like(alpha), lab_, range(1, n + 1)); glass = np.isin(lab_, 1 + np.where(sz > 0.05*sz.max())[0])
    g = ndimage.gaussian_filter(glass.astype(np.float32), 1.2)
    sc_ = max(2.0, rgb.shape[0]/260)
    dist = ndimage.distance_transform_edt(alpha > 0.3); rim = np.exp(-dist/(2.6*sc_))
    hi = np.clip((V_ - 0.85)/0.15, 0, 1)
    ys, xs = np.where(glass); spec = np.zeros_like(alpha)
    if len(ys):
        cy, cx = ys.min() + (ys.max() - ys.min())*0.3, xs.min() + (xs.max() - xs.min())*0.3
        ry, rx = (ys.max() - ys.min())*0.18, (xs.max() - xs.min())*0.09
        yy, xx = np.mgrid[0:alpha.shape[0], 0:alpha.shape[1]]
        u = ((xx - cx)*np.cos(0.5) + (yy - cy)*np.sin(0.5))/rx; v = (-(xx - cx)*np.sin(0.5) + (yy - cy)*np.cos(0.5))/ry
        spec = np.exp(-(u**2 + v**2)*1.5)*glass                               # мягкий блик на стекле
    a_glass = np.clip(0.5 + 0.45*rim + 0.45*hi + 0.45*spec, 0, 1)
    alpha2 = alpha*(1 - g) + np.minimum(alpha, a_glass)*g
    base_c = np.array([205, 232, 240], np.float32)
    glassc = base_c*(0.55 + 0.25*rim[..., None]) + (fg*0.0) + (spec*120 + rim*60 + hi*80)[..., None]
    return fg*(1 - g[..., None]) + np.clip(glassc, 0, 255)*g[..., None], alpha2
def decontam(fg, alpha, keep):
    """края: цвет полупрозрачных пикселей берём у ближайшего «плотного» пикселя — без жёлто-зелёной каймы"""
    core = ndimage.binary_erosion(alpha > 0.97, iterations=3) & ~keep
    if not core.any(): return fg
    _, (iy, ix) = ndimage.distance_transform_edt(~core, return_indices=True)
    edge = (alpha > 0.003) & ~core & ~keep
    out = fg.copy(); out[edge] = fg[iy[edge], ix[edge]]
    return out
HOSTF, HBOX, BAN = {}, {}, set()
if HOST_DIR:
    for S in "ABD":
        raw = {}
        for q in range(9):
            p_ = os.path.join(HOST_DIR, f"{S}{q}.png")
            if os.path.exists(p_): raw[q] = np.asarray(Image.open(p_).convert("RGB")).astype(np.float32)
        if 0 not in raw: continue
        base = raw[0]; TX = {"A": 400, "B": 300, "D": 300}[S]
        for q in range(5, 9):                       # у кадров 5–8 кривые края тайла → берём их из базового кадра
            if q in raw:
                raw[q][752:] = base[752:]; raw[q][:, TX + 772:TX + 784] = base[:, TX + 772:TX + 784]; raw[q][:, TX - 2:TX + 4] = base[:, TX - 2:TX + 4]
        keyed = {}
        for q, a in raw.items():
            try: keyed[q] = ff_key(a)                                           # хромакей FFmpeg
            except Exception as ex:
                print("  хромакей FFmpeg не сработал, запасной способ:", str(ex)[:80]); fg, al, _s = unmix_key(a); keyed[q] = (fg, al)
        # мозг и купол не мерцают: верх головы во всех кадрах берём из базового кадра (кадры совпадают пиксель в пиксель)
        y_d = int({"A": 250, "B": 198, "D": 312}.get(S, 0)*base.shape[0]/768) or dome_line(*keyed[0])   # низ купола, замерено по кадрам ведущего
        if y_d:
            yy_ = np.arange(base.shape[0])[:, None]; m_ = np.clip((y_d - 6 - yy_)/8, 0, 1)
            f0_, a0_ = keyed[0]
            for q in keyed:
                if q == 0: continue
                fq, aq = keyed[q]; keyed[q] = (fq*(1 - m_[..., None]) + f0_*m_[..., None], aq*(1 - m_) + a0_*m_)
            print(f"  ракурс {S}: купол с мозгом закреплён (до строки {y_d})", flush=True)
        m = np.zeros(base.shape[:2], bool)
        for q in keyed: m |= keyed[q][1] > 0.05
        ys, xs = np.where(m); y0, y1, x0, x1 = max(ys.min() - 6, 0), ys.max() + 6, max(xs.min() - 6, 0), xs.max() + 6
        HBOX[S] = (y0, y1, x0, x1); HOSTF[S] = {q: (fg[y0:y1, x0:x1], al[y0:y1, x0:x1]) for q, (fg, al) in keyed.items()}
    # ---- проверка лиц нейросетью: кадры с кривыми глазами/лицом не используем ----
    qa_dir = os.path.join(WORK, "_qa_host"); os.makedirs(qa_dir, exist_ok=True); items = []
    for S, d_ in HOSTF.items():
        for q, (fg, al) in d_.items():
            if q == 4: continue                                                 # моргание — глаза закрыты специально
            im_ = fg*al[..., None] + np.array([128, 128, 128], np.float32)*(1 - al[..., None])
            pth = os.path.join(qa_dir, f"{S}{q}.jpg"); Image.fromarray(im_.astype(np.uint8)).save(pth)
            items.append(dict(key=f"{S}{q}", image=pth, kind="yesno", q="This is a blocky voxel cartoon character, so a simple pixel style is normal. "
                              "Is there an obvious defect in the eyes, such as crossed eyes or the two eyes looking in clearly different directions? Answer YES or NO."))
    res = vlm(items, "лица ведущего")
    if res:
        bad = {k_ for k_, v_ in res.items() if str(v_).upper().startswith("YES")}
        if len(bad) > 0.35*len(res): print("Проверка лиц: модель забраковала слишком много (", len(bad), ") — ей не доверяю, оставляю все кадры", flush=True)
        else: BAN |= bad; print("Проверка лиц: убраны кадры", sorted(BAN) if BAN else "— все нормальные", flush=True)
    print("Ведущий:", "ракурсы " + "".join(HOSTF))
else: print("!!! Нет датасета с кадрами ведущего (A0.png…) — видео будет без ведущего")
FACES = [1] if HOSTF else []
HC = {}
def ok_q(S, q): return q in HOSTF.get(S, {}) and f"{S}{q}" not in BAN
def mouth_code(lv, f, S="A"):
    if lv < 0.12: return 0
    seq = (1, 5, 2, 3, 2, 6) if lv > 0.55 else (1, 5, 1, 2)
    for k_ in range(len(seq)):
        q = seq[(f//5 + k_) % len(seq)]
        if ok_q(S, q): return q
    return 1 if ok_q(S, 1) else 0
def host_img(S, mood, mc, height, mir=False):
    q = mc if mc else mood                                                      # цельный кадр: либо рот (говорит), либо эмоция (молчит)
    if not ok_q(S, q): q = 0
    key_ = (S, q, int(height), mir)
    if key_ in HC: return HC[key_]
    fg, a = HOSTF[S][q]
    im = Image.fromarray(np.dstack([fg.astype(np.uint8), (np.clip(a, 0, 1)*255).astype(np.uint8)]), "RGBA")
    sc_ = height/im.height; im = im.resize((max(4, int(im.width*sc_)), int(height)), Image.LANCZOS)
    if mir: im = im.transpose(Image.FLIP_LEFT_RIGHT)
    if len(HC) > 300: HC.clear()
    HC[key_] = im; return im
def contact_shadow(w_):
    sh = Image.new("RGBA", (int(w_*1.4), int(w_*0.35)), (0, 0, 0, 0)); d_ = ImageDraw.Draw(sh)
    d_.ellipse([0, 0, sh.width - 1, sh.height - 1], fill=(0, 0, 0, 110)); return sh.filter(ImageFilter.GaussianBlur(max(2, int(w_*0.06))))
import cv2
def stabilize(frames, mouth_qs=(1,2,3,4,5,6)):
    """Тело и голова — всегда из кадра 0; из остальных кадров берётся только рот (выровненный, с мягкой маской). Без мерцания теней и обводки."""
    f0, a0 = frames[0]; g0 = cv2.cvtColor(f0.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    al = {}; diffs = []
    for q in mouth_qs:
        if q not in frames or frames[q][0].shape != f0.shape: continue
        g = cv2.cvtColor(frames[q][0].astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
        (dx, dy), _ = cv2.phaseCorrelate(g0, g); M = np.float32([[1, 0, -dx], [0, 1, -dy]])
        fq = cv2.warpAffine(frames[q][0].astype(np.float32), M, (f0.shape[1], f0.shape[0]), borderMode=cv2.BORDER_REPLICATE)
        al[q] = fq; diffs.append(np.abs(cv2.cvtColor(fq.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32) - g0) * (a0 > 0.5))
    if len(diffs) < 2: return frames, None
    med = cv2.GaussianBlur(np.median(np.stack(diffs), 0), (0, 0), max(3, f0.shape[1]*0.012))
    cy, cx = np.unravel_index(np.argmax(med), med.shape); thr = med[cy, cx]*0.35
    ys, xs = np.where(med > thr); keep = (np.abs(ys - cy) < f0.shape[0]*0.12) & (np.abs(xs - cx) < f0.shape[1]*0.2)
    ys, xs = ys[keep], xs[keep]; ry = max(10, (ys.max() - ys.min())*1.1); rx = max(14, (xs.max() - xs.min())*1.35); cx = int(xs.mean())   # весь рот, а не половина
    yy, xx = np.mgrid[:f0.shape[0], :f0.shape[1]]; d = ((yy - cy)/ry)**2 + ((xx - cx)/rx)**2
    m = np.clip((1.25 - d)/0.5, 0, 1)[..., None]
    out = dict(frames)
    for q, fq in al.items(): out[q] = (f0*(1 - m) + fq*m, a0)
    for q in list(out):
        if q not in al and q != 0: out[q] = (f0, a0)                   # эмоции/прочие кадры → базовый кадр (не мерцает)
    return out, (cy, cx, ry, rx)
for _S in list(HOSTF):
    HOSTF[_S], _mb = stabilize(HOSTF[_S]); print(f"Ведущий {_S}: рот вставляется в один кадр (без мерцания)", _mb, flush=True)
# ---------- 6. звук и липсинк ----------
NARR = NARR_NEW
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", NARR, "-t", str(SECONDS), "-ac", "1", "-ar", "48000", os.path.join(WORK, "_a.wav")], check=True)
sr, y = wavfile.read(os.path.join(WORK, "_a.wav")); y = y.astype(np.float32)/32768
NF = int(len(y)/sr*FPS); spf = sr//FPS
rms = np.array([np.sqrt(np.mean(y[i*spf:(i+1)*spf]**2)+1e-12) for i in range(NF)])
lvl = np.convolve(np.clip(rms/(np.percentile(rms, 95)+1e-9), 0, 1), np.ones(max(3, FPS//8))/max(3, FPS//8), "same")
talk = ndimage.median_filter(np.where(lvl < 0.08, 0.0, np.clip(lvl*1.25, 0, 1)), max(3, FPS//8))
rng = random.Random(3); blink = set(); tb = 1.5
while tb < SECONDS: blink.update(range(int(tb*FPS), int(tb*FPS)+max(3, int(0.12*FPS)))); tb += rng.uniform(4.0, 7.0)
def whoosh(dur=0.3):
    n = int(sr*dur); nz = np.random.default_rng(1).normal(0, 1, n); nz -= np.convolve(nz, np.ones(40)/40, "same")
    return (nz*np.sin(np.linspace(0, np.pi, n))**2*0.06).astype(np.float32)
mix = y.copy()
def _addsfx(t_, w_):
    i_ = int(t_*sr); j_ = min(len(mix), i_ + len(w_))
    if 0 <= i_ < j_: mix[i_:j_] += w_[:j_ - i_]
_pop = (np.sin(2*np.pi*np.linspace(0, 0.12, int(sr*0.12))*np.linspace(180, 60, int(sr*0.12)))*np.exp(-np.linspace(0, 6, int(sr*0.12)))*0.09).astype(np.float32)
for k_, s_ in enumerate(SH):
    kd_ = PLAN[k_][4][0] if k_ < len(PLAN) else ""; d_ = DUR[k_] if k_ < len(DUR) else 0.0; st_ = float(s_["start"])
    if kd_ in ("b3d", "real") and d_ > 4.5:
        _addsfx(st_ + d_*0.5 - 0.1, whoosh(0.25)*0.4) if d_ > 7.0 else None   # один мягкий «вжух» на одно движение
    elif kd_ not in ("b3d", "real"): _addsfx(st_ + 0.05, _pop)
for s in SH[1:]:
    if not s.get("par_start", True): continue
    i = int((float(s["start"])-0.12)*sr); w = whoosh(); j = min(len(mix), i+len(w))
    if 0 <= i: mix[i:j] += w[:j-i]
# ---- фоновая музыка: свои треки из Input (с "music" в имени) или тихий эмбиент, сгенерированный кодом ----
def ambient(n, sr_):
    tt = np.arange(n)/sr_; out = np.zeros(n, np.float32)
    chords = [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63], [196.0, 246.94, 293.66], [164.81, 207.65, 246.94]]   # Am F G E
    L = 8.0
    for k in range(int(n/sr_/L) + 1):
        a0, a1 = int(k*L*sr_), min(n, int((k + 1)*L*sr_ + sr_*2))
        if a0 >= n: break
        seg = tt[a0:a1] - k*L; env = np.minimum(1, seg/2.0)*np.minimum(1, np.maximum(0, (L + 2 - seg)/2.0))
        for fq in chords[k % 4]:
            out[a0:a1] += (0.6*np.sin(2*np.pi*fq*seg) + 0.25*np.sin(2*np.pi*fq*2.003*seg) + 0.15*np.sin(2*np.pi*fq*0.5*seg))*env/3
    out = np.convolve(out, np.ones(30)/30, "same")
    return out/(np.abs(out).max() + 1e-9)
mus_files = [f for f in files("*.mp3", "*.wav", "*.m4a", "*.ogg") if "music" in os.path.basename(f).lower() and not os.path.basename(f).startswith("music_")]
_mj = os.path.join(WORK, "moods.json")
if os.path.exists(_mj):                                                   # автомузыка: своя петля под настроение каждой части выпуска
    MOODS_ = json.load(open(_mj)); _tr = {}
    for md in set(MOODS_):
        f_ = os.path.join(WORK, f"music_{md}.wav"); tmpm = os.path.join(WORK, f"_mm_{md}.wav")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f_, "-ac", "1", "-ar", str(sr), tmpm], check=True)
        r_, m_ = wavfile.read(tmpm); _tr[md] = m_.astype(np.float32)/(32768 if m_.dtype == np.int16 else 1.0)
    bounds = [0] + [int(float(SH[k + 1]["start"])*sr) for k in sorted(SEC_END) if k + 1 < len(SH)] + [len(mix)]
    mus = np.zeros(len(mix), np.float32); xf = int(sr*2.0)
    for k_ in range(len(bounds) - 1):
        md = MOODS_[min(k_, len(MOODS_) - 1)]; tr_ = _tr[md]; a0, a1 = max(0, bounds[k_] - xf), min(len(mix), bounds[k_ + 1] + xf)
        n_ = a1 - a0; L_ = len(tr_) - xf; seg = np.zeros(n_, np.float32); pos = 0
        while pos < n_:                                                   # петля со склейкой через плавный переход — без щелчков
            piece = tr_[:min(len(tr_), n_ - pos)].copy()
            if pos > 0: k2 = min(xf, len(piece)); piece[:k2] *= np.linspace(0, 1, k2); seg[pos:pos + k2] *= np.linspace(1, 0, k2)
            seg[pos:pos + len(piece)] += piece; pos += L_
        env = np.ones(n_, np.float32); env[:min(xf, n_)] = np.linspace(0, 1, min(xf, n_)); env[-min(xf, n_):] *= np.linspace(1, 0, min(xf, n_))
        mus[a0:a1] += seg*env
    print("Музыка по частям:", MOODS_, flush=True)
elif mus_files:
    parts_ = []
    for k in range(20):
        mf = mus_files[k % len(mus_files)]; tmpm = os.path.join(WORK, f"_m{k}.wav")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mf, "-ac", "1", "-ar", str(sr), tmpm], check=True)
        r_, m_ = wavfile.read(tmpm); m_ = m_.astype(np.float32)/(32768 if m_.dtype == np.int16 else 1.0)
        fade = int(sr*2); m_[:fade] *= np.linspace(0, 1, fade); m_[-fade:] *= np.linspace(1, 0, fade)
        parts_.append(m_)
        if sum(len(p) for p in parts_) > len(mix): break
    mus = np.concatenate(parts_)[:len(mix)]; print("Музыка:", ", ".join(os.path.basename(m) for m in mus_files))
else:
    mus = ambient(len(mix), sr); print("Музыка: свой эмбиент-фон (свои треки можно положить в Input с 'music' в имени)")
mus = mus/(np.sqrt(np.mean(mus**2)) + 1e-9)*(10**(MUSIC_DB/20))
kw = int(sr*0.3); cs = np.cumsum(np.concatenate([[0.0], np.abs(y)])); voice_env = (cs[kw:] - cs[:-kw])/kw
voice_env = np.concatenate([voice_env, np.full(len(y) - len(voice_env), voice_env[-1] if len(voice_env) else 0)])[:len(y)]
voice_env = np.clip(voice_env/(np.percentile(voice_env, 90) + 1e-9), 0, 1)
mus *= (1 - 0.45*voice_env)                                   # музыка тише, когда говорит голос
mus[-int(sr*3):] *= np.linspace(1, 0, int(sr*3))
mix = mix + mus[:len(mix)]
mix /= max(1.0, np.abs(mix).max()/0.98)
wavfile.write(os.path.join(WORK, "_mix.wav"), sr, (mix*32767).astype(np.int16))

# ---------- 7. сборка: сцены + герой + звук ----------
W, H = (1080, 1920) if VERT else (1920, 1080); SCL = 1080/720          # 1080p
class Reader:
    def __init__(self, path):
        self.p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", path, "-vf", f"fps={FPS},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE) if path else None
        self.last = Image.new("RGB", (W, H), (0, 0, 0)); self.n = 0
    def get(self, i):
        while self.p and self.n <= i:
            b = self.p.stdout.read(W*H*3)
            if len(b) < W*H*3: break
            self.last = Image.frombytes("RGB", (W, H), b); self.n += 1
        return self.last
OUTV = os.path.join(WORK, f"episode{EP}_full.mp4" if FULL_RUN else f"episode{EP}_test.mp4")   # проба не затирает полное видео
if VERT:
    OUTV = os.path.join(WORK, f"_vert_{VERT['name']}.mp4")
    wavfile.write(os.path.join(WORK, "_silence.wav"), 24000, np.zeros(int(24000*(VT1 - VT0 + 30)), np.int16))
proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                         "-i", os.path.join(WORK, "_mix.wav" if not VERT else "_silence.wav"), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                         "-c:a", "aac", "-b:a", "192k", "-shortest", OUTV], stdin=subprocess.PIPE)
cur, rd = -1, None; CAPS = {}; prev_fr = None; last_bg = None
if VERT:                                                     # ---- шортс: надпись-крючок, концовка, тишина-заглушка для видео ----
    from PIL import ImageFont
    def _font(size):
        try: f_ = ImageFont.truetype(os.path.join(WORK, "Montserrat.ttf"), size); f_.set_variation_by_axes([850])
        except Exception: f_ = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)
        return f_
    def text_img(lines, y, size, colors=("#FFFFFF",), box=None, maxw=980, stroke=9):
        im_ = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d_ = ImageDraw.Draw(im_)
        for k_, line in enumerate(lines):
            sz = size
            while sz > 30 and d_.textbbox((0, 0), line, font=_font(sz), stroke_width=stroke)[2] > maxw: sz -= 4
            f_ = _font(sz); bb = d_.textbbox((0, 0), line, font=f_, stroke_width=stroke); x_ = (W - bb[2])//2
            if box: d_.rounded_rectangle([x_ - 36, y - 16, x_ + bb[2] + 36, y + bb[3] + 22], radius=26, fill=box)
            d_.text((x_, y), line, font=f_, fill=colors[min(k_, len(colors) - 1)], stroke_width=0 if box else stroke, stroke_fill="#000000")
            y += bb[3] + (44 if box else 16)
        return im_
    HOOK_IM = text_img(VERT["hook"], 150, 96, ("#FFFFFF", "#F2C14E"))
    END_IM = text_img(VERT["end_lines"], int(H*0.20), 92, ("#FFFFFF", "#F2C14E"))
    END_IM.alpha_composite(text_img(["FULL VIDEO ↓"], int(H*0.44), 62, ("#0F1729",), box="#F2C14E"))
starts = [float(s["start"]) for s in SH]
_rb = np.random.default_rng(7)
_bw = W + 120
_yy, _xx = np.mgrid[0:H, 0:_bw].astype(np.float32)
_rr = np.clip(np.sqrt(((_xx - _bw*0.46)/(_bw*0.75))**2 + ((_yy - H*0.42)/(H*0.75*_bw/H))**2*(_bw/H)**2*0.32), 0, 1)[..., None]
BOARD = np.array([15, 26, 46], np.float32)*(1 - _rr) + np.array([10, 18, 34], np.float32)*_rr                     # фон первых выпусков: ровный тёмно-синий
del _yy, _xx, _rr                                                                                                  # без текстуры бумаги
BOARD = np.clip(BOARD, 0, 255).astype(np.uint8)
CHALKN = np.clip(0.8 + 0.2*ndimage.gaussian_filter(_rb.random((H, W)), 0.7)*1.6, 0.72, 1.0).astype(np.float32)   # «меловая» неровность линий
def chalk(img, j, dt, D_):
    """графику (нарисована на чёрном) кладём мелом на доску; плоскость графики медленно поворачивается в 3D, доска сдвигается параллаксом"""
    a = np.asarray(img, np.float32)
    al = np.clip(a.max(2)/255*1.3, 0, 1)
    col = np.clip(a/np.maximum(al, 1e-3)[..., None]*0.97 + 6, 0, 255)
    u = min(1.0, dt/max(0.5, D_)); dirn = 1 if j % 2 else -1
    ang = 0.0; tilt = 0.0; z_ = 1.0                                                              # графика ровно, без поворотов
    fcam = 2.4*W; pts = []
    for (x, y) in ((-W/2, -H/2), (W/2, -H/2), (W/2, H/2), (-W/2, H/2)):
        x, y = x*z_, y*z_
        x1, z1 = x*math.cos(ang), -x*math.sin(ang)
        y1, z2 = y*math.cos(tilt) - z1*math.sin(tilt), y*math.sin(tilt) + z1*math.cos(tilt)
        pts.append([W/2 + fcam*x1/(fcam + z2), H/2 + fcam*y1/(fcam + z2)])
    if cv2 is not None:
        M = cv2.getPerspectiveTransform(np.float32([[0, 0], [W, 0], [W, H], [0, H]]), np.float32(pts))
        lay = cv2.warpPerspective(np.dstack([col, al*255]).astype(np.uint8), M, (W, H), flags=cv2.INTER_LINEAR, borderValue=0).astype(np.float32)
        col, al = lay[..., :3], lay[..., 3]/255
    sx = 60
    bg = BOARD[:, sx:sx + W].astype(np.float32)
    out = bg*(1 - al[..., None]) + col*al[..., None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")
VCUT = lambda j: PLAN[j][4][0] in ("b3d", "real") if j < len(PLAN) else False
def cam(img, j, dt, D_):
    """медленный наезд/отъезд/сдвиг камеры (субпиксельно — без дрожания) или резкий наезд на короткой фразе"""
    kind, amp = CAM[j] if j < len(CAM) else ("in", 0.03)
    if D_ > 7.0 and VCUT(j):                                                  # максимум ОДНО движение за кадр, в середине: наезд или плавный сдвиг-слайд
        mid = D_*0.5; e_ = min(1.0, max(0.0, (dt - mid)/0.45)); e_ = e_*e_*(3 - 2*e_)
        mode = j % 3; us = max(0.0, dt - mid)/max(0.5, D_ - mid)
        if mode == 0: z_, fx = 1.0 + 0.18*e_, 0.0                            # наезд
        else: z_, fx = 1.0 + 0.12*e_, (1 if mode == 1 else -1)*(0.9*us - 0.45)*e_   # слайд слева направо / справа налево
        if z_ <= 1.001: return img
        cw, ch = W/z_, H/z_; x0, y0 = (W - cw)/2*(1 + fx), (H - ch)/2
        return img.transform((W, H), Image.AFFINE, (1/z_, 0, x0, 0, 1/z_, y0), resample=Image.BILINEAR)
    u = min(1.0, dt/max(0.5, D_))
    if kind == "punch": z_ = 1 + amp*(1 - (1 - min(1.0, dt/0.35))**3)
    elif kind.startswith("in"): z_ = 1 + amp*u
    else: z_ = 1 + amp*(1 - u)
    if z_ < 1.001: return img
    cw, ch = W/z_, H/z_; dx = 0.0
    if kind == "in_r": dx = (W - cw)/2*(u - 0.5)
    elif kind == "out_l": dx = -(W - cw)/2*(u - 0.5)
    x0, y0 = (W - cw)/2 + dx, (H - ch)/2
    return img.transform((W, H), Image.AFFINE, (1/z_, 0, x0, 0, 1/z_, y0), resample=Image.BILINEAR)
TD = {"cut": 0.0, "quick": 0.1, "dissolve": 0.25, "push": 0.38, "push_up": 0.38, "zoom": 0.35, "glitch": 0.42}
def glitch_tr(a_, b_, u, seed):
    """глитч между днями: картинка рвётся полосами, цвета разъезжаются, сканлайны"""
    rng = np.random.default_rng(seed*97 + int(u*24)); k = math.sin(math.pi*u)
    src = np.asarray((a_ if u < 0.5 else b_).convert("RGB")); out = src.copy()
    for _ in range(int(5 + 12*k)):
        y0 = int(rng.integers(0, H - 20)); hg = int(rng.integers(6, 80)); dx = int(rng.choice([-1, 1])*rng.integers(20, 180)*k)
        out[y0:y0 + hg] = np.roll(src[y0:y0 + hg], dx, axis=1)
    sh_ = int(16*k)
    if sh_: out[..., 0] = np.roll(out[..., 0], sh_, axis=1); out[..., 2] = np.roll(out[..., 2], -sh_, axis=1)
    out[::3] = (out[::3]*(1 - 0.35*k)).astype(np.uint8)
    return Image.fromarray(out).convert("RGBA")
from PIL import ImageFont as _IF
def _hudfont(sz):
    try: return _IF.truetype(HUDF, sz)
    except Exception:
        try: f_ = _IF.truetype(os.path.join(WORK, "Montserrat.ttf"), sz); f_.set_variation_by_axes([850]); return f_
        except Exception: return _IF.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", sz)
HUD_F1, HUD_F2 = _hudfont(int(30*SCL)), _hudfont(int(19*SCL)); HUDC = {}
def hud_img(v, glow, alpha):
    """шкала «НЕ СПИТ»: всегда в левом верхнем углу. 168 часов = 7 делений по суткам; число часов и день — из сценария"""
    key_ = (round(v, 1), round(glow, 2), round(alpha, 2))
    if key_ in HUDC: return HUDC[key_]
    from PIL import ImageDraw, ImageFilter
    s_ = SCL; bh = int(24*s_); pad = int(16*s_)
    HC = globals().get("HUD_CFG") or {}
    VMAX, NSEG = HC.get("max", 168), HC.get("seg", 7); per = VMAX/NSEG
    day = min(NSEG, int(v // per) + 1); hrs = int(round(v))
    t1, dt_ = HC.get("left", "AWAKE {v} H").format(v=hrs, seg=day), HC.get("right", "DAY {seg}").format(v=hrs, seg=day)
    _d0 = ImageDraw.Draw(Image.new("RGBA", (8, 8))); w1 = _d0.textbbox((0, 0), HC.get("left", "AWAKE {v} H").format(v=888, seg=8), font=HUD_F1)[2]; w2 = _d0.textbbox((0, 0), dt_ + "8", font=HUD_F1)[2]
    bw = max(int(330*s_), w1 + w2 + int(30*s_))                               # коробка подстраивается под ширину шрифта
    im = Image.new("RGBA", (bw + 2*pad, int(104*s_)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=int(16*s_), fill=(10, 16, 18, 175))
    d.text((pad, int(10*s_)), t1, font=HUD_F1, fill=(241, 230, 207, 255))
    tw = d.textbbox((0, 0), dt_, font=HUD_F1)[2]
    d.text((im.width - pad - tw, int(10*s_)), dt_, font=HUD_F1, fill=(242, 193, 78, 255))
    x0, y0 = pad, int(56*s_)
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=bh//2, fill=(40, 46, 48, 255))
    u = max(0.0, min(1.0, v/VMAX)); c0, c1 = np.array(HC.get("c0", (63, 182, 176))), np.array(HC.get("c1", (232, 74, 58)))
    col = tuple(int(x) for x in (c0 + (c1 - c0)*min(1.0, v/(VMAX*0.9)))) + (255,)
    if u > 0.004: d.rounded_rectangle([x0, y0, x0 + max(bh, int(bw*u)), y0 + bh], radius=bh//2, fill=col)
    for k_ in range(1, NSEG):
        xx = x0 + int(bw*k_/NSEG); d.line([xx, y0 + 2, xx, y0 + bh - 2], fill=(10, 16, 18, 255), width=max(2, int(3*s_)))
    for k_ in range(NSEG):
        xx = x0 + int(bw*(k_ + 0.5)/NSEG); lb = (HC.get("ticks") or [str(i + 1) for i in range(NSEG)])[k_]; tw = d.textbbox((0, 0), lb, font=HUD_F2)[2]
        d.text((xx - tw//2, y0 + bh + int(1*s_)), lb, font=HUD_F2, fill=(242, 193, 78, 255) if k_ + 1 == day else (150, 150, 140, 255))
    if glow > 0.01:                                                          # вспышка при переходе на новые часы
        g = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(g).rounded_rectangle([x0 - 6, y0 - 6, x0 + max(bh, int(bw*u)) + 6, y0 + bh + 6], radius=bh, fill=col[:3] + (int(200*glow),))
        g = g.filter(ImageFilter.GaussianBlur(8*s_)); g.alpha_composite(im); im = g
    if alpha < 1: im.putalpha(im.getchannel("A").point(lambda p: int(p*alpha)))
    if len(HUDC) > 400: HUDC.clear()
    HUDC[key_] = im; return im
def hud_state(j, dt):
    hv = HUDH[j] if j < len(HUDH) else -1; pv = HUDH[j - 1] if 0 < j <= len(HUDH) else hv
    if hv < 0:
        if pv < 0: return None
        a_ = max(0.0, 1 - dt/0.8); return (pv, 0.0, a_) if a_ > 0 else None
    if pv < 0: pv = hv
    if hv == pv: return (hv, 0.0, 1.0)
    u = min(1.0, max(0.0, (dt - 0.15)/1.3)); e = u*u*(3 - 2*u)
    return (pv + (hv - pv)*e, math.sin(math.pi*min(1.0, dt/1.6)), 1.0)
SPOTXY = {"L": (0.29, 0.54), "R": (0.71, 0.54), "CL": (0.13, 0.80), "CR": (0.87, 0.80), "B": (0.5, 0.84)}
HOSTXY = {"L": (0.2, 0.975), "R": (0.8, 0.975), "CL": (0.1, 0.985), "CR": (0.9, 0.985), "B": (0.5, 0.985)}   # точка ног ведущего
if VERT: HOSTXY["CR"] = (0.79, 0.985)
if VERT:                                                              # шортс: ведущий небольшой и только на графике (внизу) и на стоке (в углу), на силуэтах его нет
    for j_ in range(len(SH)):
        k_ = PLAN[j_][4][0] if j_ < len(PLAN) else "big"
        if k_ == "b3d": SPOT[j_] = None
        elif j_ in REAL and j_ in REAL_SRC: SPOT[j_], HSIZE[j_] = "CR", 0.30
        else: SPOT[j_], HSIZE[j_] = "B", 0.36
for f in (range(int(VT0*FPS), int(VT1*FPS)) if VERT else range(NF)):
    t = f/FPS
    j = max(k for k in range(len(SH)) if starts[k] <= t + 1e-6)
    if j != cur:
        prev_fr = last_bg
        cur, rd, t0 = j, Reader(CLIPS[j] if j < len(CLIPS) else None), starts[j]
    dt = t - t0; D = (starts[j+1] - t0) if j + 1 < len(starts) else 3.0
    _src = rd.get(int(dt*FPS))
    fr = chalk(_src, j, dt, D) if j in GFX else cam(_src.convert("RGBA"), j, dt, D)
    tr_ = TRANS[j] if j < len(TRANS) else "dissolve"; td = TD.get(tr_, 0.25)
    if prev_fr is not None and dt < td:                                  # разные переходы: растворение, сдвиг, сдвиг вверх, наезд
        u = dt/td; e = 1 - (1 - u)**3
        if tr_ == "glitch": fr = glitch_tr(prev_fr, fr, u, j)
        elif tr_ in ("quick", "dissolve"): fr = Image.blend(prev_fr, fr, u)
        elif tr_ == "push":
            cv = Image.new("RGBA", (W, H)); cv.paste(prev_fr, (int(-e*W), 0)); cv.paste(fr, (int(W*(1 - e)), 0)); fr = cv
        elif tr_ == "push_up":
            cv = Image.new("RGBA", (W, H)); cv.paste(prev_fr, (0, int(-e*H))); cv.paste(fr, (0, int(H*(1 - e)))); fr = cv
        elif tr_ == "zoom":
            zz = 1 + 0.35*e; cw_, ch_ = W/zz, H/zz
            pz = prev_fr.transform((W, H), Image.AFFINE, (1/zz, 0, (W - cw_)/2, 0, 1/zz, (H - ch_)/2), resample=Image.BILINEAR)
            fr = Image.blend(pz, fr, e)
    last_bg = fr
    fr = fr.copy()
    sp = SPOT[j] if j < len(SPOT) else None
    if j in REAL and j in REAL_SRC and REAL[j][1] and dt > 0.3:
        cap = CAPS.get(j)
        if cap is None:
            from PIL import ImageDraw, ImageFont
            try: fnt = ImageFont.truetype(os.path.join(WORK, "Montserrat.ttf"), int(46*SCL)); fnt.set_variation_by_axes([800])
            except Exception: fnt = ImageFont.load_default()
            txt = REAL[j][1]; bb = fnt.getbbox(txt); cap = Image.new("RGBA", (bb[2]+70, bb[3]+50), (0, 0, 0, 0)); dd = ImageDraw.Draw(cap)
            dd.rectangle([0, 10, 10, bb[3]+30], fill=(63, 182, 176, 255))
            dd.text((32, 12), txt, font=fnt, fill=(0, 0, 0, 120)); dd.text((28, 8), txt, font=fnt, fill=(255, 255, 255, 255)); CAPS[j] = cap
        fr.alpha_composite(cap, (int((W - cap.width)/2), int(H*0.60)) if VERT else ((W - cap.width - int(60*SCL)) if sp == "CL" else int(60*SCL), H - int(150*SCL)))
    if sp and FACES:
        psp = SPOT[j-1] if j > 0 else None
        size = HSIZE[j]; dirn = -1 if sp in ("R", "CR") else 1
        act = str(SH[j].get("act", "idle"))
        ez = lambda u: 1 - (1 - min(1.0, max(0.0, u)))**3
        ox = oy = 0.0
        if act == "jump" and dt < 0.55: oy = -70*SCL*math.sin(math.pi*dt/0.55)
        elif act == "shake": ox = 9*SCL*math.sin(dt*50)*max(0.0, 1 - dt/0.8)
        elif act == "peek": oy = 260*SCL*(1 - ez(dt/0.5))
        elif act == "lean": ox = 26*SCL*ez(dt/0.4)*dirn
        elif act == "nod": oy = 6*SCL*abs(math.sin(dt*7))*max(0.0, 1 - dt/1.3)
        tx_, ty_ = ((0.33 if sp in ("L", "CL") else 0.67) if act == "close" else HOSTXY[sp][0])*W, HOSTXY[sp][1]*H
        if psp is None:                                                       # появление: выезжает со своей стороны
            u_ = min(1.0, dt/0.45); ent = 1 - (1 - u_)**3
            if sp in ("L", "CL"): tx_ -= (1 - ent)*W*0.45
            else: tx_ += (1 - ent)*W*0.45
        elif psp != sp:                                                       # переход на другую сторону: уходит и заходит с другой
            u_ = min(1.0, dt/0.5); e_ = u_*u_*(3 - 2*u_)
            fx_ = HOSTXY[psp][0]*W; tx_ = fx_ + (tx_ - fx_)*e_; size = HSIZE[j-1] + (size - HSIZE[j-1])*e_
        # ракурсы: A — по пояс (низ уходит за край кадра), B — в полный рост (смотрит влево, слева — зеркально), D — крупно лицо
        vk_ = PLAN[j][4][0] if j < len(PLAN) else "big"
        mood = 4 if f in blink else EMO.get(str(SH[j].get("emotion", "neutral")).lower(), 0)
        close_ = act == "close"
        if close_: S7 = "D" if ok_q("D", 1) else "A"                            # крупный план: лицо близко
        elif sp in ("CL", "CR"): S7 = "A"
        elif vk_ in TEXTY and mood == 8 and "D" in HOSTF and j % 2 == 0: S7 = "D"
        else: S7 = "A" if ("A" in HOSTF and j % 3 != 2) else ("B" if "B" in HOSTF else "A")   # чаще лицом к зрителю, иногда в 3/4
        mir = (S7 == "B" and sp in ("L", "CL"))
        if S7 == "B" and mood == 8: mood = 0                                  # у ракурса B нет кадра «удивлён»
        mood = 0; mc = mouth_code(float(talk[f]), f, S7)                     # шевелится только рот, вставленный в один кадр
        cut_ = S7 in ("A", "D")
        hh = H*(0.92 if S7 == "D" else (0.80 if cut_ else 0.80))*size*((0.96 if S7 == "D" else 1.2) if close_ else 1.0)
        im = host_img(S7, mood, mc, int(hh*(0.82 if S7 == "A" and sp == "R" else 1.0)), mir)
        bx = im.width/2; x = tx_ + ox
        if cut_:                                                              # по пояс / крупно: низ картинки = низ кадра
            by = im.height; yv = H + 2 + oy + 3*SCL*math.sin(t*2.0)
        else:                                                                 # в полный рост: стоит ногами на «полу» + мягкая тень
            by = im.height*0.985; yv = ty_ + oy + 3*SCL*math.sin(t*2.0)
            sh_ = contact_shadow(im.width*0.55); fr.alpha_composite(sh_, (int(x - sh_.width/2), int(ty_ - sh_.height*0.55)))
        fr.alpha_composite(im, (int(round(x - bx)), int(round(yv - by))))
    if not VERT:                                                      # шкала сна в левом верхнем углу — всё видео
        hs_ = hud_state(j, dt)
        if hs_: fr.alpha_composite(hud_img(*hs_), (int(40*SCL), int(34*SCL)))
    if VERT and t - VT0 < 2.4:                                        # крючок сверху в первые 2 секунды
        a_ = 1.0 if t - VT0 < 1.9 else max(0.0, 1 - (t - VT0 - 1.9)/0.5)
        hk = HOOK_IM if a_ >= 1 else Image.fromarray((np.asarray(HOOK_IM).astype(np.float32)*[1, 1, 1, a_]).astype(np.uint8), "RGBA")
        fr.alpha_composite(hk)
    if VERT: LAST_FR = fr
    proc.stdin.write(fr.convert("RGB").tobytes())
    if f % (FPS*15) == 0: print(f"сборка: {t:.0f} c")
if VERT:                                                              # концовка: кадр замирает и медленно приближается, вопрос + «полное видео»
    OD = 0.0; OW = VERT.get("outro")
    if OW and os.path.exists(OW):
        so_, ov_ = wavfile.read(OW); ov_ = ov_.astype(np.float32)/(32768.0 if ov_.dtype == np.int16 else 1.0)
        if ov_.ndim > 1: ov_ = ov_.mean(1)
        ov_ = np.interp(np.linspace(0, len(ov_) - 1, int(len(ov_)*sr/so_)), np.arange(len(ov_)), ov_).astype(np.float32); OD = len(ov_)/sr
    END = (0.35 + OD + 0.9) if OD else 2.6
    base_ = LAST_FR.convert("RGB")
    for k in range(int(END*FPS)):
        u = k/max(1, int(END*FPS) - 1); z_ = 1 + 0.05*u; cw, ch = W/z_, H/z_
        im_ = base_.transform((W, H), Image.AFFINE, (1/z_, 0, (W - cw)/2, 0, 1/z_, (H - ch)/2), resample=Image.BILINEAR)
        im_ = Image.blend(im_, Image.new("RGB", (W, H), (8, 12, 24)), 0.45*min(1.0, k/(0.3*FPS))).convert("RGBA")
        a_ = min(1.0, k/(0.35*FPS))
        im_.alpha_composite(END_IM if a_ >= 1 else Image.fromarray((np.asarray(END_IM).astype(np.float32)*[1, 1, 1, a_]).astype(np.uint8), "RGBA"))
        proc.stdin.write(im_.convert("RGB").tobytes())
proc.stdin.close(); proc.wait()
if VERT:                                                              # звук шортса: голос+музыка куска, потом та же музыка дальше + голос концовки
    a0, a1 = int(VT0*sr), int(VT1*sr); n_end = int(END*sr)
    aud = np.concatenate([mix[a0:a1], mus[a1:a1 + n_end] if a1 + n_end <= len(mus) else np.resize(mus[a0:a1], n_end)])
    aud[:int(sr*0.06)] *= np.linspace(0, 1, int(sr*0.06))
    if OD: i0 = (a1 - a0) + int(0.35*sr); aud[i0:i0 + len(ov_)] += ov_[:len(aud) - i0]
    aud[-int(sr*1.0):] *= np.linspace(1, 0, int(sr*1.0))
    aud /= max(1.0, np.abs(aud).max()/0.98)
    wavfile.write(os.path.join(WORK, "_vaud.wav"), sr, (aud*32767).astype(np.int16))
    FINAL = os.path.join(WORK, f"short_{VERT['name']}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", OUTV, "-i", os.path.join(WORK, "_vaud.wav"), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", FINAL], check=True)
    os.remove(OUTV); OUTV = FINAL
print("ГОТОВО:", OUTV)
if os.path.isdir("/content/drive/MyDrive"):
    try: import shutil as _sh2; _sh2.copy(OUTV, os.path.join("/content/drive/MyDrive/oddly_alike/john", os.path.basename(OUTV))); print("Видео сохранено на Google Диск: oddly_alike/john/" + os.path.basename(OUTV))
    except Exception as _e: print("на Диск не скопировалось:", _e)
print("Видео лежит справа в Output:", os.path.basename(OUTV))   # не вставляем видео в вывод — из-за этого Kaggle писал Failed
try:
    import csv
    with open(os.path.join(WORK, "qa_report.csv"), "w", newline="") as fh: csv.writer(fh).writerows([["что проверяли", "кадр", "ответ нейросети"]] + QA_LOG)
    print("Отчёт контроля качества: qa_report.csv")
except Exception: pass