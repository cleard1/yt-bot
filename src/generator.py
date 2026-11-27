import json
import os
from datetime import datetime


def load_config(path: str = "config/settings.json") -> dict:
    if not os.path.exists(path):
        return {
            "niche": "Genel Teknoloji ve Hikaye",
            "language": "tr",
            "shorts_per_day": 2,
            "long_per_week": 2,
        }
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_package(video_type: str, topic: str, config: dict) -> dict:
    is_short = video_type == "short"
    duration_hint = "35-50 saniye (dikey 9:16)" if is_short else "6-10 dakika (yatay 16:9)"
    title = f"{topic} | {'Shorts' if is_short else 'Detaylı İnceleme'}"
    description = (
        f"{topic} hakkında dikkat çeken noktalar ve hızlı özet.\n\n"
        f"Format: {duration_hint}\n"
        f"Tarih: {datetime.now().strftime('%Y-%m-%d')}\n"
        "#youtube #shorts #ai"
    )
    script = (
        f"[HOOK] {topic} konusunda çoğu kişinin atladığı kritik detay ne?\n"
        f"[GELİŞME] {topic} sürecinde temel adımları ve pratik sonuçları kısa ve net inceleyelim.\n"
        f"[KAPANIŞ] Sen bu konuda ne düşünüyorsun? Yorumlarda paylaş."
    )
    return {
        "id": f"{video_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        "type": video_type,
        "title": title[:95],
        "description": description,
        "script": script,
        "status": "pending_approval",
    }


if __name__ == "__main__":
    cfg = load_config()
    sample = build_package("short", "Yapay Zeka ile Otomatik Video Üretimi", cfg)
    print(json.dumps(sample, ensure_ascii=False, indent=2))
