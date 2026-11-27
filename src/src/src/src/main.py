import json
import os
from datetime import datetime
from generator import build_package, load_config
from renderer import render_video


def run_once(video_type: str = "short", topic: str | None = None, source_media: str | None = None) -> dict:
    cfg = load_config()
    pkg = build_package(video_type=video_type, topic=topic, cfg=cfg)
    video_path = render_video(pkg, output_dir="output", source_media=source_media)

    os.makedirs("data", exist_ok=True)
    log_path = os.path.join("data", "ready_queue.json")
    queue = []
    if os.path.exists(log_path):
        try:
            with open(log_path, "r", encoding="utf-8") as f:
                d = json.load(f)
                if isinstance(d, list):
                    queue = d
        except Exception:
            pass

    entry = {
        "id": pkg["id"],
        "type": pkg["type"],
        "topic": pkg["topic"],
        "hook": pkg["hook"],
        "hook_score": pkg["hook_score"],
        "title": pkg["title"],
        "video_path": video_path,
        "status": "video_ready_for_youtube",
        "created_at": datetime.now().isoformat(),
    }
    queue.append(entry)
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(queue[-50:], f, ensure_ascii=False, indent=2)

    return entry


if __name__ == "__main__":
    result = run_once("short")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    
