# 4 пробных варианта фоновой музыки по 10 секунд (MusicGen) — чтобы выбрать настроение
import os, subprocess, numpy as np, scipy.io.wavfile as wf, torch
from transformers import AutoProcessor, MusicgenForConditionalGeneration
torch.set_num_threads(os.cpu_count())
P = {"1_tense": "tense documentary underscore, ticking clock, low pulsing synth bass, suspense, no drums",
     "2_sad": "slow emotional solo piano, melancholic, soft strings, cinematic, intimate",
     "3_eerie": "dark eerie ambient drone, unsettling, hallucination, reversed textures, mysterious",
     "4_hope": "warm hopeful piano and strings, gentle resolution, uplifting, cinematic ending"}
pr = AutoProcessor.from_pretrained("facebook/musicgen-small"); m = MusicgenForConditionalGeneration.from_pretrained("facebook/musicgen-small")
os.makedirs("music", exist_ok=True); sr = m.config.audio_encoder.sampling_rate
for name, text in P.items():
    x = pr(text=[text], padding=True, return_tensors="pt")
    with torch.no_grad(): a = m.generate(**x, max_new_tokens=512, do_sample=True, guidance_scale=3.0)[0, 0].numpy()
    a = a/(np.abs(a).max() + 1e-9)*0.9; wf.write("/tmp/m.wav", sr, (a*32767).astype(np.int16))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "/tmp/m.wav", "-b:a", "160k", f"music/{name}.mp3"], check=True); print("ok", name, flush=True)
