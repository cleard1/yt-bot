import os
import shutil
import subprocess
from datetime import datetime


def _escape_drawtext(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "")
        .replace("\n", " ")
        .strip()
    )


def _find_font() -> str | None:
    candidates = [
        "/system/fonts/Roboto-Bold.ttf",
        "/system/fonts/Roboto-Regular.ttf",
        "/system/fonts/NotoSans-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def render_video(package: dict, output_dir: str = "output", source_media: str | None = None) -> str:
    os.makedirs(output_dir, exist_ok=True)
    is_short = package.get("type") == "short"

    width, height = (1080, 1920) if is_short else (1920, 1080)
    duration = 12 if is_short else 24
    pkg_id = package.get("id", f"vid_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
    out_path = os.path.join(output_dir, f"{pkg_id}.mp4")

    topic = _escape_drawtext(package.get("topic", "Oyun Anlari"))[:48]
    hook = _escape_drawtext(package.get("hook", "Bu an kacmaz!"))[:85]
    thumb_txt = _escape_drawtext(package.get("thumbnail_text", "GERCEK MI?"))[:24]
    hook_score = package.get("hook_score", 92)

    media_path = (source_media or os.environ.get("SOURCE_MEDIA", "")).strip()
    has_media = bool(media_path and os.path.exists(media_path))

    if has_media:
        ext = os.path.splitext(media_path)[1].lower()
        is_image = ext in {".jpg", ".jpeg", ".png", ".webp"}
        if is_image:
            inp_args = ["-loop", "1", "-t", str(duration), "-i", media_path]
        else:
            inp_args = ["-stream_loop", "-1", "-i", media_path]

        vf_base = (
            f"scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},eq=contrast=1.12:saturation=1.2,fps=30"
        )
    else:
        inp_args = [
            "-f",
            "lavfi",
            "-i",
            f"testsrc2=size={width}x{height}:rate=30:duration={duration}",
        ]
        vf_base = f"scale={width}:{height},eq=saturation=1.25:contrast=1.15,hue=h=t*25,fps=30"

    font_path = _find_font()
    font_opt = f":fontfile='{font_path}'" if font_path else ""

    title_size = 54 if is_short else 64
    hook_size = 38 if is_short else 44
    badge_size = 32 if is_short else 36

    draw_filters = [
        vf_base,
        f"drawbox=x=0:y=0:w=iw:h={int(height*0.18)}:color=black@0.55:t=fill",
        f"drawbox=x=0:y={int(height*0.76)}:w=iw:h={int(height*0.24)}:color=black@0.65:t=fill",
        (
            f"drawtext=text='{thumb_txt}'{font_opt}:fontcolor=yellow:fontsize={title_size}:"
            f"x=(w-text_w)/2:y={int(height*0.06)}:enable='between(t,0,4)'"
        ),
        (
            f"drawtext=text='{topic}'{font_opt}:fontcolor=white:fontsize={title_size}:"
            f"x=(w-text_w)/2:y={int(height*0.06)}:enable='gt(t,4)'"
        ),
        (
            f"drawtext=text='{hook}'{font_opt}:fontcolor=white:fontsize={hook_size}:"
            f"x=(w-text_w)/2:y={int(height*0.81)}"
        ),
        (
            f"drawtext=text='SKOR {hook_score}/100'{font_opt}:fontcolor=cyan:fontsize={badge_size}:"
            f"x=(w-text_w)/2:y={int(height*0.89)}"
        ),
    ]

    cmd = [
        "ffmpeg",
        "-y",
        *inp_args,
        "-f",
        "lavfi",
        "-i",
        f"sine=frequency=220:beep_factor=2:sample_rate=44100:duration={duration}",
        "-filter_complex",
        f"[0:v]{','.join(draw_filters)}[vout];[1:a]volume=0.04,aformat=channel_layouts=stereo[aout]",
        "-map",
        "[vout]",
        "-map",
        "[aout]",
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
        "-t",
        str(duration),
        out_path,
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg hatasi:\n{result.stderr}")

    latest_path = os.path.join(output_dir, "latest_short.mp4" if is_short else "latest_long.mp4")
    shutil.copyfile(out_path, latest_path)
    return out_path


if __name__ == "__main__":
    sample_pkg = {
        "id": f"short_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        "type": "short",
        "topic": "1v3 Clutch Denemesi",
        "hook": "Kimsenin soylemedigi 1v3 Clutch taktigini denedim!",
        "thumbnail_text": "TUTTU MU",
        "hook_score": 95,
    }
    out = render_video(sample_pkg)
    print(f"Gercek video uretildi: {out}")
    
