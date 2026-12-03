"""
Video Compressor — reduce MP4 file size with minimal quality loss.

Usage:
    python compress_video.py <input.mp4> [output.mp4] [--crf 23] [--preset medium] [--codec h264]

Arguments:
    input.mp4       Source video file
    output.mp4      Output file (optional; defaults to <input>_compressed.mp4)
    --crf           Quality level 0-51 (lower = better quality, larger file)
                    Recommended: 18-28. Default: 23
    --preset        Encoding speed/compression tradeoff:
                    ultrafast, superfast, veryfast, faster, fast, medium (default),
                    slow, slower, veryslow  (slower = smaller file, same quality)
    --codec         h264 (default, widest compatibility) or h265 (30-50% smaller, slower)

Examples:
    python compress_video.py video.mp4
    python compress_video.py video.mp4 video_small.mp4 --crf 26 --preset slow
    python compress_video.py video.mp4 --codec h265 --crf 28
"""

import subprocess
import sys
import os
import argparse


def check_ffmpeg():
    try:
        subprocess.run(
            ["ffmpeg", "-version"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("ERROR: ffmpeg not found. Install it from https://ffmpeg.org/download.html")
        sys.exit(1)


def format_size(bytes_val):
    if bytes_val >= 1024 ** 3:
        return f"{bytes_val / 1024**3:.2f} GB"
    elif bytes_val >= 1024 ** 2:
        return f"{bytes_val / 1024**2:.2f} MB"
    else:
        return f"{bytes_val / 1024:.1f} KB"


def compress_video(input_path, output_path, crf, preset, codec):
    encoder = "libx264" if codec == "h264" else "libx265"

    cmd = [
        "ffmpeg",
        "-y",
        "-i", input_path,
        "-c:v", encoder,
        "-crf", str(crf),
        "-preset", preset,
        "-c:a", "aac",        # re-encode audio to AAC for good compatibility
        "-b:a", "128k",       # 128 kbps audio — transparent quality
        "-movflags", "+faststart",  # web-optimised: moov atom at front
        output_path,
    ]

    print(f"Encoding with {encoder.upper()}, CRF={crf}, preset={preset} ...")
    print("This may take a while depending on file size and preset.\n")

    result = subprocess.run(cmd, stderr=subprocess.PIPE, text=True)

    if result.returncode != 0:
        print("ffmpeg error:")
        print(result.stderr[-3000:])  # last 3000 chars of stderr
        return False
    return True


def main():
    parser = argparse.ArgumentParser(description="Compress MP4 with minimal quality loss.")
    parser.add_argument("input", help="Input MP4 file")
    parser.add_argument("output", nargs="?", help="Output MP4 file (optional)")
    parser.add_argument("--crf", type=int, default=23,
                        help="Quality (0-51, lower=better, default=23)")
    parser.add_argument("--preset", default="medium",
                        choices=["ultrafast","superfast","veryfast","faster","fast",
                                 "medium","slow","slower","veryslow"],
                        help="Encoding preset (default=medium)")
    parser.add_argument("--codec", default="h264", choices=["h264", "h265"],
                        help="Video codec (default=h264)")

    args = parser.parse_args()

    if not os.path.isfile(args.input):
        print(f"ERROR: File not found: {args.input}")
        sys.exit(1)

    if not (0 <= args.crf <= 51):
        print("ERROR: --crf must be between 0 and 51")
        sys.exit(1)

    check_ffmpeg()

    base, ext = os.path.splitext(args.input)
    output = args.output or f"{base}_compressed{ext}"

    if os.path.abspath(args.input) == os.path.abspath(output):
        print("ERROR: Output path must differ from input path.")
        sys.exit(1)

    input_size = os.path.getsize(args.input)
    print(f"Input : {args.input} ({format_size(input_size)})")
    print(f"Output: {output}")
    print()

    ok = compress_video(args.input, output, args.crf, args.preset, args.codec)

    if ok and os.path.isfile(output):
        output_size = os.path.getsize(output)
        reduction = (1 - output_size / input_size) * 100
        print(f"\nDone!")
        print(f"  Input size : {format_size(input_size)}")
        print(f"  Output size: {format_size(output_size)}")
        if reduction > 0:
            print(f"  Reduction  : {reduction:.1f}% smaller")
        else:
            print(f"  Note: Output is {abs(reduction):.1f}% larger (source was already well-compressed)")
        print(f"\nSaved to: {output}")
    else:
        print("Compression failed.")
        sys.exit(1)


if __name__ == "__main__":
    main()
