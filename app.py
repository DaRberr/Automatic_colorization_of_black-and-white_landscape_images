import os
import base64
import numpy as np
import cv2
from flask import Flask, render_template, request, jsonify

# Вимикаємо оптимізацію oneDNN, про яку пише попередження
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'
# Приховуємо всі інформаційні повідомлення та попередження від TensorFlow
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

# Підключаємо TensorFlow
import tensorflow as tf

app = Flask(__name__)

# ======================================================================
# 1. ЗАВАНТАЖЕННЯ МОДЕЛІ ПРИ СТАРТІ СЕРВЕРА
# ======================================================================
MODEL_PATH = 'colorization_model.keras'
IMG_SIZE = 128  # Беремо з вашого Colab-коду

try:
    # compile=False критично важливо! Оскільки ви використовували кастомну 
    # метрику `colorization_accuracy` під час навчання, без цього прапорця
    # Keras видасть помилку при завантаженні. Для інференсу компіляція не потрібна.
    model = tf.keras.models.load_model(MODEL_PATH, compile=False)
    print(" Модель успішно завантажена!")
except Exception as e:
    print(f" Помилка завантаження моделі: {e}")


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/colorize', methods=['POST'])
def colorize():
    if 'file' not in request.files:
        return jsonify({'error': 'Файл не знайдено'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'Файл не вибрано'}), 400

    try:
        # ==================================================================
        # 2. ПІДГОТОВКА ЗОБРАЖЕННЯ (PREPROCESSING - ЯК У COLAB)
        # ==================================================================
        # Читаємо файл у форматі масиву байтів, а потім декодуємо через OpenCV
        filestr = file.read()
        npimg = np.frombuffer(filestr, np.uint8)
        img_bgr = cv2.imdecode(npimg, cv2.IMREAD_COLOR)
        
        # OpenCV за замовчуванням читає як BGR, переводимо в RGB
        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        
        # Зберігаємо оригінальний розмір, щоб повернути його користувачу
        original_size = (img_rgb.shape[1], img_rgb.shape[0]) # (ширина, висота)
        
        # Змінюємо розмір для нейромережі (128x128)
        img_resized = cv2.resize(img_rgb, (IMG_SIZE, IMG_SIZE))
        
        # Переводимо у LAB колірний простір
        lab = cv2.cvtColor(img_resized, cv2.COLOR_RGB2LAB)
        
        # Витягуємо L-канал (яскравість) і нормалізуємо від 0 до 1, як у вашому коді
        L_channel = lab[:, :, 0:1].astype('float32') / 255.0
        
        # Додаємо вимір батчу: (128, 128, 1) -> (1, 128, 128, 1)
        L_tensor = np.expand_dims(L_channel, axis=0)

        # ==================================================================
        # 3. ПРОГАНЯЄМО ЧЕРЕЗ НЕЙРОМЕРЕЖУ (INFERENCE)
        # ==================================================================
        # Модель повертає канали 'a' та 'b' зі значеннями від -1 до 1
        ab_tensor = model.predict(L_tensor)
        
        # Беремо перше фото з батчу: (128, 128, 2)
        ab_channel = ab_tensor[0]

        # ==================================================================
        # 4. ОБРОБКА РЕЗУЛЬТАТУ (СЕКРЕТ ВИСОКОЇ ЧІТКОСТІ)
        # ==================================================================
        # Крок А: Дістаємо оригінальний L-канал (з високою роздільною здатністю)
        img_lab_orig = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2LAB)
        L_orig = img_lab_orig[:, :, 0] # Чіткі контури, оригінальний розмір, значення 0-255
        
        # Крок Б: Розтягуємо ТІЛЬКИ кольори (a, b) від 128x128 до розміру оригіналу
        # (cv2 автоматично згладить переходи кольору при розтягуванні)
        ab_channel_resized = cv2.resize(ab_channel, original_size)
        
        # Крок В: Повертаємо масштаб a та b каналів до 0..255 (з від -1..1)
        a_out = ab_channel_resized[..., 0] * 128.0 + 128.0
        b_out = ab_channel_resized[..., 1] * 128.0 + 128.0

        # Крок Г: Об'єднуємо ВЕЛИКИЙ оригінальний L-канал і розтягнуті кольори
        lab_out = np.stack([L_orig, a_out, b_out], axis=-1).clip(0, 255).astype(np.uint8)
        
        # Перетворюємо LAB -> RGB
        final_img_rgb = cv2.cvtColor(lab_out, cv2.COLOR_LAB2RGB)

        # ==================================================================
        # 5. ВІДПРАВКА НА ФРОНТЕНД
        # ==================================================================
        # Для кодування в JPEG через OpenCV нам знову потрібен формат BGR
        final_img_bgr = cv2.cvtColor(final_img_rgb, cv2.COLOR_RGB2BGR)
        
        # Кодуємо зображення в пам'яті
        _, buffer = cv2.imencode('.jpg', final_img_bgr)
        base64_encoded = base64.b64encode(buffer).decode('utf-8')
        
        return jsonify({'image': f'data:image/jpeg;base64,{base64_encoded}'})

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True)