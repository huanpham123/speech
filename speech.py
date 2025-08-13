from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import io
import speech_recognition as sr

app = Flask(__name__)
CORS(app)  # cho phép gọi từ domain khác (ESP32, web app...)

recognizer = sr.Recognizer()
# Tinh chỉnh nhận dạng tương đương với code gốc
recognizer.energy_threshold = 300
recognizer.pause_threshold = 0.5

@app.route("/")
def index():
    # phục vụ file HTML ở cùng thư mục
    return send_from_directory(".", "speech.html")

@app.route("/stt", methods=["POST"])
def stt():
    """
    Nhận audio WAV (PCM 16-bit, 16kHz/48kHz mono), trả về transcript tiếng Việt.
    Gửi theo từng chunk -> server xử lý độc lập, phù hợp Vercel serverless.
    """
    if "audio" not in request.files:
        return jsonify({"ok": False, "error": "Thiếu trường file 'audio'"}), 400

    file = request.files["audio"]
    data = file.read()

    if not data:
        return jsonify({"ok": False, "error": "File rỗng"}), 400

    try:
        # Đọc trực tiếp WAV từ bytes
        with sr.AudioFile(io.BytesIO(data)) as source:
            audio = recognizer.record(source)

        # dùng Google Web Speech API (free quota nhưng giới hạn; cần internet)
        text = recognizer.recognize_google(audio, language="vi-VN")
        return jsonify({"ok": True, "text": text})
    except sr.UnknownValueError:
        return jsonify({"ok": True, "text": ""})  # không nghe rõ -> text rỗng
    except sr.RequestError as e:
        # Lỗi tới dịch vụ nhận dạng
        return jsonify({"ok": False, "error": f"Speech service error: {e}"}), 503
    except Exception as e:
        return jsonify({"ok": False, "error": f"Server error: {e}"}), 500

if __name__ == "__main__":
    # Chạy local để test
    app.run(host="0.0.0.0", port=8000, debug=True)
