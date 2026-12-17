# 🎬 YouTube Peak Clipper

A Python-based video automation tool that analyzes YouTube's **Most Replayed heatmap** to identify popular moments and automatically generates short video clips using FFmpeg.

Instead of manually searching through long videos, this tool detects replay peaks and creates clips around the most engaging moments.

## ✨ Features

- **YouTube Video Analysis:** Extracts video ID, title, and duration using `yt-dlp`.
- **Heatmap Extraction:** Uses Selenium and headless Chrome to extract YouTube's Most Replayed heatmap.
- **SVG Path Processing:** Parses heatmap SVG paths and converts them into usable data points.
- **Peak Detection:** Uses NumPy smoothing and peak detection to identify popular video moments.
- **Automatic Downloads:** Downloads videos using `yt-dlp` with retry and resume support.
- **Clip Generation:** Uses FFmpeg to automatically cut clips around detected peaks.
- **Customizable Settings:** Choose the number of clips and clip duration through command-line arguments.

## 🛠️ Technologies Used

- Python
- Selenium
- NumPy
- yt-dlp
- FFmpeg
- Google Chrome / ChromeDriver

## 📁 Project Structure

```text
youtube-peak-clipper/
│
├── peak_clipper.py
├── requirements.txt
│
└── output/
    ├── downloads/
    └── clips/
```

## ⚙️ Installation

### 1. Clone the repository

```bash
git clone YOUR_REPOSITORY_URL
cd youtube-peak-clipper
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Install FFmpeg

Download and install FFmpeg from:

https://ffmpeg.org/download.html

Make sure FFmpeg is accessible from your system PATH.

### 4. Set up Chrome

Install Google Chrome and ensure Selenium can access a compatible ChromeDriver.

## 🚀 Usage

Run the script using:

```bash
python peak_clipper.py "YOUTUBE_VIDEO_URL"
```

### Customize the number of clips

Generate 5 clips:

```bash
python peak_clipper.py "YOUTUBE_VIDEO_URL" --clips 5
```

### Customize clip duration

Generate 3 clips of 60 seconds each:

```bash
python peak_clipper.py "YOUTUBE_VIDEO_URL" --clips 3 --duration 60
```

## 🔄 How It Works

1. **Video Information:** Extracts the YouTube video ID, title, and duration.
2. **Heatmap Extraction:** Opens the video in headless Chrome and retrieves the Most Replayed heatmap SVG path.
3. **Data Processing:** Parses SVG coordinates and converts them into heatmap intensity samples.
4. **Peak Detection:** Smooths the heatmap data and identifies the highest replay peaks while avoiding nearby duplicates.
5. **Video Download:** Downloads the source video using `yt-dlp`.
6. **Clip Creation:** Uses FFmpeg to cut video segments around the detected peaks.
7. **Output:** Saves the generated clips inside the `output/clips/` directory.

## 📂 Output

After successful execution, generated files are saved in:

```text
output/
├── downloads/
│   └── downloaded_video.mp4
│
└── clips/
    ├── clip_1.mp4
    ├── clip_2.mp4
    └── clip_3.mp4
```

## 📌 Requirements

- Python 3.9+
- Google Chrome
- Compatible ChromeDriver
- FFmpeg
- Active internet connection

## ⚠️ Notes

- Heatmap extraction depends on YouTube's Most Replayed feature being available for the video.
- YouTube may change its page structure, which can affect heatmap extraction.
- The tool requires a successful heatmap extraction before generating clips.
- Video downloading and usage must comply with YouTube's Terms of Service and applicable copyright laws. Only process content you have permission to download and edit.

## 👨‍💻 Author

**Het Desai**

- GitHub: https://github.com/HetIsOnGithub
- Portfolio: https://effervescent-centaur-e7f89c.netlify.app/

---

⭐ If you find this project useful, consider giving the repository a star!
