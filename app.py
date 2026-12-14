from flask import Flask, request, jsonify, Response, stream_with_context
from flask_cors import CORS
import yt_dlp
import requests
import os
import re

app = Flask(__name__)
CORS(app)

def clean_filename(title):
    return re.sub(r'[\\/*?:"<>|]', "", title)[:60] or "Social_by_Islam_Media"

@app.route('/download', methods=['POST'])
def get_media():
    data = request.json
    url = data.get('url')
    is_audio = data.get('isAudioOnly', False)
    
    if not url:
        return jsonify({'error': 'No URL provided'}), 400

    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'format': 'bestaudio[ext=m4a]/bestaudio/best' if is_audio else 'best[ext=mp4]/best',
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36'
        }
    }

    if os.path.exists('cookies.txt'):
        ydl_opts['cookiefile'] = 'cookies.txt'

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            direct_url = info.get('url')
            title = clean_filename(info.get('title', 'Social_by_Islam'))
            ext = 'mp3' if is_audio else 'mp4'
            
            # إنشاء رابط تنزيل إجباري يمر عبر السيرفر
            from urllib.parse import quote
            force_download_url = f"https://onrender.com{quote(direct_url)}&filename={quote(title + '.' + ext)}"
            
            return jsonify({
                'status': 'success',
                'title': title,
                'url': force_download_url
            })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/stream')
def stream_file():
    file_url = request.args.get('url')
    filename = request.args.get('filename', 'Social_by_Islam_media.mp4')
    
    req = requests.get(file_url, stream=True)
    headers = {
        'Content-Disposition': f'attachment; filename="{filename}"',
        'Content-Type': req.headers.get('Content-Type', 'application/octet-stream')
    }
    return Response(stream_with_context(req.iter_content(chunk_size=1024*256)), headers=headers)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)
