"""Local, single-file video QC. All times are in seconds."""
import argparse
import json
import math
from pathlib import Path
import re
import subprocess
import sys


def duration(stream):
    try:
        value = float(stream.get("duration", "N/A"))
    except (ValueError, TypeError):
        return None
    return value if math.isfinite(value) and value >= 0 else None


def probe(source):
    data = subprocess.check_output([
        "ffprobe", "-v", "error", "-protocol_whitelist", "file",
        "-show_entries", "stream=index,codec_type,duration:stream_disposition=attached_pic",
        "-of", "json", source,
    ], stderr=subprocess.DEVNULL)
    streams = json.loads(data)["streams"]
    video = next((s for s in streams if s["codec_type"] == "video"
                  and not s.get("disposition", {}).get("attached_pic")), None)
    if video is None:
        raise ValueError("No video stream")
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    return video, audio


def scan(command):
    black, frozen = [], []
    # 逐行解析，长视频也无需保留整份解码日志。
    with subprocess.Popen(command + [
        "-an", "-vf", "blackdetect=d=0.3,freezedetect=n=-60dB:d=1",
        "-f", "null", "-",
    ], stderr=subprocess.PIPE, text=True, errors="replace") as proc:
        for line in proc.stderr:
            match = re.search(r"black_start:(\S+)\s+black_end:(\S+)", line)
            if match and "blackdetect" in line:
                black.append(dict(zip(("start", "end"), map(float, match.groups()))))
            match = re.search(r"lavfi\.freezedetect\.freeze_(start|end):\s*(\S+)", line)
            if match:
                event, timestamp = match.groups()
                if event == "start":
                    frozen.append({"start": float(timestamp), "end": None})
                elif frozen:
                    frozen[-1]["end"] = float(timestamp)
        if proc.wait():
            raise ValueError("Decode failed")
    return black, frozen


def inspect(source, frame=None, output=None):
    source = str(Path(source).resolve(strict=True))
    video, audio = probe(source)
    command = ["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-xerror",
               "-protocol_whitelist", "file", "-i", source, "-map", f"0:{video['index']}"]
    black, frozen = scan(command)
    if frame is not None:
        if not math.isfinite(frame) or frame < 0 or output is None:
            raise ValueError("Invalid timestamp")
        png = subprocess.check_output(command + [
            "-ss", str(frame), "-frames:v", "1", "-c:v", "png", "-f", "image2pipe", "-",
        ], stderr=subprocess.DEVNULL)
        if not png.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("Frame unavailable")
        with open(output, "xb") as handle:
            handle.write(png)
    v, a = duration(video), duration(audio or {})
    return {"video_seconds": v, "has_audio": audio is not None, "audio_seconds": a,
            "audio_minus_video_seconds": None if a is None or v is None else round(a-v, 6),
            "black": black, "freeze": frozen}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--frame", type=float, metavar="SECONDS")
    parser.add_argument("--output", type=Path, metavar="PNG")
    args = parser.parse_args()
    if (args.frame is None) != (args.output is None):
        parser.error("--frame and --output must be used together")
    try:
        report = inspect(args.source, args.frame, args.output)
    except FileExistsError:
        sys.exit("Output exists. Choose a new file.")
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        sys.exit("QC failed. Check FFmpeg, input file, timestamp and output directory.")
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
