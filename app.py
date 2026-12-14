from flask import Flask, request, jsonify
from flask_cors import CORS
import yt_dlp
import os
import re

app = Flask(__name__)
CORS(app)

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

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)
