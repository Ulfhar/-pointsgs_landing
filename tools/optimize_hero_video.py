"""Build a silent hero loop and poster without altering the source recording.

The default source is videos/banner-video.mp4; the outer HUD is cropped away.
A 0.6-second wrap dissolve joins the end to the beginning.
"""
import argparse
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--ffmpeg", "--ffmpeg-path", required=True)
parser.add_argument("--source", type=Path, default=ROOT / "videos/banner-video.mp4")
parser.add_argument("--duration", type=float, default=8.6)
parser.add_argument("--output-prefix", default="hero-loop", choices=("hero-loop", "hero-halloween-loop"))
args = parser.parse_args()
encoder = str(Path(args.ffmpeg).resolve())
folder = ROOT / "public/videos"
source = args.source.resolve()
if not source.is_file():
    raise SystemExit(f"Missing source: {source}")
if args.duration <= 1.2:
    raise SystemExit("Duration must exceed the 1.2-second loop transition")
duration = args.duration
prefix = args.output_prefix
poster = "hero-halloween-poster.jpg" if prefix == "hero-halloween-loop" else "hero-poster.jpg"

graph = (
    "[0:v]crop=2100:900:600:300,fps=30,scale=1440:618:flags=lanczos,setsar=1,split=2[body][head];"
    f"[body]trim=start=0.6:end={duration:g},setpts=PTS-STARTPTS,fps=30[b];"
    "[head]trim=start=0:end=0.6,setpts=PTS-STARTPTS,fps=30,"
    "tpad=start_duration=0.6:start_mode=clone[h];"
    f"[b][h]xfade=transition=fade:duration=0.6:offset={duration - 1.2:g},format=yuv420p,split=2[webm][mp4]"
)
command = [encoder, "-hide_banner", "-y", "-loglevel", "warning", "-threads", "2",
           "-filter_complex_threads", "2", "-t", f"{duration:g}", "-i", str(source),
           "-filter_complex", graph,
           "-map", "[webm]", "-an", "-c:v", "libvpx-vp9", "-b:v", "900k", "-crf", "38",
           "-maxrate", "1100k", "-bufsize", "1800k",
           "-cpu-used", "4", "-row-mt", "1", "-threads", "4", "-map_metadata", "-1",
           str(folder / f"{prefix}.webm"),
           "-map", "[mp4]", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "25",
           "-pix_fmt", "yuv420p", "-threads", "4", "-movflags", "+faststart", "-map_metadata", "-1",
           str(folder / f"{prefix}.mp4")]
print(f"Encoding the silent {duration:g}-second loop in WebM and MP4...", flush=True)
subprocess.run(command, check=True)
subprocess.run([encoder, "-hide_banner", "-y", "-loglevel", "error", "-i",
                str(folder / f"{prefix}.mp4"), "-frames:v", "1", "-q:v", "2",
                "-update", "1", str(folder / poster)], check=True)
for name in (f"{prefix}.webm", f"{prefix}.mp4", poster):
    asset = folder / name
    print(f"{name}: {asset.stat().st_size:,} bytes", flush=True)
