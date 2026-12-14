from flask import Flask, request, jsonify, send_file, after_this_request
from flask_cors import CORS
from urllib.parse import quote, parse_qs, urlparse
import yt_dlp
import requests
import os
import re
import uuid

app = Flask(__name__)
CORS(app)

USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36'

PIPED_INSTANCES = [
    "https://kavin.rocks",
    "https://tokhmi.xyz",
    "https://moomoo.me",
    "https://mha.fi"
]

def clean_filename(title):
    cleaned = re.sub(r'[^a-zA-Z0-9_\-\s]', "", str(title))[:40].strip()
    return cleaned if cleaned else "Social_by_Islam_Media"

def extract_yt_id(url):
    parsed = urlparse(url)
    if 'youtu.be' in parsed.netloc:
        return parsed.path.lstrip('/')
    if 'youtube.com' in parsed.netloc:
        if '/shorts/' in parsed.path:
            return parsed.path.split('/shorts/')[1].split('/')[0]
        return parse_qs(parsed.query).get('v', [None])[0]
    return None

@app.route('/', methods=['GET'])
def home():
    return "Social by Islam API is Running Fast!", 200

@app.route('/download', methods=['POST'])
def get_media():
    data = request.json or {}
    url = data.get('url')
    is_audio = data.get('isAudioOnly', False)
    
    if not url:
        return jsonify({'status': 'error', 'message': 'No URL provided'}), 400

    # 1. مسار يوتيوب المجاني عبر Piped API (بدون كوكيز وبدون أي حظر)
    if 'youtube.com' in url.lower() or 'youtu.be' in url.lower():
        video_id = extract_yt_id(url)
        if not video_id:
            return jsonify({'status': 'error', 'message': 'Invalid YouTube URL'}), 400
            
        for instance in PIPED_INSTANCES:
            try:
                res = requests.get(f"{instance}/streams/{video_id}", timeout=10).json()
                title = clean_filename(res.get('title', 'Social_by_Islam_YT'))
                
                if is_audio:
                    audios = res.get('audioStreams', [])
                    if audios:
                        best_audio = sorted(audios, key=lambda x: x.get('bitrate', 0), reverse=True)[0]
                        return jsonify({'status': 'success', 'title': title, 'url': best_audio['url']})
                else:
                    # جلب فيديو مدمج بالصوت (videoOnly == False) بصيغة MP4
                    videos = [v for v in res.get('videoStreams', []) if not v.get('videoOnly') and 'mp4' in v.get('mimeType', '')]
                    if videos:
                        best_video = sorted(videos, key=lambda x: int(re.sub(r'\D', '', x.get('quality', '0')) or 0), reverse=True)[0]
                        return jsonify({'status': 'success', 'title': title, 'url': best_video['url']})
            except Exception:
                continue
                
        return jsonify({'status': 'error', 'message': 'YouTube servers busy, try again'}), 503

    # 2. مسار تيك توك المضمون
    if 'tiktok.com' in url.lower():
        base_url = request.host_url.replace("http://", "https://").rstrip("/")
        mode = "audio" if is_audio else "video"
        final_url = f"{base_url}/direct_file?url={quote(url)}&mode={mode}"
        return jsonify({
            'status': 'success',
            'title': 'Social_by_Islam_TikTok',
            'url': final_url
        })

    # 3. مسار باقي المنصات (إنستغرام، فيسبوك، VK، تويتر...)
    format_selector = (
        'bestaudio[ext=m4a]/bestaudio/best'
        if is_audio
        else 'best[ext=mp4][vcodec!=none][acodec!=none]/best[vcodec!=none][acodec!=none]/best[vcodec!=none]'
    )

    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'format': format_selector,
        'http_headers': {'User-Agent': USER_AGENT}
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            direct_url = info.get('url')
            if not direct_url and 'entries' in info and info['entries']:
                direct_url = info['entries'][0].get('url')
            if not direct_url:
                return jsonify({'status': 'error', 'message': 'No direct stream URL found'}), 400
                
            title = clean_filename(info.get('title', 'Social_by_Islam'))
            return jsonify({
                'status': 'success',
                'title': title,
                'url': direct_url
            })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/direct_file')
def direct_file():
    url = request.args.get('url')
    mode = request.args.get('mode', 'video')
    if not url:
        return "Missing URL", 400

    file_id = str(uuid.uuid4())
    ext = 'm4a' if mode == 'audio' else 'mp4'
    out_path = f"/tmp/{file_id}.{ext}"

    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'outtmpl': out_path,
        'format': 'bestaudio[ext=m4a]/bestaudio/best' if mode == 'audio' else 'best[ext=mp4][vcodec!=none][acodec!=none]/best[vcodec!=none]',
        'http_headers': {'User-Agent': USER_AGENT}
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            title = clean_filename(info.get('title', 'Social_by_Islam'))

        @after_this_request
        def cleanup(response):
            try:
                if os.path.exists(out_path):
                    os.remove(out_path)
            except Exception:
                pass
            return response

        download_name = f"{title}.{'mp3' if mode == 'audio' else 'mp4'}"
        return send_file(out_path, as_attachment=True, download_name=download_name)
    except Exception as e:
        return str(e), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)
