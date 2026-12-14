from flask import Flask, request, jsonify, send_file, after_this_request
from flask_cors import CORS
from urllib.parse import quote
from pytubefix import YouTube
import yt_dlp
import os
import re
import uuid

app = Flask(__name__)
CORS(app)

USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36'

def clean_filename(title):
    cleaned = re.sub(r'[^a-zA-Z0-9_\-\s]', "", str(title))[:40].strip()
    return cleaned if cleaned else "Social_by_Islam_Media"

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

    # 1. مسار يوتيوب وتيك توك عبر التنزيل المباشر من السيرفر لتجنب حظر 403 على الهاتف
    if any(domain in url.lower() for domain in ['youtube.com', 'youtu.be', 'tiktok.com']):
        base_url = request.host_url.replace("http://", "https://").rstrip("/")
        mode = "audio" if is_audio else "video"
        final_url = f"{base_url}/direct_file?url={quote(url)}&mode={mode}"
        return jsonify({
            'status': 'success',
            'title': 'Social_by_Islam_Media',
            'url': final_url
        })

    # 2. مسار باقي المنصات (إنستغرام، فيسبوك، VK، تويتر...)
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
    out_filename = f"{file_id}.{ext}"
    out_path = f"/tmp/{out_filename}"

    try:
        # معالجة يوتيوب عبر pytubefix داخل السيرفر (نفس IP السيرفر لتجنب 403)
        if 'youtube.com' in url.lower() or 'youtu.be' in url.lower():
            try:
                yt = YouTube(url, client='IOS')
            except Exception:
                yt = YouTube(url, client='ANDROID')

            title = clean_filename(yt.title)
            if mode == 'audio':
                stream = yt.streams.get_audio_only()
            else:
                stream = yt.streams.filter(progressive=True, file_extension='mp4').order_by('resolution').desc().first()

            if not stream:
                return "No playable YouTube stream found", 400

            stream.download(output_path="/tmp", filename=out_filename)
        else:
            # معالجة تيك توك عبر yt-dlp داخل السيرفر
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'outtmpl': out_path,
                'format': 'bestaudio[ext=m4a]/bestaudio/best' if mode == 'audio' else 'best[ext=mp4][vcodec!=none][acodec!=none]/best[vcodec!=none]',
                'http_headers': {'User-Agent': USER_AGENT}
            }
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

