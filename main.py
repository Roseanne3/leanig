from flask import Flask, render_template_string, request
import os
import google.generativeai as genai

app = Flask(__name__)

# --- ตั้งค่า AI ---
try:
    api_key = os.environ.get('GEMINI_API_KEY')
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-1.5-flash')
except Exception as e:
    print(f"⚠️ ตั้งค่า API ไม่สำเร็จ: {e}")

# --- หน้าตาเว็บ (Responsive Design สำหรับมือถือ) ---
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="th">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Quiz Generator</title>
    <style>
        :root { --primary: #007bff; --bg: #f4f7f6; }
        body { font-family: 'Inter', sans-serif; background: var(--bg); margin: 0; padding: 15px; }
        .card { background: white; padding: 20px; border-radius: 12px; box-shadow: 0 4px 12px rgba(0,0,0,0.1); max-width: 600px; margin: auto; }
        h2 { color: #333; text-align: center; margin-top: 0; }
        label { display: block; margin: 12px 0 5px; font-weight: 600; font-size: 14px; }
        select, input { width: 100%; padding: 12px; border: 1px solid #ddd; border-radius: 8px; font-size: 16px; box-sizing: border-box; }
        button { width: 100%; padding: 15px; background: var(--primary); color: white; border: none; border-radius: 8px; font-size: 16px; font-weight: bold; margin-top: 20px; cursor: pointer; transition: 0.3s; }
        button:active { transform: scale(0.98); }
        .loading { display: none; text-align: center; margin-top: 15px; color: #666; font-style: italic; }
        .result-box { margin-top: 25px; padding: 15px; background: #fff; border-top: 4px solid var(--primary); border-radius: 8px; line-height: 1.6; }
        pre { white-space: pre-wrap; word-wrap: break-word; font-family: inherit; font-size: 15px; }
    </style>
</head>
<body>
    <div class="card">
        <h2>🧠 AI ออกข้อสอบ</h2>
        <form method="POST" onsubmit="showLoading()">
            <label>📍 ระดับชั้น</label>
            <select name="level">
                <option>ประถมปลาย</option><option>ม.1</option><option>ม.2</option><option>ม.3</option>
                <option>ม.4</option><option>ม.5</option><option>ม.6</option><option>มหาวิทยาลัย</option>
            </select>

            <label>📚 วิชา</label>
            <input type="text" name="subject" placeholder="เช่น วิทยาศาสตร์, สังคม" required>

            <label>📖 บทเรียน (ใส่หลายบทได้)</label>
            <input type="text" name="topic" placeholder="เช่น ระบบสุริยะ, แรงและพลังงาน" required>

            <label>🔢 จำนวนข้อ (1-20)</label>
            <input type="number" name="count" value="5" min="1" max="20">

            <label>📝 รูปแบบข้อสอบ</label>
            <select name="type">
                <option value="ปรนัย (4 ตัวเลือก)">ข้อกา (ก,ข,ค,ง)</option>
                <option value="อัตนัย (เขียนตอบ)">ข้อเขียน</option>
                <option value="ผสม">ผสมทั้งสองแบบ</option>
            </select>

            <label>⚡ ความยาก</label>
            <select name="difficulty">
                <option>ง่าย</option><option selected>ปานกลาง</option><option>ยาก (ระดับแข่งขัน)</option>
            </select>

            <button type="submit" id="btn">🚀 สร้างข้อสอบเลย!</button>
            <div id="loader" class="loading">⏳ AI กำลังคิดโจทย์ให้นะ... (อาจใช้เวลา 5-10 วินาที)</div>
        </form>

        {% if result %}
        <div class="result-box">
            <h3 style="margin-top:0">✅ ได้แล้ว!</h3>
            <pre>{{ result }}</pre>
            <button onclick="window.print()" style="background:#28a745; margin-top:10px;">🖨️ พิมพ์ / บันทึกเป็น PDF</button>
        </div>
        {% endif %}
    </div>

    <script>
        function showLoading() {
            document.getElementById('btn').style.display = 'none';
            document.getElementById('loader').style.display = 'block';
        }
    </script>
</body>
</html>
"""

@app.route('/', methods=['GET', 'POST'])
def index():
    result = None
    if request.method == 'POST':
        level = request.form.get('level')
        subject = request.form.get('subject')
        topic = request.form.get('topic')
        count = request.form.get('count')
        q_type = request.form.get('type')
        difficulty = request.form.get('difficulty')

        prompt = (
            f"คุณคืออาจารย์ผู้เชี่ยวชาญ จงออกข้อสอบระดับ {level} วิชา {subject} "
            f"ในหัวข้อต่อไปนี้: {topic} จำนวนทั้งหมด {count} ข้อ "
            f"โดยเป็นข้อสอบประเภท {q_type} ระดับความยาก: {difficulty}\n\n"
            f"ข้อกำหนด:\n"
            f"1. โจทย์ต้องมีความคิดสร้างสรรค์ ไม่ซ้ำซาก\n"
            f"2. หากเป็นข้อกา ต้องมีตัวเลือก ก, ข, ค, ง\n"
            f"3. ต้องมีเฉลยละเอียดที่อธิบายเหตุผลว่าทำไมข้อนั้นถึงถูก\n"
            f"4. เว้นบรรทัดให้สวยงาม อ่านง่ายบนมือถือ"
        )

        try:
            response = model.generate_content(prompt)
            result = response.text
        except Exception as e:
            result = f"❌ เกิดข้อผิดพลาด: {str(e)}\nกรุณาตรวจสอบว่าใส่ API Key ถูกต้องหรือไม่"

    return render_template_string(HTML_TEMPLATE, result=result)

if __name__ == '__main__':
    # รันบน Port 5000 ตามมาตรฐาน Replit
    app.run(host='0.0.0.0', port=5000)
