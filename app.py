from flask import Flask, request, jsonify, Response, stream_with_context
from flask_cors import CORS
from urllib.parse import quote
import yt_dlp
import requests
import os
import re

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

    # إجبار جلب الصوت فقط في MP3، وإجبار جلب صورة + صوت (vcodec!=none) في MP4
    if is_audio:
        format_selector = 'bestaudio[ext=m4a]/bestaudio/best'
    else:
        format_selector = 'best[ext=mp4][vcodec!=none][acodec!=none]/best[vcodec!=none][acodec!=none]/best[vcodec!=none]'

    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'format': format_selector,
        'http_headers': {'User-Agent': USER_AGENT}
    }

    if os.path.exists('cookies.txt'):
        ydl_opts['cookiefile'] = 'cookies.txt'

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            direct_url = info.get('url')
            
            if not direct_url and 'entries' in info and info['entries']:
                direct_url = info['entries'][0].get('url')
                
            if not direct_url:
                return jsonify({'status': 'error', 'message': 'No direct stream URL found'}), 400
                
            title = clean_filename(info.get('title', 'Social_by_Islam'))
            ext = 'mp3' if is_audio else 'mp4'
            
            if 'tiktok.com' in url.lower() and not is_audio:
                base_url = request.host_url.replace("http://", "https://").rstrip("/")
                final_url = f"{base_url}/proxy?url={quote(direct_url)}&filename={quote(title + '.' + ext)}"
            else:
                final_url = direct_url
            
            return jsonify({
                'status': 'success',
                'title': title,
                'url': final_url
            })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/proxy')
def proxy_tiktok():
    file_url = request.args.get('url')
    filename = request.args.get('filename', 'Social_by_Islam.mp4')
    
    if not file_url:
        return "Missing URL", 400
        
    headers = {
        'User-Agent': USER_AGENT,
        'Referer': 'https://tiktok.com'
    }
    req = requests.get(file_url, headers=headers, stream=True, timeout=30)
    resp_headers = {
        'Content-Disposition': f'attachment; filename="{filename}"',
        'Content-Type': 'video/mp4'
    }
    return Response(stream_with_context(req.iter_content(chunk_size=1024*64)), headers=resp_headers)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)
