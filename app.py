from flask import Flask, request, jsonify, Response, stream_with_context, redirect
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
    cleaned = re.sub(r'[\\/*?:"<>|]', "", str(title))[:50].strip()
    return cleaned if cleaned else "Social_by_Islam_Media"

@app.route('/download', methods=['POST'])
def get_media():
    data = request.json or {}
    url = data.get('url')
    is_audio = data.get('isAudioOnly', False)
    
    if not url:
        return jsonify({'status': 'error', 'message': 'No URL provided'}), 400

    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'format': 'bestaudio[ext=m4a]/bestaudio/best' if is_audio else 'best[ext=mp4]/best',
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
            
            server_domain = "https://" + "https://onrender.com"
            force_download_url = f"{server_domain}/stream?url={quote(direct_url)}&filename={quote(title + '.' + ext)}"
            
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
    
    if not file_url:
        return "Missing URL", 400
        
    try:
        req = requests.get(file_url, headers={'User-Agent': USER_AGENT}, stream=True, timeout=15)
        if req.status_code != 200:
            return redirect(file_url)
            
        safe_filename = filename.encode('ascii', 'ignore').decode('ascii') or 'Social_by_Islam_media.mp4'
        headers = {
            'Content-Disposition': f'attachment; filename="{safe_filename}"',
            'Content-Type': req.headers.get('Content-Type', 'application/octet-stream')
        }
        return Response(stream_with_context(req.iter_content(chunk_size=1024*128)), headers=headers)
    except Exception:
        return redirect(file_url)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)
