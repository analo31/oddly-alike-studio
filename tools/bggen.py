# Кадры-иллюстрации через Cloudflare Workers AI (FLUX.2 klein 4B, бесплатно ~10 000 нейронов/день ≈ 60–90 кадров).
# Поддерживает «образцы персонажей»: картинка-эталон передаётся вместе с описанием, чтобы герой был одинаковым во всех кадрах.
import os, sys, json, time, base64, uuid, io, urllib.request, urllib.error
TOK, ACC = os.environ["CF_API_TOKEN"], os.environ["CF_ACCOUNT_ID"]
MODEL = os.environ.get("CF_MODEL", "@cf/black-forest-labs/flux-2-klein-4b")
STYLE = ("hand-painted storybook illustration, like a frame from a hand-painted 2D animated film, gouache with visible soft brush strokes, "
         "deep blue cold shadows and warm amber firelight, rich but muted palette, cinematic composition, expressive faces, "
         "ice age setting, no modern objects, no text, no letters, no symbols, no watermark")
def small(path):                                           # эталон должен быть меньше 512×512
    from PIL import Image
    im = Image.open(path).convert("RGB"); im.thumbnail((500, 500)); b = io.BytesIO(); im.save(b, "PNG"); return b.getvalue()
def run(prompt, w, h, refs=()):
    bd = uuid.uuid4().hex; parts = []
    def field(n, v): parts.append(f'--{bd}\r\nContent-Disposition: form-data; name="{n}"\r\n\r\n{v}\r\n'.encode())
    field("prompt", prompt); field("width", w); field("height", h)
    for i, r in enumerate(refs):
        parts.append(f'--{bd}\r\nContent-Disposition: form-data; name="input_image_{i}"; filename="r{i}.png"\r\nContent-Type: image/png\r\n\r\n'.encode() + small(r) + b"\r\n")
    body = b"".join(parts) + f"--{bd}--\r\n".encode()
    req = urllib.request.Request(f"https://api.cloudflare.com/client/v4/accounts/{ACC}/ai/run/{MODEL}", data=body,
                                 headers={"Authorization": "Bearer " + TOK, "Content-Type": f"multipart/form-data; boundary={bd}"})
    with urllib.request.urlopen(req, timeout=240) as r: return base64.b64decode(json.loads(r.read())["result"]["image"])
def gen(job, outdir):
    out = os.path.join(outdir, job["name"] + ".jpg")
    if os.path.exists(out): print("есть", out); return True
    refs = [os.path.join(outdir, r + ".jpg") for r in job.get("refs", [])]
    for k in range(3):
        try:
            img = run(job["prompt"] + ". " + STYLE, job.get("w", 1600), job.get("h", 896), refs)
            open(out, "wb").write(img); print("ok", out, len(img)); return True
        except urllib.error.HTTPError as e: print("err", e.code, e.read()[:300]); time.sleep(6)
        except Exception as e: print("err", e); time.sleep(6)
    return False
if __name__ == "__main__":
    jobs = json.load(open(sys.argv[1])); os.makedirs(sys.argv[2], exist_ok=True)
    for j in jobs: gen(j, sys.argv[2])
