import json
import os
import random
from datetime import datetime

HOOK_TEMPLATES_SHORT = [
    "Bu hatayi yaparsan mac daha ilk dakikada biter: {topic}",
    "Kimsenin soylemedigi {topic} taktigini denedim ve sonuc...",
    "100 denemede tek bir kez tutan {topic} hareketi!",
    "Bunu gorunce ayarlarini kesin degistireceksin: {topic}",
    "Tek bir yanlis hamle her seyi bitirdi: {topic}",
]

HOOK_TEMPLATES_LONG = [
    "{topic} — Bastan sona test ettik, ne ise yariyor ne yalan?",
    "{topic} rehberi: Sifirdan en verimli oynanis nasil kurulur?",
    "{topic} maratonu: En iyi anlar, hatalar ve kritik kirilma anlari",
]

DEFAULT_GAME_TOPICS = [
    "1v3 Clutch Denemesi",
    "Yeni Yama Sonrasi Meta Testi",
    "En Iyi Hassasiyet ve Ayarlar",
    "Komik Buglar ve Sanssiz Anlar",
    "Rank Kasma Gunlugu",
]


def load_config(config_path: str = "config.json") -> dict:
    default_cfg = {
        "channel_theme": "gaming",
        "language": "tr",
        "shorts_per_day": 2,
        "longs_per_week": 2,
    }
    if os.path.exists(config_path):
        with open(config_path, "r", encoding="utf-8") as f:
            loaded = json.load(f)
            default_cfg.update(loaded)
    return default_cfg


def score_hook(hook_text: str) -> int:
    score = 50
    text_len = len(hook_text.strip())
    if 35 <= text_len <= 95:
        score += 20
    if any(w in hook_text.lower() for w in ["nasil", "hatayi", "taktigini", "test", "sonuc", "ilk", "yama", "rank"]):
        score += 15
    if "?" in hook_text or "!" in hook_text or "..." in hook_text:
        score += 10
    return min(score, 100)


def lint_title_and_thumb(title: str, thumbnail_text: str) -> dict:
    issues = []
    t_clean = title.strip()
    th_clean = thumbnail_text.strip()

    if len(t_clean) > 65:
        issues.append("Baslik mobilde kirpilabilir (65 karakterden uzun).")
    if len(th_clean.split()) > 4:
        issues.append("Kapak yazisi cok uzun (en fazla 3-4 kelime onerilir).")

    t_words = {w.lower().strip(".,!?|:#") for w in t_clean.split() if len(w) > 3}
    th_words = {w.lower().strip(".,!?|:#") for w in th_clean.split() if len(w) > 3}
    overlap = t_words & th_words
    if overlap:
        issues.append(f"Baslik ve kapak ayni kelimeleri tekrarliyor: {', '.join(sorted(overlap))}")

    if not issues:
        issues.append("Baslik ve kapak uyumu temiz.")

    return {
        "title": t_clean,
        "thumbnail_text": th_clean,
        "is_clean": len(overlap) == 0 and len(t_clean) <= 65 and len(th_clean.split()) <= 4,
        "notes": issues,
    }


def build_chapters(topic: str, is_short: bool) -> str:
    clean_topic = topic.strip()
    if is_short:
        return "00:00 Kanca\n00:03 Oynanis\n00:08 Sonuc"
    return (
        f"00:00 Giris ve Hazirlik\n"
        f"01:15 {clean_topic} — Ilk Denemeler\n"
        f"04:30 Kritik Anlar ve Hatalar\n"
        f"07:45 Sonuc ve Degerlendirme"
    )


def build_package(video_type: str, topic: str, config: dict | None = None, thumbnail_text: str | None = None) -> dict:
    cfg = config or load_config()
    is_short = video_type == "short"
    clean_topic = topic.strip()
    templates = HOOK_TEMPLATES_SHORT if is_short else HOOK_TEMPLATES_LONG
    hook = random.choice(templates).format(topic=clean_topic)
    hook_score = score_hook(hook)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    pkg_id = f"{'short' if is_short else 'long'}_{stamp}"
    chapters = build_chapters(clean_topic, is_short)

    if is_short:
        title = f"{clean_topic} | {hook[:42]} #Shorts"[:65]
        thumb_line = thumbnail_text or "TUTTU MU?!"
        description = (
            f"{hook}\n\n"
            f"Oyun icerigi: {clean_topic}\n"
            f"Kanca Skoru: {hook_score}/100\n"
            f"Kapak Metni: {thumb_line}\n\n"
            "#oyun #gaming #gameplay #shorts"
        )
        script = (
            f"[0-3s KANCA] {hook}\n"
            f"[3-8s AKSİYON] {clean_topic} sirasinda kritik hamle.\n"
            f"[8-10s SONUÇ] Net sonuc ve yorum cagrisi."
        )
    else:
        title = f"{clean_topic} — Tam Rehber ve Oynanis"[:65]
        thumb_line = thumbnail_text or "GERCEK MI?"
        description = (
            f"{hook}\n\n"
            f"Bolumler:\n{chapters}\n\n"
            "#oyun #gaming #rehber #oynanis"
        )
        script = (
            f"[GIRIS] {hook}\n"
            f"[GELISME] {clean_topic} adim adim oynanis ve denemeler.\n"
            f"[KAPANIŞ] En iyi sahne ve yorum cagrisi."
        )

    lint = lint_title_and_thumb(title, thumb_line)

    return {
        "id": pkg_id,
        "type": "short" if is_short else "long",
        "niche": cfg.get("channel_theme", "gaming"),
        "topic": clean_topic,
        "hook": hook,
        "hook_score": hook_score,
        "title": title,
        "thumbnail_text": thumb_line,
        "title_lint": lint,
        "chapters": chapters,
        "description": description,
        "script": script,
        "created_at": datetime.now().isoformat(),
    }


def build_weekly_plan(config: dict | None = None) -> list[dict]:
    cfg = config or load_config()
    shorts_count = int(cfg.get("shorts_per_day", 2))
    longs_count = int(cfg.get("longs_per_week", 2))
    plan = []

    for i in range(shorts_count):
        topic = DEFAULT_GAME_TOPICS[i % len(DEFAULT_GAME_TOPICS)]
        plan.append(build_package("short", topic, cfg))

    for j in range(longs_count):
        topic = DEFAULT_GAME_TOPICS[(shorts_count + j) % len(DEFAULT_GAME_TOPICS)]
        plan.append(build_package("long", topic, cfg))

    return plan


if __name__ == "__main__":
    cfg = load_config()
    sample = build_package("short", "1v3 Clutch Denemesi", cfg)
    print(json.dumps(sample, ensure_ascii=False, indent=2))
    
