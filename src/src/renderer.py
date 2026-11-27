import os
import shutil
import subprocess
from datetime import datetime


def _esc(text: str) -> str:
    return text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "").replace("\n", " ").strip()


def _font() -> str | None:
    for p in [
        "/system/fonts/Roboto-Bold.ttf",
        "/system/fonts/Roboto-Regular.ttf",
        "/system/fonts/NotoSans-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]:
        if os.path.exists(p):
            return p
    return None


def render_video(package: dict, output_dir: str = "output", source_media: str | None = None) -> str:
    os.makedirs(output_dir, exist_ok=True)
    is_short = package.get("type") == "short"
    w, h = (1080, 1920) if is_short else (1920, 1080)
    dur = 12 if is_short else 24
    pkg_id = package.get("id", f"vid_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
    out_path = os.path.join(output_dir, f"{pkg_id}.mp4")

    topic = _esc(package.get("topic", "Oyun Anlari"))[:46]
    hook = _esc(package.get("hook", "Bu an kacmaz!"))[:82]
    thumb = _esc(package.get("thumbnail_text", "TUTTU MU"))[:20]
    score = package.get("hook_score", 90)

    media = (source_media or os.environ.get("SOURCE_MEDIA", "")).strip()
    if media and os.path.exists(media):
        ext = os.path.splitext(media)[1].lower()
        inp = ["-loop", "1", "-t", str(dur), "-i", media] if ext in {".jpg", ".jpeg", ".png", ".webp"} else ["-stream_loop", "-1", "-i", media]
        base_vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},eq=contrast=1.12:saturation=1.2,fps=30"
    else:
        inp = ["-f", "lavfi", "-i", f"testsrc2=size={w}x{h}:rate=30:duration={dur}"]
        base_vf = f"scale={w}:{h},eq=saturation=1.25:contrast=1.15,hue=h=t*25,fps=30"

    f_path = _font()
    f_opt = f":fontfile='{f_path}'" if f_path else ""
    t_sz = 52 if is_short else 62
    h_sz = 36 if is_short else 42
    b_sz = 30 if is_short else 34

    vf = ",".join([
        base_vf,
        f"drawbox=x=0:y=0:w=iw:h={int(h*0.18)}:color=black@0.55:t=fill",
        f"drawbox=x=0:y={int(h*0.76)}:w=iw:h={int(h*0.24)}:color=black@0.65:t=fill",
        f"drawtext=text='{thumb}'{f_opt}:fontcolor=yellow:fontsize={t_sz}:x=(w-text_w)/2:y={int(h*0.06)}:enable='between(t,0,4)'",
        f"drawtext=text='{topic}'{f_opt}:fontcolor=white:fontsize={t_sz}:x=(w-text_w)/2:y={int(h*0.06)}:enable='gt(t,4)'",
        f"drawtext=text='{hook}'{f_opt}:fontcolor=white:fontsize={h_sz}:x=(w-text_w)/2:y={int(h*0.81)}",
        f"drawtext=text='SKOR {score}/100'{f_opt}:fontcolor=cyan:fontsize={b_sz}:x=(w-text_w)/2:y={int(h*0.89)}",
    ])

    cmd = [
        "ffmpeg", "-y", *inp,
        "-f", "lavfi", "-i", f"sine=frequency=220:beep_factor=2:sample_rate=44100:duration={dur}",
        "-filter_complex", f"[0:v]{vf}[vout];[1:a]volume=0.04,aformat=channel_layouts=stereo[aout]",
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "ultrafast",
        "-c:a", "aac", "-b:a", "128k", "-t", str(dur), out_path,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(res.stderr)

    latest = os.path.join(output_dir, "latest_short.mp4" if is_short else "latest_long.mp4")
    shutil.copyfile(out_path, latest)
    return out_path


if __name__ == "__main__":
    p = {"id": f"short_{datetime.now().strftime('%Y%m%d_%H%M%S')}", "type": "short", "topic": "1v3 Clutch", "hook": "Bu taktik maci cevirdi!", "thumbnail_text": "TUTTU MU", "hook_score": 95}
    print("Hazir:", render_video(p))
    
