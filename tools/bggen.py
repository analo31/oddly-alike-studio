# Иллюстрации кадров через Cloudflare Workers AI (бесплатно 10 000 нейронов в день). Токен — из секрета CF_API_TOKEN.
import os, sys, json, time, base64, urllib.request
TOK = os.environ["CF_API_TOKEN"]
def api(path, data=None):
    req = urllib.request.Request("https://api.cloudflare.com/client/v4" + path, headers={"Authorization": "Bearer " + TOK, "Content-Type": "application/json"},
                                 data=json.dumps(data).encode() if data is not None else None)
    with urllib.request.urlopen(req, timeout=240) as r: return json.loads(r.read())
ACC = os.environ.get("CF_ACCOUNT_ID") or api("/accounts")["result"][0]["id"]
STYLE = ("hand-painted storybook illustration, like a frame from a hand-painted 2D animated film, gouache with visible soft brush strokes, "
         "deep blue cold shadows and warm amber firelight, rich but muted palette, cinematic composition, expressive, no text, no letters, no watermark")
def gen(prompt, out, seed=7, model="@cf/black-forest-labs/flux-1-schnell", w=1344, h=768):
    body = {"prompt": prompt + ". " + STYLE, "seed": seed, "steps": 8 if "schnell" in model else 25}
    if "schnell" not in model: body.update(width=w, height=h)
    for k in range(3):
        try:
            r = api(f"/accounts/{ACC}/ai/run/{model}", body); img = r["result"]["image"]
            open(out, "wb").write(base64.b64decode(img)); print("ok", out, model, os.path.getsize(out)); return True
        except urllib.error.HTTPError as e: print("err", model, e.code, e.read()[:300]); time.sleep(5)
        except Exception as e: print("err", model, e); time.sleep(5)
    return False
if __name__ == "__main__":
    jobs = json.load(open(sys.argv[1])); os.makedirs(sys.argv[2], exist_ok=True)
    models = (os.environ.get("MODELS") or "@cf/black-forest-labs/flux-1-schnell").split(",")
    for name, p in jobs.items():
        for m in models: gen(p, os.path.join(sys.argv[2], f"{name}__{m.split('/')[-1]}.jpg"), model=m)
