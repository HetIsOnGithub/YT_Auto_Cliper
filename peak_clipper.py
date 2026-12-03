# peak_clipper.py

import argparse
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import yt_dlp
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait


OUTPUT_DIR = Path("output")
DOWNLOAD_DIR = OUTPUT_DIR / "downloads"
CLIPS_DIR = OUTPUT_DIR / "clips"


def run_command(command):
    """Run a command and raise an error if it fails."""
    subprocess.run(command, check=True)


def get_video_id(url):
    """Extract YouTube video ID using yt-dlp."""
    with yt_dlp.YoutubeDL({"quiet": True}) as ydl:
        info = ydl.extract_info(url, download=False)
        return info["id"], info["duration"], info["title"]


def get_heatmap(url):
    import re
    import time
    import math

    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--window-size=1920,1080")

    driver = webdriver.Chrome(options=options)

    # SVG path parser: supports M, L, H, V, C, S, Q, T and Z.
    def parse_svg_path(path_data):
        tokens = re.findall(
            r"[MmLlHhVvCcSsQqTtZzAa]|"
            r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?",
            path_data
        )

        points = []
        i = 0
        cmd = None
        x, y = 0.0, 0.0
        start_x, start_y = 0.0, 0.0
        last_c = None
        last_q = None

        def is_command(t):
            return bool(re.fullmatch(r"[A-Za-z]", t))

        def get_nums(count):
            nonlocal i
            if i + count > len(tokens):
                return None
            if any(is_command(t) for t in tokens[i:i + count]):
                return None
            vals = list(map(float, tokens[i:i + count]))
            i += count
            return vals

        def add_point(px, py):
            points.append((px, py))

        while i < len(tokens):
            if is_command(tokens[i]):
                cmd = tokens[i]
                i += 1

                if cmd in ("Z", "z"):
                    x, y = start_x, start_y
                    add_point(x, y)
                    last_c = last_q = None
                    cmd = None
                    continue

            if cmd is None:
                continue

            relative = cmd.islower()
            upper = cmd.upper()

            if upper == "M":
                vals = get_nums(2)
                if vals is None:
                    continue
                nx, ny = vals
                if relative:
                    nx += x
                    ny += y
                x, y = nx, ny
                start_x, start_y = x, y
                add_point(x, y)
                last_c = last_q = None
                # SVG treats subsequent pairs after M as L.
                cmd = "l" if relative else "L"

            elif upper == "L":
                vals = get_nums(2)
                if vals is None:
                    continue
                nx, ny = vals
                if relative:
                    nx += x
                    ny += y
                x, y = nx, ny
                add_point(x, y)
                last_c = last_q = None

            elif upper == "H":
                vals = get_nums(1)
                if vals is None:
                    continue
                nx = vals[0] + (x if relative else 0)
                x = nx
                add_point(x, y)
                last_c = last_q = None

            elif upper == "V":
                vals = get_nums(1)
                if vals is None:
                    continue
                ny = vals[0] + (y if relative else 0)
                y = ny
                add_point(x, y)
                last_c = last_q = None

            elif upper == "C":
                vals = get_nums(6)
                if vals is None:
                    continue

                x1, y1, x2, y2, x3, y3 = vals
                if relative:
                    x1 += x; y1 += y
                    x2 += x; y2 += y
                    x3 += x; y3 += y

                x0, y0 = x, y

                # Sample the cubic curve for better peak detection.
                for step in range(1, 13):
                    t = step / 12
                    mt = 1 - t
                    px = (mt**3 * x0 +
                          3 * mt**2 * t * x1 +
                          3 * mt * t**2 * x2 +
                          t**3 * x3)
                    py = (mt**3 * y0 +
                          3 * mt**2 * t * y1 +
                          3 * mt * t**2 * y2 +
                          t**3 * y3)
                    add_point(px, py)

                x, y = x3, y3
                last_c = (x2, y2)
                last_q = None

            elif upper == "S":
                vals = get_nums(4)
                if vals is None:
                    continue

                x2, y2, x3, y3 = vals
                if relative:
                    x2 += x; y2 += y
                    x3 += x; y3 += y

                if last_c:
                    x1 = 2 * x - last_c[0]
                    y1 = 2 * y - last_c[1]
                else:
                    x1, y1 = x, y

                x0, y0 = x, y
                for step in range(1, 13):
                    t = step / 12
                    mt = 1 - t
                    px = (mt**3 * x0 +
                          3 * mt**2 * t * x1 +
                          3 * mt * t**2 * x2 +
                          t**3 * x3)
                    py = (mt**3 * y0 +
                          3 * mt**2 * t * y1 +
                          3 * mt * t**2 * y2 +
                          t**3 * y3)
                    add_point(px, py)

                x, y = x3, y3
                last_c = (x2, y2)
                last_q = None

            elif upper == "Q":
                vals = get_nums(4)
                if vals is None:
                    continue

                x1, y1, x2, y2 = vals
                if relative:
                    x1 += x; y1 += y
                    x2 += x; y2 += y

                x0, y0 = x, y
                for step in range(1, 13):
                    t = step / 12
                    mt = 1 - t
                    px = mt**2 * x0 + 2 * mt * t * x1 + t**2 * x2
                    py = mt**2 * y0 + 2 * mt * t * y1 + t**2 * y2
                    add_point(px, py)

                x, y = x2, y2
                last_q = (x1, y1)
                last_c = None

            elif upper == "T":
                vals = get_nums(2)
                if vals is None:
                    continue

                x2, y2 = vals
                if relative:
                    x2 += x; y2 += y

                if last_q:
                    x1 = 2 * x - last_q[0]
                    y1 = 2 * y - last_q[1]
                else:
                    x1, y1 = x, y

                x0, y0 = x, y
                for step in range(1, 13):
                    t = step / 12
                    mt = 1 - t
                    px = mt**2 * x0 + 2 * mt * t * x1 + t**2 * x2
                    py = mt**2 * y0 + 2 * mt * t * y1 + t**2 * y2
                    add_point(px, py)

                x, y = x2, y2
                last_q = (x1, y1)
                last_c = None

            elif upper == "A":
                # Arc command: skip safely to its endpoint.
                vals = get_nums(7)
                if vals is None:
                    continue
                nx, ny = vals[5], vals[6]
                if relative:
                    nx += x
                    ny += y
                x, y = nx, ny
                add_point(x, y)
                last_c = last_q = None

            else:
                # Unsupported command: stop rather than corrupt data.
                break

        return points

    try:
        driver.get(url)

        print("Waiting for YouTube player and heatmap...")

        selectors = [
            "path.ytp-modern-heat-map",
            "svg.ytp-heat-map-svg path",
            "path.ytp-heat-map-path",
        ]

        svg_path = None

        for attempt in range(4):
            print(f"Heatmap check {attempt + 1}/4...")

            try:
                WebDriverWait(driver, 20).until(
                    lambda d: d.execute_script(
                        "return document.querySelector('video') !== null;"
                    )
                )

                for selector in selectors:
                    try:
                        result = WebDriverWait(driver, 8).until(
                            lambda d: d.execute_script("""
                                const el = document.querySelector(arguments[0]);
                                if (!el) return null;
                                const path = el.getAttribute('d');
                                if (!path || path.length < 50) return null;
                                return path;
                            """, selector)
                        )

                        if result:
                            svg_path = result
                            print(f"Graph found using: {selector}")
                            break

                    except Exception:
                        continue

                if svg_path:
                    break

            except Exception as e:
                print(f"Attempt failed: {e}")

            if attempt < 3:
                print("Reloading YouTube player...")
                driver.refresh()
                time.sleep(3)

        if not svg_path:
            diagnostic = driver.execute_script("""
                return Array.from(
                    document.querySelectorAll(
                        '[class*="heat-map"], [class*="heatmap"]'
                    )
                ).map(el => ({
                    tag: el.tagName,
                    className: el.getAttribute('class'),
                    path: el.getAttribute('d')
                }));
            """)
            print("\nHeatmap diagnostics:")
            print(diagnostic)

            raise RuntimeError(
                "Could not find a loaded Most Replayed graph."
            )

        # Parse the SVG path.
        points = parse_svg_path(svg_path)

        if len(points) < 20:
            raise RuntimeError(
                f"SVG path parsed, but only {len(points)} points found."
            )

        print(f"Parsed {len(points)} SVG points.")

        # Determine graph dimensions from the parsed points.
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]

        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)

        if max_x <= min_x or max_y <= min_y:
            raise RuntimeError("Invalid heatmap graph dimensions.")

        # Build 100 evenly spaced heatmap samples.
        sample_count = 100
        buckets = [[] for _ in range(sample_count)]

        for px, py in points:
            if min_x <= px <= max_x:
                idx = int((px - min_x) / (max_x - min_x) *
                          (sample_count - 1))
                idx = max(0, min(sample_count - 1, idx))
                buckets[idx].append(py)

        heatmap = []

        for idx, bucket in enumerate(buckets):
            if bucket:
                # The upper edge of the graph represents stronger replay.
                top_y = min(bucket)
                intensity = (max_y - top_y) / (max_y - min_y)
                intensity = max(0.0, min(1.0, intensity))

                timestamp_ratio = idx / (sample_count - 1)
                heatmap.append((timestamp_ratio, intensity))

        if len(heatmap) < 10:
            raise RuntimeError(
                f"Graph found but parsing failed. "
                f"Only {len(heatmap)} samples extracted."
            )

        print(f"Successfully extracted {len(heatmap)} samples.")

        return heatmap

    finally:
        driver.quit()



def find_peaks(heatmap, duration, clip_length=40, top_n=3):
    """Rank local heatmap peaks while avoiding nearby duplicate peaks."""

    x_values = np.array([x for x, _ in heatmap])
    y_values = np.array([y for _, y in heatmap])

    times = x_values * duration

    # Smooth the curve slightly to reduce noisy neighboring peaks.
    kernel = np.array([1, 2, 3, 2, 1], dtype=float)
    kernel /= kernel.sum()

    smoothed = np.convolve(y_values, kernel, mode="same")

    candidates = []

    for i in range(1, len(smoothed) - 1):
        if (
            smoothed[i] >= smoothed[i - 1]
            and smoothed[i] >= smoothed[i + 1]
        ):
            candidates.append(
                (float(times[i]), float(smoothed[i]))
            )

    candidates.sort(key=lambda p: p[1], reverse=True)

    selected = []
    min_separation = clip_length * 0.75

    for peak_time, score in candidates:
        if all(
            abs(peak_time - existing_time) >= min_separation
            for existing_time, _ in selected
        ):
            selected.append((peak_time, score))

        if len(selected) >= top_n:
            break

    return selected


def download_video(url, video_id):
    """Download video using yt-dlp."""
    DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

    output_template = str(DOWNLOAD_DIR / f"{video_id}.%(ext)s")

    options = {
    "format": "bestvideo+bestaudio/best",
    "merge_output_format": "mp4",
    "outtmpl": output_template,
    "quiet": False,

    # Network retry settings
    "retries": 10,
    "fragment_retries": 10,
    "extractor_retries": 5,
    "file_access_retries": 5,

    # Retry delay
    "retry_sleep": {
        "http": 5,
        "fragment": 5,
        "extractor": 3,
    },

    # Keep downloads resumable
    "continuedl": True,

    # Avoid too many simultaneous requests
    "concurrent_fragment_downloads": 1,
}

    with yt_dlp.YoutubeDL(options) as ydl:
        ydl.download([url])

    # Find the downloaded file.
    files = list(DOWNLOAD_DIR.glob(f"{video_id}.*"))
    files = [
        f for f in files
        if f.suffix.lower() not in (".part", ".json")
    ]

    if not files:
        raise FileNotFoundError("Downloaded video file not found.")

    return files[0]


def format_time(seconds):
    return time.strftime("%H:%M:%S", time.gmtime(seconds))


def cut_clip(video_path, start, end, clip_number):
    """Cut a clip using FFmpeg."""
    CLIPS_DIR.mkdir(parents=True, exist_ok=True)

    output_path = CLIPS_DIR / f"clip_{clip_number}.mp4"

    command = [
        "ffmpeg",
        "-y",
        "-ss", str(start),
        "-i", str(video_path),
        "-t", str(end - start),
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        "-c:a", "aac",
        "-movflags", "+faststart",
        str(output_path),
    ]

    run_command(command)
    return output_path


def main():
    parser = argparse.ArgumentParser(
        description="Find YouTube Most Replayed peaks and create clips."
    )

    parser.add_argument("url", help="YouTube video URL")
    parser.add_argument("--clips", type=int, default=3)
    parser.add_argument("--duration", type=int, default=40)
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(exist_ok=True)

    print("\n🔎 Reading video information...")
    video_id, video_duration, title = get_video_id(args.url)

    print(f"🎬 Title: {title}")
    print(f"⏱️ Duration: {video_duration:.0f} seconds")

    print("\n📈 Extracting Most Replayed heatmap...")
    heatmap = get_heatmap(args.url)

    print(f"✓ Found {len(heatmap)} heatmap samples")

    peaks = find_peaks(
        heatmap,
        video_duration,
        clip_length=args.duration,
        top_n=args.clips
    )

    if not peaks:
        raise RuntimeError("No usable replay peaks detected.")

    print("\n🔥 Top replay moments:")

    for index, (peak_time, score) in enumerate(peaks, start=1):
        print(
            f"{index}. {format_time(peak_time)} "
            f"(score: {score:.2f})"
        )

    print("\n⬇️ Downloading video...")
    video_file = download_video(args.url, video_id)

    print("\n✂️ Cutting clips...")

    for index, (peak_time, score) in enumerate(peaks, start=1):
        start = max(0, peak_time - args.duration / 2)
        end = min(video_duration, start + args.duration)

        print(
            f"Creating clip {index}: "
            f"{format_time(start)} → {format_time(end)}"
        )

        output = cut_clip(video_file, start, end, index)
        print(f"✓ Saved: {output}")

    print("\n🎉 All done!")
    print(f"Your clips are saved in: {CLIPS_DIR.resolve()}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nCancelled.")
    except Exception as exc:
        print(f"\n❌ Error: {exc}")
        sys.exit(1)