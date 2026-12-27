# Автомузыка: делит выпуск на части (как в плане), по словам части выбирает настроение и генерирует под каждое настроение 30-секундную петлю (MusicGen)
import os, re, json, subprocess, numpy as np, scipy.io.wavfile as wf, torch
EP = os.environ.get("EPISODE", "7")
src = open("studio.py" if EP == "7" else f"ep{EP}.py", encoding="utf-8").read()
raw = src[src.index("_RAW = ["):(src.index("PLAN, SEC_END, HUDH") if EP == "7" else len(src))]
import ast as _ast
def _lit(name):                                                                  # настройки музыки выпуска (если есть в epN.py)
    for nd in _ast.parse(src).body:
        if isinstance(nd, _ast.Assign) and getattr(nd.targets[0], "id", "") == name: return _ast.literal_eval(nd.value)
secs, cur = [], []
for ln in raw.splitlines():
    t = ln.strip()
    if t.startswith('"---"'): secs.append(" ".join(cur)); cur = []
    elif t.startswith('("'): cur.append(re.match(r'\("(.*?)", "', t.replace('\\"', "'")).group(1) if re.match(r'\("(.*?)", "', t) else t)
if cur: secs.append(" ".join(cur))
KW = {"eerie": r"hallucin|breath|crawl|flame|fire|undertaker|spider|psychosis|paranoi|reflection|real\b|wallpaper|mice|ghost|dark",
      "sad": r"sick|hospital|died|dying|miss|alone|cry|lost|stares|snaps|hangs up|insurance|short\b|tears",
      "hope": r"wakes|keep what|learn|tonight|night shift|drawing|feedback|smile|hug|arms",
      "tense": r"crash|alarm|drunk|danger|seconds|highway|scream|bet|hours|late|red light|risk"}
KW = (_lit("MUSIC_KW") if EP != "7" else None) or KW
def mood(t):
    t = t.lower(); sc = {k: len(re.findall(v, t)) for k, v in KW.items()}; m = max(sc, key=sc.get)
    return m if sc[m] > 0 else "tense"
MOODS = [mood(t) for t in secs]
if MOODS and MOODS[0] == "hope": MOODS[0] = "tense"                            # начало — интрига, а не развязка
if len(MOODS) > 1: MOODS[-1] = "hope" if mood(secs[-1]) != "sad" else "sad"       # финал канала — тёплый
PROMPT = {"tense": "tense documentary underscore, steady ticking clock tick-tock percussion, low pulsing synth bass, suspense, 90 bpm",
          "sad": "slow emotional solo piano, melancholic, soft strings, cinematic, intimate",
          "eerie": "dark eerie ambient drone, unsettling, hallucination, reversed textures, mysterious",
          "hope": "warm hopeful piano and strings, gentle resolution, uplifting, cinematic ending"}
PROMPT = (_lit("MUSIC_PROMPT") if EP != "7" else None) or PROMPT
print("Части и настроение:", list(zip(range(len(MOODS)), MOODS)), flush=True)
from transformers import AutoProcessor, MusicgenForConditionalGeneration
torch.set_num_threads(os.cpu_count())
pr = AutoProcessor.from_pretrained("facebook/musicgen-small"); m = MusicgenForConditionalGeneration.from_pretrained("facebook/musicgen-small")
sr = m.config.audio_encoder.sampling_rate; os.makedirs("music_out", exist_ok=True)
for md in sorted(set(MOODS)):
    x = pr(text=[PROMPT[md]], padding=True, return_tensors="pt")
    with torch.no_grad(): a = m.generate(**x, max_new_tokens=1500, do_sample=True, guidance_scale=3.0)[0, 0].numpy()
    a = a/(np.abs(a).max() + 1e-9)*0.9; wf.write(f"music_out/music_{md}.wav", sr, (a*32767).astype(np.int16)); print("ok", md, len(a)/sr, flush=True)
json.dump(MOODS, open("music_out/moods.json", "w"))
