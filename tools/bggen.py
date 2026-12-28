# Генерация фоновых иллюстраций бесплатной нейросетью (Pollinations, без ключа).
import os, sys, json, time, urllib.parse, urllib.request
STYLE = ("painterly storybook illustration, gouache and soft brush texture, cinematic wide shot, "
         "deep cold blue night shadows with warm amber firelight, muted rich palette, detailed, "
         "ice age, no people, no animals, no text, no letters, no watermark")
def gen(prompt, out, seed=7, w=1920, h=1080):
    q = urllib.parse.quote(prompt + ", " + STYLE)
    url = f"https://image.pollinations.ai/prompt/{q}?width={w}&height={h}&seed={seed}&nologo=true&model=flux"
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "oddly-alike"}), timeout=180) as r:
                open(out, "wb").write(r.read()); print("ok", out, os.path.getsize(out)); return True
        except Exception as e:
            print("retry", k, e); time.sleep(15 + 15*k)
    return False
if __name__ == "__main__":
    jobs = json.load(open(sys.argv[1])); os.makedirs(sys.argv[2], exist_ok=True)
    for name, p in jobs.items(): gen(p, os.path.join(sys.argv[2], name + ".jpg"))
