import os
import subprocess
from datetime import datetime


def render_video(package: dict, output_dir: str = "output") -> str:
    os.makedirs(output_dir, exist_ok=True)
    is_short = package.get("type") == "short"

    width, height = (1080, 1920) if is_short else (1920, 1080)
    duration = 10 if is_short else 20
    bg_color = "0x101820" if is_short else "0x141e30"

    pkg_id = package.get("id", f"vid_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
    out_path = os.path.join(output_dir, f"{pkg_id}.mp4")

    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "lavfi",
        "-i",
        f"color=c={bg_color}:s={width}x{height}:d={duration}:r=30",
        "-f",
        "lavfi",
        "-i",
        f"anullsrc=r=44100:cl=stereo:d={duration}",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "ultrafast",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-shortest",
        out_path,
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg hatasi:\n{result.stderr}")

    return out_path


if __name__ == "__main__":
    from generator import build_package, load_config

    cfg = load_config()
    sample_pkg = build_package("short", "Termux Video Render Testi", cfg)
    video_file = render_video(sample_pkg)
    print(f"Video hazir: {video_file}")
  
