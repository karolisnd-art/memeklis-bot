"""memeklis Instagram Reels botas.

Kiekvieną kartą paleistas:
  1. perskaito queue.json ir posted.json,
  2. randa seniausią įrašą, kurio laikas jau atėjo ir kuris dar neįkeltas,
  3. įkelia jį į Instagram kaip Reels (oficialus Instagram API, „Instagram Login“),
  4. parašo pirmą komentarą,
  5. pažymi įrašą posted.json faile.

Vienu paleidimu keliamas daugiausia vienas video, todėl net jei botas
kurį laiką neveikė, jis nepaskelbs visko iš karto.

Aplinkos kintamieji (GitHub Secrets):
  IG_USER_ID       – Instagram paskyros ID
  IG_ACCESS_TOKEN  – ilgalaikis Instagram User access token
  VIDEO_BASE_URL   – vieša nuoroda iki videos/ aplanko, pvz.
                     https://tavovardas.github.io/memeklis-bot/videos/
  API_VERSION      – neprivaloma, numatyta v23.0

Paleidimas:
  python bot.py            – įkelia vieną suplanuotą video
  python bot.py --dry-run  – nieko nekelia, tik parodo, kas būtų keliama
  python bot.py --list     – parodo visą eilę ir būseną
"""

import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo

import requests

ROOT = Path(__file__).resolve().parent
QUEUE = ROOT / "queue.json"
POSTED = ROOT / "posted.json"
VIDEOS = ROOT / "videos"
TZ = ZoneInfo("Europe/Vilnius")
HOST = "https://graph.instagram.com"


def load(path, default):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def due_items(queue, posted, now):
    items = []
    for item in queue:
        when = datetime.fromisoformat(item["time"]).replace(tzinfo=TZ)
        if item["file"] not in posted and when <= now:
            items.append((when, item))
    return [i for _, i in sorted(items, key=lambda x: x[0])]


def api(method, path, version, token, **params):
    params["access_token"] = token
    # EAA… tokenai (Facebook / Unified login) eina per graph.facebook.com,
    # IGAA… tokenai (Instagram login) – per graph.instagram.com
    host = "https://graph.facebook.com" if token.startswith("EAA") else HOST
    url = f"{host}/{version}/{path}"
    r = requests.request(method, url, data=params if method == "POST" else None,
                         params=params if method == "GET" else None, timeout=60)
    data = r.json() if r.content else {}
    if r.status_code >= 400 or "error" in data:
        raise RuntimeError(f"{method} {path} -> {r.status_code}: {data}")
    return data


MIN_SECONDS = 4.0  # Instagram Reels minimumas yra 3 s; trumpesni video negauna sklaidos


def video_seconds(path):
    import subprocess
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                              "-of", "csv=p=0", str(path)], capture_output=True, text=True, timeout=30)
        return float(out.stdout.strip())
    except Exception:
        return None


def publish(item, cfg):
    secs = video_seconds(VIDEOS / item["file"])
    if secs is not None and secs < MIN_SECONDS:
        raise RuntimeError(f"{item['file']} trunka tik {secs:.1f} s – Instagram reikia bent "
                           f"{MIN_SECONDS:.0f} s. Pailgink video ir įkelk iš naujo.")
    video_url = cfg["base_url"].rstrip("/") + "/" + quote(item["file"])
    print(f"Keliu {item['file']} ({video_url})")

    container = api("POST", f"{cfg['user_id']}/media", cfg["version"], cfg["token"],
                    media_type="REELS", video_url=video_url,
                    caption=item["caption"], share_to_feed="true")["id"]
    print(f"  konteineris {container}, laukiu, kol Instagram apdoros video…")

    # Instagram rekomenduoja tikrinti kartą per minutę ir ne ilgiau nei 5 min.
    for _ in range(10):
        time.sleep(30)
        status = api("GET", container, cfg["version"], cfg["token"],
                     fields="status_code,status")
        code = status.get("status_code")
        print(f"  būsena: {code}")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram nepriėmė video: {status}")
    else:
        raise RuntimeError("Video apdorojimas užtruko per ilgai, bandysiu kitą kartą")

    media_id = api("POST", f"{cfg['user_id']}/media_publish", cfg["version"], cfg["token"],
                   creation_id=container)["id"]
    print(f"  paskelbta! media id {media_id}")

    comment_id = None
    if item.get("comment"):
        try:
            comment_id = api("POST", f"{media_id}/comments", cfg["version"], cfg["token"],
                             message=item["comment"])["id"]
            print("  pirmas komentaras parašytas")
        except RuntimeError as e:
            # Video jau paskelbtas – komentaro klaida neturi sustabdyti boto.
            print(f"  komentaro parašyti nepavyko: {e}")
    return media_id, comment_id


def main():
    args = set(sys.argv[1:])
    queue = load(QUEUE, [])
    posted = load(POSTED, {})
    now = datetime.now(TZ)

    missing = [i["file"] for i in queue if not (VIDEOS / i["file"]).exists()]
    if missing:
        print("Trūksta video failų videos/ aplanke:", ", ".join(missing))

    if "--list" in args:
        for item in sorted(queue, key=lambda i: i["time"]):
            mark = "✅" if item["file"] in posted else ("⏰" if item["time"] <= now.strftime("%Y-%m-%dT%H:%M") else "  ")
            print(f"{mark} {item['time']}  {item['file']}")
        return

    todo = due_items(queue, posted, now)
    print(f"Dabar {now:%Y-%m-%d %H:%M} (Vilnius). Laukia paskelbimo: {len(todo)}")
    if not todo:
        return
    item = todo[0]

    if "--dry-run" in args:
        print(f"[bandymas] būtų įkeltas: {item['file']}\n  aprašymas: {item['caption']}\n  komentaras: {item.get('comment')}")
        return

    cfg = {
        "user_id": os.environ["IG_USER_ID"],
        "token": os.environ["IG_ACCESS_TOKEN"],
        "base_url": os.environ["VIDEO_BASE_URL"],
        "version": os.environ.get("API_VERSION", "v23.0"),
    }
    media_id, comment_id = publish(item, cfg)
    posted[item["file"]] = {"media_id": media_id, "comment_id": comment_id,
                            "posted_at": datetime.now(TZ).isoformat(timespec="minutes")}
    save(POSTED, posted)


if __name__ == "__main__":
    main()
