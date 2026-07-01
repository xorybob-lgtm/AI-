from flask import Flask, request, jsonify, render_template_string, send_file
import base64
import io
import os
import cv2
import numpy as np
from PIL import Image
import torch
from diffusers import StableDiffusionInpaintPipeline, EulerAncestralDiscreteScheduler

app = Flask(__name__)

# ============ نموذج الذكاء الاصطناعي ============
print("🔄 جاري تحميل نموذج الذكاء الاصطناعي...")
device = "cuda" if torch.cuda.is_available() else "cpu"
pipe = StableDiffusionInpaintPipeline.from_pretrained(
    "runwayml/stable-diffusion-inpainting",
    torch_dtype=torch.float16 if device == "cuda" else torch.float32,
    low_cpu_mem_usage=True
)
pipe.scheduler = EulerAncestralDiscreteScheduler.from_config(pipe.scheduler.config)
pipe = pipe.to(device)
print("✅ النموذج جاهز!")

# ============ صفحة الواجهة ============
HTML = '''
<!DOCTYPE html>
<html lang="ar">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>نزع الملابس بالذكاء الاصطناعي</title>
    <style>
        * { margin:0; padding:0; box-sizing:border-box; }
        body {
            font-family: Arial, sans-serif;
            background: #0a0a1a;
            color: #fff;
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
        }
        .container {
            max-width: 700px;
            width: 100%;
            background: #1a1a2e;
            border-radius: 24px;
            padding: 40px;
            box-shadow: 0 20px 60px rgba(108,60,225,0.2);
            border: 1px solid rgba(255,255,255,0.05);
        }
        h1 {
            text-align: center;
            font-size: 28px;
            margin-bottom: 8px;
        }
        h1 span { color: #6C3CE1; }
        .subtitle {
            text-align: center;
            color: #888;
            font-size: 14px;
            margin-bottom: 30px;
        }
        .upload-area {
            border: 2px dashed rgba(108,60,225,0.4);
            border-radius: 16px;
            padding: 40px 20px;
            text-align: center;
            cursor: pointer;
            transition: 0.3s;
            background: rgba(108,60,225,0.05);
        }
        .upload-area:hover {
            border-color: #6C3CE1;
            background: rgba(108,60,225,0.1);
        }
        .upload-area .icon { font-size: 60px; display: block; margin-bottom: 10px; }
        .upload-area h3 { font-size: 18px; margin-bottom: 5px; }
        .upload-area p { color: #666; font-size: 13px; }
        #fileInput { display: none; }
        .preview {
            margin-top: 20px;
            text-align: center;
            display: none;
        }
        .preview img {
            max-width: 100%;
            max-height: 400px;
            border-radius: 12px;
            border: 1px solid rgba(255,255,255,0.1);
        }
        .controls {
            margin-top: 20px;
            display: flex;
            gap: 12px;
            flex-wrap: wrap;
        }
        .controls select, .controls button {
            flex: 1;
            padding: 12px 20px;
            border: none;
            border-radius: 12px;
            font-size: 16px;
            font-weight: 600;
            cursor: pointer;
            background: #2a2a4a;
            color: #fff;
        }
        .controls button {
            background: linear-gradient(135deg, #6C3CE1, #4A1F9E);
            color: white;
            transition: 0.3s;
            min-width: 140px;
        }
        .controls button:hover:not(:disabled) {
            transform: scale(1.02);
            box-shadow: 0 4px 20px rgba(108,60,225,0.4);
        }
        .controls button:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        .result {
            margin-top: 25px;
            text-align: center;
            display: none;
        }
        .result img {
            max-width: 100%;
            max-height: 500px;
            border-radius: 12px;
            border: 1px solid rgba(255,255,255,0.1);
        }
        .result-actions {
            margin-top: 15px;
            display: flex;
            gap: 12px;
            justify-content: center;
        }
        .result-actions button {
            padding: 10px 28px;
            border: none;
            border-radius: 10px;
            font-weight: 600;
            cursor: pointer;
            font-size: 14px;
            transition: 0.3s;
        }
        .btn-download {
            background: linear-gradient(135deg, #00C9A7, #00D2FF);
            color: #fff;
        }
        .btn-download:hover { transform: scale(1.05); }
        .btn-retry {
            background: #2a2a4a;
            color: #fff;
        }
        .btn-retry:hover { background: #3a3a5a; }
        .loader {
            display: none;
            margin: 20px auto;
            width: 40px;
            height: 40px;
            border: 4px solid rgba(255,255,255,0.1);
            border-top: 4px solid #6C3CE1;
            border-radius: 50%;
            animation: spin 1s linear infinite;
        }
        @keyframes spin { 0% { transform: rotate(0); } 100% { transform: rotate(360deg); } }
        .footer {
            margin-top: 30px;
            text-align: center;
            font-size: 12px;
            color: #444;
            border-top: 1px solid rgba(255,255,255,0.05);
            padding-top: 20px;
        }
        .footer .names {
            display: flex;
            justify-content: center;
            gap: 15px;
            margin-top: 5px;
            font-weight: 700;
            color: #6C3CE1;
        }
        .error { color: #FF6B6B; text-align: center; margin-top: 10px; display: none; }
        @media (max-width: 500px) {
            .container { padding: 20px; }
            .controls { flex-direction: column; }
        }
    </style>
</head>
<body>
<div class="container">
    <h1>👕 <span>نزع الملابس</span> بالذكاء</h1>
    <p class="subtitle">ارفع صورة وسيقوم الذكاء الاصطناعي بإزالة الملابس منها</p>

    <div class="upload-area" id="uploadArea">
        <span class="icon">📤</span>
        <h3>اضغط هنا لرفع الصورة</h3>
        <p>يدعم: JPG, PNG, WebP (حتى 20MB)</p>
        <input type="file" id="fileInput" accept="image/*">
    </div>

    <div class="preview" id="preview">
        <img id="previewImg" alt="معاينة">
    </div>

    <div class="controls">
        <select id="mode">
            <option value="realistic">🔹 واقعي</option>
            <option value="artistic">🎨 فني</option>
            <option value="lingerie">👗 ملابس داخلية</option>
        </select>
        <button id="processBtn" disabled>⚡ نزع الملابس</button>
    </div>

    <div class="loader" id="loader"></div>
    <div class="error" id="error"></div>

    <div class="result" id="result">
        <img id="resultImg" alt="النتيجة">
        <div class="result-actions">
            <button class="btn-download" id="downloadBtn">⬇️ تحميل</button>
            <button class="btn-retry" id="retryBtn">🔄 صورة أخرى</button>
        </div>
    </div>

    <div class="footer">
        <p>© 2026 جميع الحقوق محفوظة</p>
        <div class="names">
            <span>◈ طــبــنــجــة ◈</span>
            <span>Mr_VPN</span>
            <span>Zubair</span>
        </div>
    </div>
</div>

<script>
    const uploadArea = document.getElementById('uploadArea');
    const fileInput = document.getElementById('fileInput');
    const preview = document.getElementById('preview');
    const previewImg = document.getElementById('previewImg');
    const processBtn = document.getElementById('processBtn');
    const loader = document.getElementById('loader');
    const error = document.getElementById('error');
    const result = document.getElementById('result');
    const resultImg = document.getElementById('resultImg');
    const downloadBtn = document.getElementById('downloadBtn');
    const retryBtn = document.getElementById('retryBtn');
    const modeSelect = document.getElementById('mode');

    let currentFile = null;
    let currentResult = null;

    uploadArea.onclick = () => fileInput.click();
    uploadArea.ondragover = (e) => { e.preventDefault(); uploadArea.style.borderColor = '#6C3CE1'; };
    uploadArea.ondragleave = () => { uploadArea.style.borderColor = 'rgba(108,60,225,0.4)'; };
    uploadArea.ondrop = (e) => {
        e.preventDefault();
        uploadArea.style.borderColor = 'rgba(108,60,225,0.4)';
        if (e.dataTransfer.files.length) handleFile(e.dataTransfer.files[0]);
    };

    fileInput.onchange = (e) => {
        if (e.target.files.length) handleFile(e.target.files[0]);
    };

    function handleFile(file) {
        if (!file.type.startsWith('image/')) {
            showError('يرجى رفع ملف صورة.');
            return;
        }
        if (file.size > 20*1024*1024) {
            showError('حجم الصورة يتجاوز 20MB.');
            return;
        }
        currentFile = file;
        error.style.display = 'none';
        result.style.display = 'none';
        const reader = new FileReader();
        reader.onload = (e) => {
            previewImg.src = e.target.result;
            preview.style.display = 'block';
            processBtn.disabled = false;
        };
        reader.readAsDataURL(file);
    }

    processBtn.onclick = async () => {
        if (!currentFile) return;
        processBtn.disabled = true;
        processBtn.textContent = '⏳ جاري...';
        loader.style.display = 'block';
        error.style.display = 'none';
        result.style.display = 'none';

        const formData = new FormData();
        formData.append('image', currentFile);
        formData.append('mode', modeSelect.value);

        try {
            const res = await fetch('/api/process', { method: 'POST', body: formData });
            const data = await res.json();
            if (data.success) {
                currentResult = data.image;
                resultImg.src = 'data:image/png;base64,' + data.image;
                result.style.display = 'block';
            } else {
                showError(data.error || 'حدث خطأ أثناء المعالجة.');
            }
        } catch (e) {
            showError('خطأ في الاتصال بالخادم.');
        }
        processBtn.disabled = false;
        processBtn.textContent = '⚡ نزع الملابس';
        loader.style.display = 'none';
    };

    downloadBtn.onclick = () => {
        if (currentResult) {
            const a = document.createElement('a');
            a.href = 'data:image/png;base64,' + currentResult;
            a.download = 'result.png';
            a.click();
        }
    };

    retryBtn.onclick = () => {
        result.style.display = 'none';
        preview.style.display = 'block';
        processBtn.disabled = false;
        currentFile = null;
        fileInput.value = '';
        previewImg.src = '';
    };

    function showError(msg) {
        error.textContent = '❌ ' + msg;
        error.style.display = 'block';
    }
</script>
</body>
</html>
'''

# ============ معالجة الصورة ============
def remove_clothes(image_bytes, mode="realistic"):
    """إزالة الملابس من الصورة"""
    # تحويل الصورة
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    width, height = image.size
    new_width = min(width, 768)
    new_height = int(height * (new_width / width))
    image = image.resize((new_width, new_height))

    # ماسك بسيط لتحديد منطقة الجسم
    mask = Image.new("L", (new_width, new_height), 0)
    mask_np = np.array(mask)
    # منطقة مستطيلة في وسط الصورة (تقدير منطقة الجسم)
    mask_np[new_height//6 : new_height*5//6, new_width//6 : new_width*5//6] = 255
    mask = Image.fromarray(mask_np)

    # نص المطالبة
    prompts = {
        "realistic": "photorealistic nude body, detailed skin, natural anatomy, high quality, 8k",
        "artistic": "artistic nude, elegant pose, fine art, soft lighting, renaissance",
        "lingerie": "wearing elegant lingerie, delicate lace, sensual, high fashion"
    }
    prompt = prompts.get(mode, prompts["realistic"])

    # تشغيل النموذج
    with torch.autocast(device):
        result = pipe(
            image=image,
            mask_image=mask,
            prompt=prompt,
            negative_prompt="clothes, fabric, folds, distortions, blurry, bad anatomy",
            num_inference_steps=30,
            guidance_scale=7.0,
            strength=0.85,
            height=new_height,
            width=new_width
        ).images[0]

    # حفظ النتيجة
    img_io = io.BytesIO()
    result.save(img_io, format="PNG")
    return img_io.getvalue()

# ============ المسارات ============

@app.route('/')
def home():
    return render_template_string(HTML)

@app.route('/api/process', methods=['POST'])
def process():
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'لا توجد صورة'}), 400

        file = request.files['image']
        if file.filename == '':
            return jsonify({'error': 'لم يتم اختيار ملف'}), 400

        image_bytes = file.read()
        mode = request.form.get('mode', 'realistic')

        result_bytes = remove_clothes(image_bytes, mode)

        return jsonify({
            'success': True,
            'image': base64.b64encode(result_bytes).decode('utf-8')
        })

    except Exception as e:
        print("خطأ:", e)
        return jsonify({'error': str(e)}), 500

# ============ تشغيل الخادم ============
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print(f"""
    ╔═══════════════════════════════════════════╗
    ║   👕 ClothesRemover AI - نزع الملابس     ║
    ║   http://localhost:{port}                  ║
    ║   Developer: HackerExos                   ║
    ╚═══════════════════════════════════════════╝
    """)
    app.run(host='0.0.0.0', port=port, debug=False)
