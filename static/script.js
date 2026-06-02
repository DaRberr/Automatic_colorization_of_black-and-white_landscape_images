// ==========================================
// 1. ЕЛЕМЕНТИ ІНТЕРФЕЙСУ
// ==========================================
const fileInput = document.getElementById('fileInput');
const colorizeBtn = document.getElementById('colorizeBtn');
const downloadBtn = document.getElementById('downloadBtn');
const boxTitle = document.getElementById('boxTitle');
const placeholderText = document.getElementById('placeholderText');
const loader = document.getElementById('loader');

const previewImg = document.getElementById('previewImg');
const compContainer = document.getElementById('compContainer');
const originalImg = document.getElementById('originalImg');
const resultImg = document.getElementById('resultImg');

const slider = document.getElementById('slider');
const sliderLine = document.getElementById('sliderLine');
const sliderBtn = document.getElementById('sliderBtn');

let originalImageSrc = '';

// ==========================================
// 2. ЛОГІКА ЗАВАНТАЖЕННЯ ФОТО
// ==========================================
fileInput.addEventListener('change', function() {
    const file = this.files[0];
    if (file) {
        const reader = new FileReader();
        reader.onload = function(e) {
            originalImageSrc = e.target.result;
            
            boxTitle.innerText = "Оригінальне зображення";
            placeholderText.style.display = 'none';
            compContainer.style.display = 'none';
            downloadBtn.style.display = 'none';
            
            previewImg.src = originalImageSrc;
            previewImg.style.display = 'block';
            
            colorizeBtn.disabled = false;
        }
        reader.readAsDataURL(file);
    }
});

// ==========================================
// 3. ЛОГІКА ПОВЗУНКА ДО/ПІСЛЯ
// ==========================================
slider.addEventListener('input', (e) => {
    const sliderValue = e.target.value;
    originalImg.style.clipPath = `polygon(0 0, ${sliderValue}% 0, ${sliderValue}% 100%, 0 100%)`;
    sliderLine.style.left = `${sliderValue}%`;
    sliderBtn.style.left = `${sliderValue}%`;
});

// ==========================================
// 4. ВІДПРАВКА ФОТО НА НЕЙРОМЕРЕЖУ
// ==========================================
colorizeBtn.addEventListener('click', async function() {
    const file = fileInput.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);

    colorizeBtn.disabled = true;
    previewImg.style.display = 'none';
    boxTitle.innerText = "ШІ аналізує та додає кольори...";
    loader.style.display = 'block';

    try {
        const response = await fetch('/colorize', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (response.ok) {
            originalImg.src = originalImageSrc; 
            resultImg.src = data.image;         

            slider.value = 50;
            originalImg.style.clipPath = `polygon(0 0, 50% 0, 50% 100%, 0 100%)`;
            sliderLine.style.left = `50%`;
            sliderBtn.style.left = `50%`;

            boxTitle.innerText = "Готово! Рухайте повзунок ◀ ▶";
            compContainer.style.display = 'inline-block';
            downloadBtn.style.display = 'inline-block';
        } else {
            alert('Помилка: ' + data.error);
            previewImg.style.display = 'block';
            boxTitle.innerText = "Помилка обробки";
        }
    } catch (error) {
        alert('Помилка з\'єднання з сервером');
        previewImg.style.display = 'block';
        boxTitle.innerText = "Помилка з'єднання";
    } finally {
        loader.style.display = 'none';
        colorizeBtn.disabled = false;
    }
});

const cursorGlow = document.getElementById('cursorGlow');
document.addEventListener('mousemove', (e) => {
    cursorGlow.style.left = e.clientX + 'px';
    cursorGlow.style.top = e.clientY + 'px';
    cursorGlow.style.opacity = '1';
});

// ==========================================
// 5. ЛОГІКА КНОПКИ ЗАВАНТАЖЕННЯ (ЗБЕРЕЖЕННЯ)
// ==========================================
downloadBtn.addEventListener('click', function() {
    const link = document.createElement('a');
    link.href = resultImg.src;
    link.download = 'colorized_by_AI.jpg';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
});