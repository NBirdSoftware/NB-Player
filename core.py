"""Pure helpers, independent of the GUI and playback engine."""
from pathlib import Path
import json
import os
import shutil
import sys
import math

MEDIA_EXTS = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".m4v", ".wmv", ".mpg", ".mpeg", ".ts", ".m2ts", ".flv", ".mp3", ".wav", ".flac", ".aac", ".m4a", ".ogg", ".opus", ".wma", ".aiff"}
SUB_EXTS = {".srt", ".ass", ".ssa", ".vtt", ".sub"}
APP_ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
EXE_ROOT = Path(sys.executable).parent if getattr(sys, "frozen", False) else APP_ROOT

def binary(name):
    ext = ".exe" if os.name == "nt" else ""
    for base in (EXE_ROOT, APP_ROOT):
        candidate = base / "bin" / (name + ext)
        if candidate.is_file():
            return str(candidate)
    found = shutil.which(name)
    if found:
        return found
    raise FileNotFoundError(f"{name} not found. Put it in the bin folder or add it to PATH.")

def clock(seconds):
    s = max(0, int(seconds or 0))
    return f"{s//3600:02}:{s//60%60:02}:{s%60:02}"

def validate_interval(start, end):
    if not (math.isfinite(start) and math.isfinite(end) and 0 <= start < end):
        raise ValueError("End must be later than start. Do not seek backwards during a clip.")
    return end - start

def clip_command(ffmpeg, source, output, start, end, quality="Original"):
    duration = validate_interval(start, end)
    if Path(source).resolve() == Path(output).resolve():
        raise ValueError("Output must be a different file.")
    if Path(output).suffix.lower() != ".mkv":
        raise ValueError("Use an MKV output for movie clips.")
    cmd = [ffmpeg, "-hide_banner", "-nostdin", "-n", "-ss", f"{start:.6f}", "-i", str(source), "-t", f"{duration:.6f}"]
    if quality == "Original":
        return cmd + ["-map", "0:v?", "-map", "0:a?", "-map", "0:s?", "-map", "0:t?", "-c", "copy", "-avoid_negative_ts", "make_zero", str(output)]
    if quality == "Super":
        return cmd + ["-map", "0:v:0", "-map", "0:a?", "-map", "0:s?", "-c:v", "libx265", "-preset", "medium", "-crf", "16", "-c:a", "copy", "-c:s", "copy", str(output)]
    raise ValueError("Unknown clip quality.")

def screen_command(ffmpeg, output, quality, fps, audio_device=""):
    if quality not in {"HD", "Full HD", "4K"} or fps not in {30, 60}:
        raise ValueError("Invalid screen configuration.")
    if Path(output).suffix.lower() != ".mkv":
        raise ValueError("Use MKV for screen recording.")
    w, h = {"HD": (1280, 720), "Full HD": (1920, 1080), "4K": (3840, 2160)}[quality]
    cmd = [ffmpeg, "-hide_banner", "-n", "-thread_queue_size", "1024", "-f", "gdigrab", "-framerate", str(fps), "-draw_mouse", "0", "-i", "desktop"]
    if audio_device.strip():
        cmd += ["-thread_queue_size", "1024", "-f", "dshow", "-i", "audio=" + audio_device.strip(), "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-b:a", "256k"]
    else:
        cmd += ["-map", "0:v:0", "-an"]
    # Fit within requested maximum dimensions without upscaling, then ensure even dimensions.
    vf = f"scale=w='min(iw,{w})':h='min(ih,{h})':force_original_aspect_ratio=decrease:force_divisible_by=2"
    return cmd + ["-vf", vf, "-c:v", "libx264", "-preset", "ultrafast", "-crf", "16", "-pix_fmt", "yuv420p", str(output)]

class History:
    def __init__(self, path):
        self.path = Path(path)
        try:
            self.data = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(self.data, dict): self.data = {}
        except (OSError, ValueError):
            self.data = {}
    def get(self, filename):
        try:
            value = float(self.data.get(str(Path(filename).resolve()), 0))
            return max(0, value) if math.isfinite(value) else 0
        except (ValueError, TypeError):
            return 0
    def put(self, filename, position, duration):
        if not filename: return
        key = str(Path(filename).resolve())
        self.data[key] = round(position, 2) if position >= 5 and (not duration or duration-position > 10) else 0
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(self.data, indent=2), encoding="utf-8")
        os.replace(temp, self.path)
