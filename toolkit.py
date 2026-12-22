"""Create motion clips, assemble video, and optionally transcribe speech locally."""
import argparse
import math
from pathlib import Path
import subprocess

from imageio_ffmpeg import get_ffmpeg_exe

SIZES = {"wide": (1280, 720), "vertical": (720, 1280), "square": (960, 960)}


def timecode(seconds):
    minutes, ms = divmod(round(seconds * 1000), 60000)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{ms // 1000:02},{ms % 1000:03}"


def transcribe(source, model, output):
    from faster_whisper import WhisperModel
    recognizer = WhisperModel(str(model.resolve()), device="cpu", compute_type="int8",
                              local_files_only=True)
    segments, _ = recognizer.transcribe(str(source), beam_size=3)
    text = "".join(f"{i}\n{timecode(s.start)} --> {timecode(s.end)}\n{s.text.strip()}\n\n"
                   for i, s in enumerate(segments, 1))
    if not text:
        raise ValueError("No speech detected")
    with output.open("x", encoding="utf8") as out:
        out.write(text)


def motion_filter(size, seconds):
    w, h = SIZES[size]
    count = round(seconds * 25)
    return (f"scale={w*2}:{h*2}:force_original_aspect_ratio=increase,crop={w*2}:{h*2},"
            f"zoompan=z='1+0.12*on/{max(1,count-1)}':x='iw/2-iw/zoom/2':"
            f"y='ih/2-ih/zoom/2':d={count}:s={w}x{h}:fps=25,setsar=1")


def compose(inputs, size):
    w, h = SIZES[size]
    streams = []
    for i in range(len(inputs)):
        streams.append(f"[{i}:v:0]scale={w}:{h}:force_original_aspect_ratio=decrease:"
                       f"force_divisible_by=2,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:"
                       "color=0x101827,setsar=1,fps=25,format=yuv420p,"
                       f"setpts=PTS-STARTPTS[v{i}]")
    labels = "".join(f"[v{i}]" for i in range(len(inputs)))
    return ";".join(streams + [f"{labels}concat=n={len(inputs)}:v=1:a=0[out]"])


def run(args):
    output = args.output.resolve()
    suffix = ".srt" if args.mode == "captions" else ".mp4"
    if output.exists() or output.suffix.lower() != suffix:
        raise ValueError(f"Choose a new {suffix} output")
    if not all(p.is_file() for p in args.inputs):
        raise ValueError("Missing input file")
    if args.mode != "join" and len(args.inputs) != 1:
        raise ValueError("Only join accepts multiple inputs")
    if args.mode == "captions":
        if not args.model or not args.model.is_dir():
            raise ValueError("Select a local faster-whisper model directory with --model")
        return transcribe(args.inputs[0], args.model, output)
    cmd = [get_ffmpeg_exe(), "-loglevel", "error", "-nostdin", "-n"]
    for source in args.inputs:
        cmd += ["-i", str(source.resolve())]
    if args.mode == "motion":
        cmd += ["-vf", motion_filter(args.size, args.seconds), "-frames:v",
                str(round(25*args.seconds)), "-an"]
    elif args.mode == "join":
        cmd += ["-filter_complex", compose(args.inputs, args.size), "-map", "[out]", "-an"]
    else:
        cmd += ["-ss", str(args.start), "-t", str(args.seconds), "-map", "0:v:0",
                "-map", "0:a:0?", "-c:a", "aac", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2"]
    subprocess.run(cmd + ["-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset",
                          "veryfast", "-movflags", "+faststart", str(output)], check=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="mode", required=True)
    for name in ("motion", "join", "trim", "captions"):
        sub = modes.add_parser(name)
        sub.add_argument("inputs", nargs="+", type=Path)
        sub.add_argument("-o", "--output", type=Path, required=True)
        if name in ("motion", "join"):
            sub.add_argument("--size", choices=SIZES, default="wide")
        if name in ("motion", "trim"):
            sub.add_argument("--seconds", type=float, default=5)
        if name == "trim":
            sub.add_argument("--start", type=float, default=0)
        if name == "captions":
            sub.add_argument("--model", type=Path, required=True)
    args = cli.parse_args()
    if not .1 <= getattr(args, "seconds", 1) <= 3600:
        cli.error("Duration must be 0.1 to 3600 seconds")
    if args.mode == "trim" and (not math.isfinite(args.start) or args.start < 0):
        cli.error("Invalid start time")
    try:
        run(args)
    except (ImportError, OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
