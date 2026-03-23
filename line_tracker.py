#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Line Tracker - Контроль ширины полосы мастики
Версия 2.0 с критическими улучшениями
"""

import cv2
import numpy as np
import time
import json
import os
import sys
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

# Добавляем путь к utils
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.logger import Logger, log_info, log_error, log_warning, log_success, log_event
from utils.validator import ConfigValidator, validate_all

# ==================== КОНСТАНТЫ ====================
CONFIG_FILE = "config.json"
ROI_CONFIG_FILE = "roi_config.json"
VERSION = "2.0.0"

# ==================== ОТРИСОВКА ТЕКСТА НА РУССКОМ ====================
def draw_russian_text(img, text, position, font_size=20, color=(255, 255, 255), font_path=None):
    """
    Отрисовка текста с поддержкой кириллицы через PIL
    
    Args:
        img: изображение OpenCV (BGR)
        text: текст для отрисовки
        position: (x, y) позиция
        font_size: размер шрифта
        color: цвет в формате BGR
        font_path: путь к шрифту (None = использовать стандартный)
    
    Returns:
        изображение с текстом
    """
    # Конвертируем BGR в RGB для PIL
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    pil_image = Image.fromarray(img_rgb)
    draw = ImageDraw.Draw(pil_image)
    
    # Попытка загрузить шрифт с поддержкой кириллицы
    try:
        if font_path and os.path.exists(font_path):
            font = ImageFont.truetype(font_path, font_size)
        else:
            # Пробуем стандартные шрифты с поддержкой кириллицы
            font_paths = [
                "C:/Windows/Fonts/arial.ttf",
                "C:/Windows/Fonts/times.ttf",
                "C:/Windows/Fonts/calibri.ttf",
                "C:/Windows/Fonts/segoeui.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/TTF/DejaVuSans.ttf"
            ]
            font = ImageFont.load_default()
            for fp in font_paths:
                if os.path.exists(fp):
                    font = ImageFont.truetype(fp, font_size)
                    break
    except Exception:
        font = ImageFont.load_default()
    
    # Отрисовка текста
    draw.text(position, text, font=font, fill=(color[2], color[1], color[0]))
    
    # Конвертируем обратно в BGR
    img_result = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
    return img_result


# ==================== ЗАГРУЗКА КОНФИГУРАЦИИ ====================
def load_config():
    """Загрузка конфигурации из файла"""
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                config = json.load(f)
                log_success(f"Конфигурация загружена из {CONFIG_FILE}")
                return config
    except json.JSONDecodeError as e:
        log_error(f"Ошибка JSON в конфиге: {e}")
    except Exception as e:
        log_error(f"Ошибка загрузки конфига: {e}")
    
    log_warning("Используются значения по умолчанию")
    return get_default_config()


def get_default_config():
    """Конфигурация по умолчанию"""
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


def load_roi_config():
    """Загрузка конфигурации ROI"""
    try:
        if os.path.exists(ROI_CONFIG_FILE):
            with open(ROI_CONFIG_FILE, 'r', encoding='utf-8') as f:
                log_success(f"ROI конфигурация загружена из {ROI_CONFIG_FILE}")
                return json.load(f)
    except Exception as e:
        log_error(f"Ошибка загрузки ROI конфига: {e}")
    return {"roi": {"enabled": False}}


# ==================== ОТРИСОВКА НА ЭКРАНЕ ====================
def draw_hotkeys(frame, y_position):
    """Отрисовка горячих клавиш (только английский для совместимости)"""
    hotkeys = [
        ("Q", "Exit"),
        ("R", "Reset"),
        ("B", "Binary"),
        ("G", "Glare"),
        ("F11", "Fullscr"),
        ("H", "Help")
    ]
    
    x_start = 10
    y_start = y_position
    
    for i, (key, desc) in enumerate(hotkeys):
        x = x_start + (i * 120)
        if x + 110 > frame.shape[1]:
            break
        
        # Фон
        cv2.rectangle(frame, (x, y_start - 15), (x + 110, y_start + 5), (40, 40, 40), -1)
        
        # Клавиша
        cv2.putText(frame, key, (x + 5, y_start + 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        
        # Описание
        cv2.putText(frame, desc, (x + 35, y_start + 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (180, 180, 180), 1, cv2.LINE_AA)


def draw_help_overlay(frame):
    """Отрисовка экрана помощи"""
    overlay = frame.copy()
    h, w = frame.shape[:2]
    
    # Полупрозрачный фон
    cv2.rectangle(overlay, (w//4, h//4), (3*w//4, 3*h//4), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.85, frame, 0.15, 0, frame)
    
    # Заголовок
    cv2.putText(frame, "HELP", (w//2 - 40, h//2 - 100),
                cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 255), 2)
    
    # Клавиши
    help_text = [
        "Q - Exit program",
        "R - Reset error",
        "B - Toggle Binary view",
        "G - Toggle Glare Mask",
        "F11 - Toggle fullscreen",
        "H - Show/hide this help",
        "",
        "Press any key to continue"
    ]
    
    for i, text in enumerate(help_text):
        color = (200, 200, 200) if text else (100, 100, 100)
        if text.startswith("Q -") or text.startswith("R -"):
            color = (0, 255, 255)
        cv2.putText(frame, text, (w//2 - 150, h//2 - 40 + i * 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 1)


def draw_statistics(frame, stats):
    """Отрисовка статистики"""
    y_start = frame.shape[0] - 100
    cv2.rectangle(frame, (10, y_start), (250, frame.shape[0] - 10), (40, 40, 40), -1)
    
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 0.5
    
    cv2.putText(frame, f"FPS: {stats['fps']:.1f}", (20, y_start + 20),
                font, font_scale, (0, 255, 0), 1)
    cv2.putText(frame, f"Frames: {stats['frame_count']}", (20, y_start + 40),
                font, font_scale, (200, 200, 200), 1)
    cv2.putText(frame, f"Time: {stats['elapsed_time']:.1f}s", (20, y_start + 60),
                font, font_scale, (200, 200, 200), 1)
    
    if stats.get('defects_count', 0) > 0:
        cv2.putText(frame, f"Defects: {stats['defects_count']}", (20, y_start + 80),
                    font, font_scale, (0, 0, 255), 1)


# ==================== ОСНОВНАЯ ПРОГРАММА ====================
def main():
    """Основная функция"""
    # Логирование запуска
    log_event("START", f"Запуск Line Tracker v{VERSION}")
    start_time = time.time()
    
    # Загрузка конфигурации
    config = load_config()
    roi_config = load_roi_config()
    
    # Извлечение параметров
    try:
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
    except KeyError as e:
        log_error(f"Отсутствует параметр в конфиге: {e}")
        print("\nОшибка: проверьте файл config.json")
        input("Нажмите Enter для выхода...")
        return
    
    # Вычисление допустимого диапазона ширины
    MIN_WIDTH_PX = int(EXPECTED_LINE_WIDTH_PX * (100 - WIDTH_TOLERANCE_PERCENT) / 100)
    MAX_WIDTH_PX = int(EXPECTED_LINE_WIDTH_PX * (100 + WIDTH_TOLERANCE_PERCENT) / 100)
    
    # Вывод информации
    print("=" * 60)
    print(f" Line Tracker v{VERSION} - Контроль ширины полосы мастики")
    print("=" * 60)
    print(f"Ожидаемая ширина: {EXPECTED_LINE_WIDTH_CM} см ({EXPECTED_LINE_WIDTH_PX} px)")
    print(f"Допустимый диапазон: {MIN_WIDTH_PX} - {MAX_WIDTH_PX} px")
    
    if roi_config.get("roi", {}).get("enabled"):
        roi = roi_config["roi"]
        print(f"ROI: x={roi['x']}, y={roi['y']}, w={roi['width']}, h={roi['height']}")
    else:
        print("ROI: весь кадр")
    print("=" * 60)
    
    # Захват видео
    cap = None
    try:
        if USE_VIDEO_FILE:
            cap = cv2.VideoCapture(VIDEO_FILE_PATH)
            if not cap.isOpened():
                log_error(f"Не удалось открыть файл: {VIDEO_FILE_PATH}")
                print(f"\nОшибка: не удалось открыть файл {VIDEO_FILE_PATH}")
                return
            log_success(f"Открыт видеофайл: {VIDEO_FILE_PATH}")
        else:
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                log_error("Не удалось открыть камеру")
                print("Ошибка: не удалось открыть камеру")
                return
            log_success("Используется камера 0")
        
        # Получение размеров кадра для валидации ROI
        ret, test_frame = cap.read()
        if ret:
            frame_height, frame_width = test_frame.shape[:2]
            
            # Валидация ROI
            roi_valid, roi_msg, corrected_roi = ConfigValidator.validate_roi(
                roi_config.get("roi", {}),
                frame_width,
                frame_height
            )
            
            if not roi_valid:
                log_warning(f"Проблема с ROI: {roi_msg}")
            elif corrected_roi:
                log_success(f"ROI валидирован: {roi_msg}")
                # Обновляем ROI если был скорректирован
                if corrected_roi != roi_config.get("roi"):
                    roi_config["roi"] = corrected_roi
                    log_info("ROI обновлён в конфигурации")
    except Exception as e:
        log_error(f"Ошибка при открытии видео: {e}")
        if cap:
            cap.release()
        return
    
    # Инициализация записи видео
    out = None
    if SAVE_OUTPUT_VIDEO and USE_VIDEO_FILE:
        try:
            fps = cap.get(cv2.CAP_PROP_FPS) * OUTPUT_FPS_SCALE
            if fps <= 0:
                fps = 25.0
            frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            fourcc = cv2.VideoWriter_fourcc(*'XVID')
            out = cv2.VideoWriter(OUTPUT_VIDEO_PATH, fourcc, fps, (frame_width, frame_height))
            
            if not out.isOpened():
                log_error(f"Не удалось создать файл: {OUTPUT_VIDEO_PATH}")
                SAVE_OUTPUT_VIDEO = False
            else:
                log_success(f"Запись видео: {OUTPUT_VIDEO_PATH} ({frame_width}x{frame_height}, {fps:.1f} FPS)")
        except Exception as e:
            log_error(f"Ошибка инициализации записи: {e}")
            SAVE_OUTPUT_VIDEO = False
    
    # Переменные состояния
    line_detected = False
    error_active = False
    frame_count = 0
    defects_count = 0
    prev_defect_state = False
    
    # Параметры мини-окон
    SHOW_BINARY_WINDOW = True
    SHOW_GLARE_WINDOW = True
    MINI_WINDOW_SCALE = 0.25
    SHOW_HELP = False
    
    # Настройка полноэкранного режима
    FULLSCREEN = True
    WINDOW_NAME = f"Line Tracker v{VERSION} - Mastics Control"
    window_created = False
    
    # Статистика
    fps_start_time = time.time()
    fps_frame_count = 0
    current_fps = 0.0
    
    log_event("PROCESSING", "Начало обработки видео")
    
    # Основной цикл
    while True:
        try:
            ret, frame = cap.read()
            if not ret:
                log_info("Конец видео")
                break
            
            frame_count += 1
            fps_frame_count += 1
            height, width = frame.shape[:2]
            
            # Расчёт FPS
            current_time = time.time()
            if current_time - fps_start_time >= 1.0:
                current_fps = fps_frame_count / (current_time - fps_start_time)
                fps_frame_count = 0
                fps_start_time = current_time
            
            # Создание окна
            if not window_created:
                cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
                if FULLSCREEN:
                    cv2.setWindowProperty(WINDOW_NAME, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
                window_created = True
                log_event("UI", "Окно создано")
            
            # ==================== ОБРАБОТКА ROI ====================
            # Определяем область для обработки
            if roi_config.get("roi", {}).get("enabled"):
                roi = roi_config["roi"]
                roi_x = max(0, min(roi["x"], width - 1))
                roi_y = max(0, min(roi["y"], height - 1))
                roi_w = min(roi["width"], width - roi_x)
                roi_h = min(roi["height"], height - roi_y)
                
                # Вырезаем ROI для обработки
                roi_frame = frame[roi_y:roi_y+roi_h, roi_x:roi_x+roi_w]
                process_frame = roi_frame
                x_offset, y_offset = roi_x, roi_y
            else:
                process_frame = frame
                x_offset, y_offset = 0, 0
            # =======================================================
            
            # Обработка кадра (в ROI или полном кадре)
            try:
                gray = cv2.cvtColor(process_frame, cv2.COLOR_BGR2GRAY)
                blurred = cv2.GaussianBlur(gray, (5, 5), 0)
                _, binary = cv2.threshold(blurred, THRESHOLD_VALUE, 255, cv2.THRESH_BINARY_INV)
                
                kernel = np.ones((3, 3), np.uint8)
                binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
            except Exception as e:
                log_error(f"Ошибка обработки кадра: {e}")
                continue
            
            # ==================== ФИЛЬТР БЛИКОВ ====================
            glare_fill_mask = None
            if ENABLE_GLARE_FILTER:
                try:
                    _, glare_mask = cv2.threshold(gray, GLARE_THRESHOLD, 255, cv2.THRESH_BINARY)
                    glare_kernel = np.ones((GLARE_KERNEL_SIZE, GLARE_KERNEL_SIZE), np.uint8)
                    glare_mask = cv2.morphologyEx(glare_mask, cv2.MORPH_CLOSE, glare_kernel)
                    glare_contours, _ = cv2.findContours(glare_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                    glare_fill_mask = np.zeros_like(glare_mask)
                    
                    for gc in glare_contours:
                        if cv2.contourArea(gc) >= MIN_GLARE_AREA:
                            cv2.drawContours(glare_fill_mask, [gc], -1, 255, -1)
                    
                    binary_with_filled_glare = binary.copy()
                    binary_with_filled_glare[glare_fill_mask == 255] = 0
                    binary = cv2.morphologyEx(binary_with_filled_glare, cv2.MORPH_CLOSE, kernel)
                except Exception as e:
                    log_warning(f"Ошибка фильтра бликов: {e}")
            # =======================================================
            
            # Поиск контуров (в ROI)
            try:
                contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            except Exception as e:
                log_error(f"Ошибка поиска контуров: {e}")
                contours = []
            
            # Фильтрация и поиск линии
            current_line_width = None
            line_contour = None
            line_contour_offset = None  # Контур с учётом смещения ROI

            for cnt in contours:
                try:
                    area = cv2.contourArea(cnt)
                    if area < MIN_LINE_AREA:
                        continue
                    
                    x, y, w, h = cv2.boundingRect(cnt)
                    if h < MIN_LINE_HEIGHT:
                        continue
                    
                    current_line_width = w
                    line_contour = cnt
                    # Создаём контур со смещением для отрисовки на полном кадре
                    line_contour_offset = cnt + np.array([[x_offset, y_offset]])
                    break
                except Exception as e:
                    log_warning(f"Ошибка обработки контура: {e}")
                    continue
            
            # ==================== ОТРИСОВКА ROI НА ПОЛНОМ КАДРЕ ====================
            if roi_config.get("roi", {}).get("enabled"):
                overlay = frame.copy()
                cv2.rectangle(overlay, (roi_x, roi_y), (roi_x + roi_w, roi_y + roi_h), (0, 255, 0), -1)
                cv2.addWeighted(overlay, 0.15, frame, 0.85, 0, frame)
                cv2.rectangle(frame, (roi_x, roi_y), (roi_x + roi_w, roi_y + roi_h), (0, 255, 0), 2)
                cv2.putText(frame, f"ROI: {roi_w}x{roi_h}", (roi_x, roi_y - 5),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            # =======================================================
            
            # Отрисовка результатов
            status_text = "NO LINE"
            status_color = (0, 0, 255)
            
            if current_line_width is not None:
                line_detected = True
                width_status = "OK"
                
                if current_line_width < MIN_WIDTH_PX:
                    width_status = "TOO NARROW"
                    status_color = (0, 0, 255)
                    error_active = True
                elif current_line_width > MAX_WIDTH_PX:
                    width_status = "TOO WIDE"
                    status_color = (0, 0, 255)
                    error_active = True
                else:
                    width_status = "WIDTH OK"
                    status_color = (0, 255, 0)
                    error_active = False
                
                # Отслеживание дефектов
                if error_active and not prev_defect_state:
                    defects_count += 1
                    log_event("DEFECT", f"Обнаружен дефект: {width_status}, ширина={current_line_width}px")
                
                prev_defect_state = error_active
                
                # Отрисовка
                try:
                    # Используем контур со смещением если ROI включён
                    draw_contour = line_contour_offset if line_contour_offset is not None else line_contour
                    cv2.drawContours(frame, [draw_contour], -1, status_color, 2)
                    
                    # Координаты для прямоугольника (со смещением если ROI)
                    rect_x = x + x_offset
                    rect_y = y + y_offset
                    cv2.rectangle(frame, (rect_x, rect_y), (rect_x + w, rect_y + h), status_color, 2)
                    
                    width_cm = current_line_width * EXPECTED_LINE_WIDTH_CM / EXPECTED_LINE_WIDTH_PX
                    status_text = f"W: {width_cm:.2f} cm ({width_status})"
                    
                    cv2.putText(frame, status_text, (10, 30),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, status_color, 2)
                    cv2.putText(frame, f"Width: {current_line_width} px", (10, 60),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
                except Exception as e:
                    log_warning(f"Ошибка отрисовки: {e}")
            else:
                if line_detected:
                    error_active = True
                    if not prev_defect_state:
                        defects_count += 1
                        log_event("DEFECT", "Линия прервалась")
                    prev_defect_state = True
                line_detected = False
            
            # Отображение ошибки
            if error_active:
                cv2.putText(frame, status_text, (50, height // 2),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 3)
                if (frame_count // 15) % 2 == 0:
                    cv2.rectangle(frame, (0, 0), (width, height), (0, 0, 255), 3)
            
            # ==================== МИНИ-ОКНА ====================
            binary_bgr = cv2.cvtColor(binary, cv2.COLOR_GRAY2BGR)
            mini_width = int(width * MINI_WINDOW_SCALE)
            mini_height = int(height * MINI_WINDOW_SCALE)
            
            if SHOW_BINARY_WINDOW:
                try:
                    binary_resized = cv2.resize(binary_bgr, (mini_width, mini_height))
                    binary_with_label = cv2.copyMakeBorder(
                        binary_resized, 25, 5, 5, 5, cv2.BORDER_CONSTANT, value=(50, 50, 50)
                    )
                    cv2.putText(binary_with_label, "Binary", (10, 18),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
                    
                    y1, y2 = 0, binary_with_label.shape[0]
                    x1, x2 = width - binary_with_label.shape[1], width
                    frame[y1:y2, x1:x2] = binary_with_label
                except Exception as e:
                    log_warning(f"Ошибка отрисовки Binary: {e}")
            
            if ENABLE_GLARE_FILTER and SHOW_GLARE_WINDOW and glare_fill_mask is not None:
                try:
                    glare_resized = cv2.resize(glare_fill_mask, (mini_width, mini_height))
                    glare_bgr = cv2.cvtColor(glare_resized, cv2.COLOR_GRAY2BGR)
                    glare_with_label = cv2.copyMakeBorder(
                        glare_bgr, 25, 5, 5, 5, cv2.BORDER_CONSTANT, value=(50, 50, 50)
                    )
                    cv2.putText(glare_with_label, "Glare Mask", (10, 18),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
                    
                    gh, gw = glare_with_label.shape[:2]
                    y1, y2 = height - gh, height
                    x1, x2 = width - gw, width
                    frame[y1:y2, x1:x2] = glare_with_label
                except Exception as e:
                    log_warning(f"Ошибка отрисовки Glare Mask: {e}")
            
            # Статистика
            stats = {
                'fps': current_fps,
                'frame_count': frame_count,
                'elapsed_time': current_time - start_time,
                'defects_count': defects_count
            }
            draw_statistics(frame, stats)
            
            # Горячие клавиши
            draw_hotkeys(frame, height - 25)
            
            # Экран помощи
            if SHOW_HELP:
                draw_help_overlay(frame)
            # =======================================================
            
            # Показ кадра
            cv2.imshow(WINDOW_NAME, frame)
            
            # Запись видео
            if SAVE_OUTPUT_VIDEO and out is not None:
                out.write(frame)
            
            # Обработка клавиш
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                log_event("EXIT", "Пользователь завершил программу")
                break
            elif key == ord('r'):
                error_active = False
                prev_defect_state = False
                log_event("RESET", "Ошибка сброшена пользователем")
            elif key == ord('b'):
                SHOW_BINARY_WINDOW = not SHOW_BINARY_WINDOW
                log_event("UI", f"Binary окно: {'включено' if SHOW_BINARY_WINDOW else 'выключено'}")
            elif key == ord('g'):
                SHOW_GLARE_WINDOW = not SHOW_GLARE_WINDOW
                log_event("UI", f"Glare окно: {'включено' if SHOW_GLARE_WINDOW else 'выключено'}")
            elif key == ord('h'):
                SHOW_HELP = not SHOW_HELP
                log_event("UI", f"Справка: {'показана' if SHOW_HELP else 'скрыта'}")
            elif key == 27:  # F11/Esc
                FULLSCREEN = not FULLSCREEN
                if FULLSCREEN:
                    cv2.setWindowProperty(WINDOW_NAME, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
                else:
                    cv2.setWindowProperty(WINDOW_NAME, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_NORMAL)
        
        except KeyboardInterrupt:
            log_event("EXIT", "Прервано пользователем (Ctrl+C)")
            break
        except Exception as e:
            log_error(f"Неожиданная ошибка в цикле: {e}")
            continue
    
    # Завершение
    elapsed = time.time() - start_time
    log_info(f"Обработка завершена. Кадры: {frame_count}, Время: {elapsed:.1f}c, Дефекты: {defects_count}")
    
    if out is not None:
        out.release()
        log_success(f"Видео сохранено в {OUTPUT_VIDEO_PATH}")
    
    if cap is not None:
        cap.release()
    
    cv2.destroyAllWindows()
    log_event("STOP", "Программа завершена")
    
    # Итоговый отчёт
    print("\n" + "=" * 60)
    print(" ИТОГИ:")
    print(f"  Обработано кадров: {frame_count}")
    print(f"  Время работы: {elapsed:.1f} секунд")
    print(f"  Средняя скорость: {frame_count/elapsed:.1f} FPS")
    print(f"  Обнаружено дефектов: {defects_count}")
    print("=" * 60)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log_error(f"Критическая ошибка: {e}")
        print(f"\nКритическая ошибка: {e}")
        input("Нажмите Enter для выхода...")
