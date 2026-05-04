"""
Mantra Count Video Generator
Usage: python generate_mantra_videos.py <input.mp4> <counts>
Example: python generate_mantra_videos.py mantra.mp4 3,6,9,18,27
"""

import subprocess
import sys
import os
import tempfile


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


def generate_video(input_path: str, count: int, output_path: str):
    """Concatenate input_path N times into output_path using ffmpeg concat filter."""
    # Build the concat filter: N identical inputs, each trimmed to full duration
    # Using the concat demuxer (list file) for seamless join with no re-encode needed
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".txt", delete=False, encoding="utf-8"
    ) as f:
        list_file = f.name
        # ffmpeg concat demuxer needs absolute or relative-safe paths
        abs_input = os.path.abspath(input_path)
        for _ in range(count):
            # 'safe 0' allows absolute paths
            f.write(f"file '{abs_input}'\n")

    try:
        cmd = [
            "ffmpeg",
            "-y",                  # overwrite output without asking
            "-f", "concat",
            "-safe", "0",          # allow absolute paths in the list file
            "-i", list_file,
            "-c", "copy",          # stream copy — no re-encode, fast & lossless
            output_path,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"  ffmpeg error:\n{result.stderr}")
            return False
        return True
    finally:
        os.unlink(list_file)


def main():
    if len(sys.argv) != 3:
        print("Usage: python generate_mantra_videos.py <input.mp4> <counts>")
        print("Example: python generate_mantra_videos.py mantra.mp4 3,6,9,18,27")
        sys.exit(1)

    input_path = sys.argv[1]
    counts_arg = sys.argv[2]

    if not os.path.isfile(input_path):
        print(f"ERROR: Input file not found: {input_path}")
        sys.exit(1)

    try:
        counts = [int(c.strip()) for c in counts_arg.split(",")]
    except ValueError:
        print(f"ERROR: Invalid counts '{counts_arg}'. Provide comma-separated integers.")
        sys.exit(1)

    if any(c < 1 for c in counts):
        print("ERROR: All counts must be >= 1")
        sys.exit(1)

    check_ffmpeg()

    base, ext = os.path.splitext(input_path)
    # Put outputs in same directory as input
    out_dir = os.path.dirname(os.path.abspath(input_path))
    base_name = os.path.basename(base)

    print(f"Input : {input_path}")
    print(f"Counts: {counts}")
    print(f"Output dir: {out_dir}")
    print()

    for count in counts:
        output_path = os.path.join(out_dir, f"{base_name}_{count}{ext}")
        print(f"  [{count}x] -> {output_path} ...", end=" ", flush=True)
        ok = generate_video(input_path, count, output_path)
        if ok:
            size_mb = os.path.getsize(output_path) / (1024 * 1024)
            print(f"done ({size_mb:.1f} MB)")
        else:
            print("FAILED")

    print("\nAll done.")


if __name__ == "__main__":
    main()
