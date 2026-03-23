import cv2
import numpy as np
import time
import json
import os

# ==================== ЗАГРУЗКА КОНФИГУРАЦИИ ====================
CONFIG_FILE = "config.json"

def load_config():
    """Загрузка конфигурации из файла"""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Ошибка загрузки конфига: {e}")
            print("Используются значения по умолчанию")
    
    # Конфигурация по умолчанию
    return {
        "main": {
            "use_video_file": True,
            "video_file_path": "video/0316.mp4",
            "expected_line_width_cm": 3.0,
            "expected_line_width_px": 100,
            "width_tolerance_percent": 20
        },
        "processing": {
            "threshold_value": 70,
            "min_line_area": 500,
            "min_line_height": 100
        },
        "glare_filter": {
            "enable_glare_filter": True,
            "glare_threshold": 220,
            "min_glare_area": 100,
            "glare_kernel_size": 5
        },
        "output": {
            "save_output_video": True,
            "output_video_path": "video/output_result.avi",
            "output_fps_scale": 1.0
        }
    }

# Загружаем конфигурацию
config = load_config()

# Извлечение параметров
USE_VIDEO_FILE = config["main"]["use_video_file"]
VIDEO_FILE_PATH = config["main"]["video_file_path"]
EXPECTED_LINE_WIDTH_CM = config["main"]["expected_line_width_cm"]
EXPECTED_LINE_WIDTH_PX = config["main"]["expected_line_width_px"]
WIDTH_TOLERANCE_PERCENT = config["main"]["width_tolerance_percent"]

THRESHOLD_VALUE = config["processing"]["threshold_value"]
MIN_LINE_AREA = config["processing"]["min_line_area"]
MIN_LINE_HEIGHT = config["processing"]["min_line_height"]

ENABLE_GLARE_FILTER = config["glare_filter"]["enable_glare_filter"]
GLARE_THRESHOLD = config["glare_filter"]["glare_threshold"]
MIN_GLARE_AREA = config["glare_filter"]["min_glare_area"]
GLARE_KERNEL_SIZE = config["glare_filter"]["glare_kernel_size"]

SAVE_OUTPUT_VIDEO = config["output"]["save_output_video"]
OUTPUT_VIDEO_PATH = config["output"]["output_video_path"]
OUTPUT_FPS_SCALE = config["output"]["output_fps_scale"]

# Вычисляем допустимый диапазон ширины
MIN_WIDTH_PX = int(EXPECTED_LINE_WIDTH_PX * (100 - WIDTH_TOLERANCE_PERCENT) / 100)
MAX_WIDTH_PX = int(EXPECTED_LINE_WIDTH_PX * (100 + WIDTH_TOLERANCE_PERCENT) / 100)

print("=" * 50)
print("Line Tracker - Контроль ширины полосы мастики")
print("=" * 50)
print(f"Конфигурация загружена из {CONFIG_FILE}")
print(f"Ожидаемая ширина линии: {EXPECTED_LINE_WIDTH_CM} см ({EXPECTED_LINE_WIDTH_PX} px)")
print(f"Допустимый диапазон: {MIN_WIDTH_PX} - {MAX_WIDTH_PX} px")
print("Нажмите 'q' для выхода, 'r' для сброса ошибки")
print("=" * 50)

# Захват видео
if USE_VIDEO_FILE:
    cap = cv2.VideoCapture(VIDEO_FILE_PATH)
    if not cap.isOpened():
        print(f"Ошибка: не удалось открыть файл {VIDEO_FILE_PATH}")
        exit()
    print(f"Открыт видеофайл: {VIDEO_FILE_PATH}")
else:
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Ошибка: не удалось открыть камеру")
        exit()
    print("Используется камера 0")

# Инициализация записи видео
out = None
if SAVE_OUTPUT_VIDEO and USE_VIDEO_FILE:
    fps = cap.get(cv2.CAP_PROP_FPS) * OUTPUT_FPS_SCALE
    if fps <= 0:
        fps = 25.0  # FPS по умолчанию
    frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    # Кодек для записи (XVID совместим с большинством плееров)
    fourcc = cv2.VideoWriter_fourcc(*'XVID')
    out = cv2.VideoWriter(OUTPUT_VIDEO_PATH, fourcc, fps, (frame_width, frame_height))
    
    if not out.isOpened():
        print(f"Ошибка: не удалось создать файл {OUTPUT_VIDEO_PATH}")
        SAVE_OUTPUT_VIDEO = False
    else:
        print(f"Запись видео: {OUTPUT_VIDEO_PATH} ({frame_width}x{frame_height}, {fps:.1f} FPS)")

# Переменные состояния
line_detected = False
prev_width_px = 0
error_active = False
frame_count = 0

# Параметры мини-окон
SHOW_BINARY_WINDOW = True
SHOW_GLARE_WINDOW = True
MINI_WINDOW_SCALE = 0.25  # Масштаб мини-окон (25% от оригинала)

# Настройка полноэкранного режима
FULLSCREEN = True
WINDOW_NAME = "Line Tracker - Mastics Control"
window_created = False

while True:
    ret, frame = cap.read()
    if not ret:
        print("Конец видео")
        break

    frame_count += 1
    height, width = frame.shape[:2]
    
    # Создание окна и включение полноэкранного режима
    if not window_created:
        cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
        if FULLSCREEN:
            cv2.setWindowProperty(WINDOW_NAME, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
        window_created = True

    # Обработка кадра
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    _, binary = cv2.threshold(blurred, THRESHOLD_VALUE, 255, cv2.THRESH_BINARY_INV)

    # Морфологические операции для улучшения контура
    kernel = np.ones((3, 3), np.uint8)
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)

    # ==================== ФИЛЬТР БЛИКОВ ====================
    if ENABLE_GLARE_FILTER:
        # Находим яркие области (блики) на исходном изображении
        _, glare_mask = cv2.threshold(gray, GLARE_THRESHOLD, 255, cv2.THRESH_BINARY)
        
        # Морфологическое закрытие для объединения соседних областей бликов
        glare_kernel = np.ones((GLARE_KERNEL_SIZE, GLARE_KERNEL_SIZE), np.uint8)
        glare_mask = cv2.morphologyEx(glare_mask, cv2.MORPH_CLOSE, glare_kernel)
        
        # Находим контуры бликов
        glare_contours, _ = cv2.findContours(glare_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Создаём маску для заполнения бликов
        glare_fill_mask = np.zeros_like(glare_mask)
        
        for gc in glare_contours:
            area = cv2.contourArea(gc)
            if area >= MIN_GLARE_AREA:
                # Заполняем область блика на маске
                cv2.drawContours(glare_fill_mask, [gc], -1, 255, -1)
        
        # Находим контуры бликов на бинарном изображении
        # и заполняем их чёрным цветом (убираем из обработки)
        binary_with_filled_glare = binary.copy()
        
        # Заполняем области бликов чёрным цветом на бинарном изображении
        binary_with_filled_glare[glare_fill_mask == 255] = 0
        
        # Дополнительное морфологическое закрытие для восстановления формы линии
        binary = cv2.morphologyEx(binary_with_filled_glare, cv2.MORPH_CLOSE, kernel)
    # ===================================================

    # Поиск контуров
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    # Фильтрация и поиск линии
    current_line_width = None
    line_contour = None

    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < MIN_LINE_AREA:
            continue

        x, y, w, h = cv2.boundingRect(cnt)

        # Линия должна быть достаточно высокой
        if h < MIN_LINE_HEIGHT:
            continue

        # Нашли линию - измеряем ширину
        current_line_width = w
        line_contour = cnt
        break

    # Отрисовка результатов
    status_text = "NO LINE"
    status_color = (0, 0, 255)  # Красный по умолчанию

    if current_line_width is not None:
        line_detected = True

        # Проверяем ширину
        width_status = "OK"
        if current_line_width < MIN_WIDTH_PX:
            width_status = "TOO NARROW"
            status_color = (0, 0, 255)  # Красный
            error_active = True
        elif current_line_width > MAX_WIDTH_PX:
            width_status = "TOO WIDE"
            status_color = (0, 0, 255)
            error_active = True
        else:
            width_status = "WIDTH OK"
            status_color = (0, 255, 0)  # Зелёный
            error_active = False

        # Рисуем контур линии
        cv2.drawContours(frame, [line_contour], -1, status_color, 2)

        # Рисуем ограничивающий прямоугольник
        x, y, w, h = cv2.boundingRect(line_contour)
        cv2.rectangle(frame, (x, y), (x + w, y + h), status_color, 2)

        # Отображаем информацию
        width_cm = current_line_width * EXPECTED_LINE_WIDTH_CM / EXPECTED_LINE_WIDTH_PX
        status_text = f"W: {width_cm:.2f} cm ({width_status})"

        cv2.putText(frame, status_text, (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, status_color, 2)
        cv2.putText(frame, f"Width: {current_line_width} px", (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    else:
        # Линия не найдена - прерывание
        if line_detected:
            status_text = "ERROR: LINE LOST"
            error_active = True
        line_detected = False

    # Отображение ошибки
    if error_active:
        cv2.putText(frame, status_text, (50, height // 2),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 3)
        # Мигающий красный прямоугольник
        if (frame_count // 15) % 2 == 0:
            cv2.rectangle(frame, (0, 0), (width, height), (0, 0, 255), 3)

    # ==================== МИНИ-ОКНА НА ИЗОБРАЖЕНИИ ====================
    # Преобразуем binary в BGR для наложения
    binary_bgr = cv2.cvtColor(binary, cv2.COLOR_GRAY2BGR)
    
    # Вычисляем размер мини-окон
    mini_width = int(width * MINI_WINDOW_SCALE)
    mini_height = int(height * MINI_WINDOW_SCALE)
    
    # Отображаем Binary в правом верхнем углу (если включено)
    if SHOW_BINARY_WINDOW:
        # Изменяем размер binary для мини-окна
        binary_resized = cv2.resize(binary_bgr, (mini_width, mini_height))
        
        # Добавляем рамку и заголовок для Binary
        binary_with_label = cv2.copyMakeBorder(
            binary_resized, 25, 5, 5, 5, cv2.BORDER_CONSTANT, value=(50, 50, 50)
        )
        cv2.putText(binary_with_label, "Binary", (10, 18),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        
        # Отображаем Binary в правом верхнем углу
        y1, y2 = 0, binary_with_label.shape[0]
        x1, x2 = width - binary_with_label.shape[1], width
        frame[y1:y2, x1:x2] = binary_with_label
    
    # Отображаем Glare Mask в правом нижнем углу (если включён фильтр и окно)
    if ENABLE_GLARE_FILTER and SHOW_GLARE_WINDOW:
        glare_resized = cv2.resize(glare_fill_mask, (mini_width, mini_height))
        glare_bgr = cv2.cvtColor(glare_resized, cv2.COLOR_GRAY2BGR)
        
        # Добавляем рамку и заголовок
        glare_with_label = cv2.copyMakeBorder(
            glare_bgr, 25, 5, 5, 5, cv2.BORDER_CONSTANT, value=(50, 50, 50)
        )
        cv2.putText(glare_with_label, "Glare Mask", (10, 18),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
        
        # Размещаем в правом нижнем углу
        gh, gw = glare_with_label.shape[:2]
        y1, y2 = height - gh, height
        x1, x2 = width - gw, width
        frame[y1:y2, x1:x2] = glare_with_label
    
    # Добавляем подсказку по клавишам
    hint_y = height - 25 if ENABLE_GLARE_FILTER else height - 50
    cv2.putText(frame, "B: Binary  G: Glare  Q: Exit  R: Reset", (10, hint_y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (150, 150, 150), 1)
    # ===================================================

    # Показываем кадр
    cv2.imshow("Line Tracker - Mastics Control", frame)

    # Запись кадра в файл
    if SAVE_OUTPUT_VIDEO and out is not None:
        out.write(frame)

    # Обработка клавиш
    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break
    elif key == ord('r'):
        error_active = False
        print("Ошибка сброшена")
    elif key == ord('b'):
        # Показать/скрыть окно Binary
        SHOW_BINARY_WINDOW = not SHOW_BINARY_WINDOW
    elif key == ord('g'):
        # Показать/скрыть окно Glare Mask
        SHOW_GLARE_WINDOW = not SHOW_GLARE_WINDOW
    elif key == 27:  # F11 или Escape для переключения fullscreen
        FULLSCREEN = not FULLSCREEN
        if FULLSCREEN:
            cv2.setWindowProperty(WINDOW_NAME, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
        else:
            cv2.setWindowProperty(WINDOW_NAME, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_NORMAL)

# Завершение записи
if out is not None:
    out.release()
    print(f"Видео сохранено в {OUTPUT_VIDEO_PATH}")

cap.release()
cv2.destroyAllWindows()
