from flask import Flask, request, jsonify, send_from_directory, Response
import os
import sys
import socket
import webbrowser
import threading
import subprocess
import platform
import io

app = Flask(__name__)

# مسار الموارد المدمجة (index.html) ومكان حفظ الملفات جنب الـ EXE
if getattr(sys, 'frozen', False):
    RESOURCE_DIR = sys._MEIPASS
    APP_DIR = os.path.dirname(sys.executable)
else:
    RESOURCE_DIR = os.path.dirname(os.path.abspath(__file__))
    APP_DIR = RESOURCE_DIR

UPLOAD_FOLDER = os.path.join(APP_DIR, 'Shared_Files')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

clipboard_messages = []

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

@app.route('/')
def index():
    with open(os.path.join(RESOURCE_DIR, 'index.html'), 'r', encoding='utf-8') as f:
        return f.read()

@app.route('/manifest.json')
def manifest():
    return jsonify({
        "name": "Gado LocalLink",
        "short_name": "LocalLink",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#0b0f19",
        "theme_color": "#3b82f6",
        "icons": []
    })

@app.route('/api/info')
def info():
    ip = get_local_ip()
    return jsonify({
        "ip": ip,
        "port": 5000,
        "url": f"http://{ip}:5000",
        "folder": UPLOAD_FOLDER
    })

@app.route('/api/qr')
def qr_code():
    ip = get_local_ip()
    url = f"http://{ip}:5000"
    try:
        import qrcode
        img = qrcode.make(url)
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        buf.seek(0)
        return Response(buf.getvalue(), mimetype='image/png')
    except Exception:
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" width="160" height="160" viewBox="0 0 160 160">'
            '<rect width="160" height="160" fill="#ffffff" rx="12"/>'
            '<text x="80" y="72" font-family="sans-serif" font-size="11" fill="#0f172a" text-anchor="middle" font-weight="bold">QR Offline</text>'
            '<text x="80" y="92" font-family="sans-serif" font-size="10" fill="#334155" text-anchor="middle">apt install python3-qrcode</text>'
            '</svg>'
        )
        return Response(svg, mimetype='image/svg+xml')

@app.route('/api/open-folder', methods=['POST'])
def open_folder():
    try:
        system = platform.system()
        if system == "Windows":
            os.startfile(UPLOAD_FOLDER)
        elif system == "Darwin":
            subprocess.Popen(["open", UPLOAD_FOLDER])
        else:
            subprocess.Popen(["xdg-open", UPLOAD_FOLDER])
        return jsonify({"status": "ok"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

def get_file_category(name):
    ext = os.path.splitext(name)[1].lower()
    if ext in {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp', '.svg'}:
        return 'images'
    if ext in {'.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.txt'}:
        return 'docs'
    if ext in {'.mp4', '.mkv', '.avi', '.mov', '.webm'}:
        return 'video'
    if ext in {'.zip', '.rar', '.7z', '.tar', '.gz'}:
        return 'archive'
    return 'other'

@app.route('/api/files', methods=['GET'])
def list_files():
    files = []
    for name in sorted(os.listdir(UPLOAD_FOLDER)):
        path = os.path.join(UPLOAD_FOLDER, name)
        if os.path.isfile(path):
            size = os.path.getsize(path)
            if size < 1024:
                size_str = f"{size} B"
            elif size < 1024 * 1024:
                size_str = f"{round(size / 1024, 1)} KB"
            else:
                size_str = f"{round(size / (1024 * 1024), 2)} MB"
            ext = os.path.splitext(name)[1].lower()
            files.append({
                "name": name,
                "size": size_str,
                "category": get_file_category(name),
                "previewable": ext in {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.pdf'}
            })
    return jsonify(files)

@app.route('/api/upload', methods=['POST'])
def upload():
    if 'file' not in request.files:
        return jsonify({"error": "لا يوجد ملف"}), 400
    uploaded = request.files.getlist('file')
    for f in uploaded:
        if f.filename:
            safe_name = os.path.basename(f.filename)
            f.save(os.path.join(UPLOAD_FOLDER, safe_name))
    return jsonify({"status": "ok"})

@app.route('/api/download/<path:filename>')
def download(filename):
    return send_from_directory(UPLOAD_FOLDER, filename, as_attachment=True)

@app.route('/api/preview/<path:filename>')
def preview(filename):
    return send_from_directory(UPLOAD_FOLDER, filename, as_attachment=False)

@app.route('/api/delete/<path:filename>', methods=['DELETE'])
def delete_file(filename):
    path = os.path.join(UPLOAD_FOLDER, os.path.basename(filename))
    if os.path.exists(path):
        os.remove(path)
        return jsonify({"status": "ok"})
    return jsonify({"status": "not_found"}), 404

@app.route('/api/clipboard', methods=['GET', 'POST'])
def clipboard():
    if request.method == 'POST':
        data = request.get_json() or {}
        text = data.get('text', '').strip()
        if text:
            clipboard_messages.insert(0, text)
            if len(clipboard_messages) > 40:
                clipboard_messages.pop()
        return jsonify({"status": "ok"})
    return jsonify(clipboard_messages)

def open_browser():
    webbrowser.open("http://127.0.0.1:5000")

if __name__ == '__main__':
    ip = get_local_ip()
    print(f"\n✅ Gado LocalLink v2 شغال الآن")
    print(f"💻 الكمبيوتر: http://127.0.0.1:5000")
    print(f"📱 الموبايل/التابلت: http://{ip}:5000")
    print(f"📂 مجلد الملفات المشتركة: {UPLOAD_FOLDER}\n")
    threading.Timer(1.0, open_browser).start()
    app.run(host='0.0.0.0', port=5000, debug=False)
