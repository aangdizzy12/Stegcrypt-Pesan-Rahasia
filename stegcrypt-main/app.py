from flask import Flask, render_template, request, redirect, send_file, flash, url_for, jsonify
from werkzeug.utils import secure_filename
from PIL import Image
import os
import io
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
from Crypto.Util.Padding import pad, unpad
import base64
import uuid
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'supersecretkey'

UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# ============================
# FILE FORMAT SUPPORT
# ============================
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'bmp', 'tiff', 'webp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# ============================
# UTILITY
# ============================
def text_to_bin(text):
    return ''.join(format(ord(c), '08b') for c in text)

def bin_to_text(binary):
    if len(binary) % 8 != 0:
        binary = binary[:-(len(binary) % 8)]
    chars = [binary[i:i+8] for i in range(0, len(binary), 8)]
    return ''.join([chr(int(b, 2)) for b in chars])

# AES Encrypt
def aes_encrypt(message, key):
    key = key.encode('utf-8')
    key = key[:16].ljust(16, b'\0')
    cipher = AES.new(key, AES.MODE_CBC)
    ct_bytes = cipher.encrypt(pad(message.encode('utf-8'), AES.block_size))
    return base64.b64encode(cipher.iv + ct_bytes).decode('utf-8')

# AES Decrypt
def aes_decrypt(ciphertext, key):
    key = key.encode('utf-8')
    key = key[:16].ljust(16, b'\0')
    data = base64.b64decode(ciphertext)
    iv = data[:16]
    ct = data[16:]
    cipher = AES.new(key, AES.MODE_CBC, iv)
    return unpad(cipher.decrypt(ct), AES.block_size).decode('utf-8')


# ============================
# LSB STEGANOGRAFI
# ============================
def encode_message(img, message):
    binary_msg = text_to_bin(message) + '1111111111111110'
    pixels = list(img.getdata())

    if len(binary_msg) > len(pixels) * 3:
        return None

    encoded_pixels = []
    data_index = 0

    for pixel in pixels:
        r, g, b = pixel

        if data_index < len(binary_msg):
            r = (r & ~1) | int(binary_msg[data_index])
            data_index += 1

        if data_index < len(binary_msg):
            g = (g & ~1) | int(binary_msg[data_index])
            data_index += 1

        if data_index < len(binary_msg):
            b = (b & ~1) | int(binary_msg[data_index])
            data_index += 1

        encoded_pixels.append((r, g, b))

    img.putdata(encoded_pixels)
    return img


def decode_message(img):
    pixels = list(img.getdata())
    binary_data = ''

    for pixel in pixels:
        for color in pixel[:3]:
            binary_data += str(color & 1)

    end_marker = '1111111111111110'
    end_index = binary_data.find(end_marker)

    if end_index == -1:
        return None

    return bin_to_text(binary_data[:end_index])


# ============================
# ROUTES
# ============================
@app.route('/')
def chat():
    return render_template('chat.html')


@app.route('/download/<filename>')
def download_file(filename):
    path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if os.path.exists(path):
        return send_file(path, as_attachment=True)
    return "File not found", 404


# ============================
# API ENCRYPT
# ============================
@app.route('/api/encrypt', methods=['POST'])
def api_encrypt():
    image = request.files.get('image')
    message = request.form.get('message', '')
    key = request.form.get('key', '')

    if not image or not message or not key:
        return jsonify({"status": "error", "message": "Gambar, pesan, dan kunci wajib diisi."}), 400

    # FORMAT FIX
    if not allowed_file(image.filename):
        return jsonify({"status": "error", "message": "Format tidak didukung. Gunakan PNG/JPG/JPEG/BMP/WEBP/TIFF."}), 400

    try:
        img = Image.open(image).convert('RGB')
    except:
        return jsonify({"status": "error", "message": "Gagal membuka gambar."}), 400

    encrypted_message = aes_encrypt(message, key)
    encoded_img = encode_message(img.copy(), encrypted_message)

    if encoded_img is None:
        return jsonify({"status": "error", "message": "Pesan terlalu panjang untuk gambar ini."}), 400

    unique_name = f"encoded_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:8]}.png"
    output_path = os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(unique_name))
    encoded_img.save(output_path)

    download_url = url_for('download_file', filename=os.path.basename(output_path))

    return jsonify({"status": "success", "message": "Pesan berhasil disisipkan.", "download_url": download_url})


# ============================
# API DECRYPT
# ============================
@app.route('/api/decrypt', methods=['POST'])
def api_decrypt():
    image = request.files.get('image')
    key = request.form.get('key', '')

    if not image or not key:
        return jsonify({"status": "error", "message": "Gambar dan kunci wajib diisi."}), 400

    if not allowed_file(image.filename):
        return jsonify({"status": "error", "message": "Format tidak didukung. Gunakan PNG/JPG/JPEG/BMP/WEBP/TIFF."}), 400

    try:
        img = Image.open(image).convert('RGB')
    except:
        return jsonify({"status": "error", "message": "Gagal membuka gambar."}), 400

    encrypted_message = decode_message(img)

    if encrypted_message is None:
        return jsonify({"status": "error", "message": "Tidak ditemukan pesan rahasia pada gambar ini."}), 400

    try:
        decrypted_message = aes_decrypt(encrypted_message, key)
    except:
        return jsonify({"status": "error", "message": "Gagal mendekripsi pesan. Kunci salah."}), 400

    return jsonify({"status": "success", "message": "Pesan berhasil didekripsi.", "decrypted": decrypted_message})


# ============================
# RUN
# ============================
if __name__ == '__main__':
    app.run(debug=True)
