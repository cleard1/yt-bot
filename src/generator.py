import json
import os
import random
from datetime import datetime

DATA_DIR = "data"
SEEN_FILE = os.path.join(DATA_DIR, "seen_topics.json")

TOPICS = [
    "Son saniye 1v3 clutch ve refleks testi",
    "Yeni yamada en kirik silah ve dizilim",
    "Dusuk canla rakibi ters kose yapma taktikleri",
    "Rank macinda yapilan en buyuk 3 hata",
    "Hassasiyet ve nisan ayarini sifirdan kurma",
    "Kimsenin kullanmadigi gizli pozisyonlar",
    "Tek hamlede maci ceviren kritik an",
    "Sanssiz buglar ve bir daha yasanmayacak anlar",
]

HOOKS = [
    "Bu hatayi yaparsan mac ilk dakikada biter: {topic}",
    "Kimsenin soylemedigi {topic} taktigini denedim ve sonuc...",
    "100 denemede tek bir kez tutan {topic} hareketi!",
    "Bunu gorunce ayarlarini kesin degistireceksin: {topic}",
    "Sonuc beni bile sasirtti — {topic}",
]


def load_config(path: str = "config.json") -> dict:
    cfg = {"channel_theme": "gaming", "language": "tr", "custom_topics": []}
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    cfg.update(data)
        except Exception:
            pass
    return cfg


def _load_seen() -> list[str]:
    if os.path.exists(SEEN_FILE):
        try:
            with open(SEEN_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
                if isinstance(d, list):
                    return d
        except Exception:
            pass
    return []


def _save_seen(seen: list[str]) -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(seen[-100:], f, ensure_ascii=False, indent=2)


def pick_fresh_topic(cfg: dict | None = None) -> str:
    c = cfg or load_config()
    custom = [x.strip() for x in c.get("custom_topics", []) if isinstance(x, str) and x.strip()]
    pool = custom + TOPICS
    seen = _load_seen()
    fresh = [t for t in pool if t not in seen]
    if not fresh:
        seen = []
        fresh = list(pool)
    topic = random.choice(fresh)
    seen.append(topic)
    _save_seen(seen)
    return topic


def score_hook(hook: str) -> int:
    s = 60
    if 35 <= len(hook) <= 95:
        s += 20
    if any(k in hook.lower() for k in ["hata", "taktik", "sonuc", "ayar", "mac", "rank", "test"]):
        s += 10
    if any(p in hook for p in ["?", "!", "..."]):
        s += 10
    return min(s, 100)


def build_package(video_type: str = "short", topic: str | None = None, cfg: dict | None = None) -> dict:
    c = cfg or load_config()
    is_short = video_type == "short"
    clean_topic = (topic or pick_fresh_topic(c)).strip()
    hook = random.choice(HOOKS).format(topic=clean_topic)
    hook_score = score_hook(hook)
    pkg_id = f"{'short' if is_short else 'long'}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    if is_short:
        short_h = hook[:42].rsplit(" ", 1)[0]
        title = f"{clean_topic[:26]} | {short_h} #Shorts"[:65]
        thumb = "TUTTU MU"
    else:
        title = f"{clean_topic[:42]} — Tam Oynanis"[:65]
        thumb = "GERCEK MI"

    return {
        "id": pkg_id,
        "type": "short" if is_short else "long",
        "topic": clean_topic,
        "hook": hook,
        "hook_score": hook_score,
        "title": title,
        "thumbnail_text": thumb,
        "description": f"{hook}\n\nKonu: {clean_topic}\nSkor: {hook_score}/100\n\n#oyun #gaming #shorts",
        "created_at": datetime.now().isoformat(),
    }


if __name__ == "__main__":
    print(json.dumps(build_package("short"), ensure_ascii=False, indent=2))
    
