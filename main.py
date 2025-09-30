import pyperclip
import subprocess
import time
import re
import csv
import os
from urllib.parse import urlparse, parse_qs, urlunparse, urlencode  # new import

# Regex for YouTube and YouTube Music URLs
YOUTUBE_URL_RE = re.compile(r"(https?://)?(www\.|music\.)?(youtube\.com|youtu\.be)/\S+")

CSV_LOG = "downloads.csv"
AUDIO_FOLDER = "audios"
last_clip = ""

# Ensure the audios folder exists
if not os.path.exists(AUDIO_FOLDER):
    os.makedirs(AUDIO_FOLDER)

# Create the CSV log file with headers if it doesn't exist
if not os.path.exists(CSV_LOG):
    with open(CSV_LOG, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["Title", "URL", "Status", "Duration"])

def is_youtube_url(text):
    return bool(YOUTUBE_URL_RE.search(text))

def get_video_info(url):
    try:
        result = subprocess.run(
            ["yt-dlp", "--print", "%(title)s|%(duration_string)s", url],
            capture_output=True, text=True, check=True
        )
        output = result.stdout.strip()
        title, duration = output.split("|", 1)
        return title.strip(), duration.strip()
    except Exception:
        return None, None

def log_result(title, url, status, duration):
    with open(CSV_LOG, mode='a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([title or "N/A", url, status, duration or "N/A"])

def clean_url(url):
    parsed = urlparse(url)
    query = parse_qs(parsed.query)
    if "list" in query:
        del query["list"]
    new_query = urlencode(query, doseq=True)
    return urlunparse((parsed.scheme, parsed.netloc, parsed.path, parsed.params, new_query, parsed.fragment))

def download_mp3(url):
    url = clean_url(url)  # Remove playlist parameters from the URL
    title, duration = get_video_info(url)
    if not title:
        log_result("Unknown", url, "Info fetch failed", "")
        return

    try:
        # Build command string with --no-playlist to prevent downloading playlists.
        cmd = f'yt-dlp --no-playlist -x --audio-format mp3 -o "{os.path.join(AUDIO_FOLDER, "%(title)s.%(ext)s")}" "{url}"'
        print("Executing:", cmd)
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            check=True,
            timeout=16  # seconds, adjust as necessary
        )
        print(f"yt-dlp output: {result.stdout}")
        log_result(title, url, "Success", duration)
    except subprocess.TimeoutExpired:
        print("Error: yt-dlp timed out")
        log_result(title, url, "Timeout", duration)
    except subprocess.CalledProcessError as e:
        print(f"Error: yt-dlp failed with return code {e.returncode}")
        print(f"Output: {e.output}")
        print(f"Error Output: {e.stderr}")
        log_result(title, url, "Download failed", duration)
    except Exception as e:
        print(f"Unexpected error: {e}")

print("📋 Clipboard watcher running (no terminal output, logging to downloads.csv)...")
pyperclip.copy("")  # clear clipboard

while True:
    try:
        clip = pyperclip.paste().strip()
        if clip and clip != last_clip:
            last_clip = clip
            if is_youtube_url(clip):
                download_mp3(clip)
        time.sleep(2)
    except KeyboardInterrupt:
        print("🛑 Stopped.")
        break
