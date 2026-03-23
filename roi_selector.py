#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ROI Selector - Выделение зоны контроля
Инструмент для выбора области интереса на изображении
"""

import cv2
import numpy as np
import json
import os

CONFIG_FILE = "config.json"
ROI_CONFIG_FILE = "roi_config.json"

class ROISelector:
    def __init__(self):
        self.drawing = False
        self.start_point = None
        self.end_point = None
        self.current_frame = None
        self.roi_selected = False
        self.roi_rect = None  # (x, y, w, h)
        
    def select_roi(self, image):
        """
        Выбор ROI на изображении с помощью мыши
        Возвращает координаты прямоугольника (x, y, w, h)
        """
        self.current_frame = image.copy()
        window_name = "Выберите зону контроля (мышь + Enter для подтверждения)"
        
        cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
        cv2.setMouseCallback(window_name, self.mouse_callback)
        
        print("=" * 50)
        print("Выбор зоны контроля")
        print("=" * 50)
        print("1. Нажмите левую кнопку мыши и перетащите для выделения области")
        print("2. Отпустите кнопку для завершения выделения")
        print("3. Нажмите Enter для подтверждения")
        print("4. Нажмите Esc для отмены")
        print("=" * 50)
        
        while True:
            display_frame = self.current_frame.copy()
            
            # Рисуем выделенную область
            if self.start_point and self.end_point:
                cv2.rectangle(display_frame, 
                             (int(self.start_point[0]), int(self.start_point[1])),
                             (int(self.end_point[0]), int(self.end_point[1])),
                             (0, 255, 0), 2)
                
                # Отображаем размеры
                w = abs(self.end_point[0] - self.start_point[0])
                h = abs(self.end_point[1] - self.start_point[1])
                cv2.putText(display_frame, f"{w}x{h}", 
                           (int(self.start_point[0]), int(self.start_point[1]) - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            
            # Рисуем сохранённый ROI
            if self.roi_selected and self.roi_rect:
                x, y, w, h = self.roi_rect
                cv2.rectangle(display_frame, (x, y), (x + w, y + h), (0, 0, 255), 2)
                cv2.putText(display_frame, f"ROI: {w}x{h}", 
                           (x, y - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            
            cv2.imshow(window_name, display_frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == 13:  # Enter
                break
            elif key == 27:  # Esc
                self.roi_rect = None
                break
        
        cv2.destroyWindow(window_name)
        return self.roi_rect
    
    def mouse_callback(self, event, x, y, flags, param):
        """Обработка событий мыши"""
        if event == cv2.EVENT_LBUTTONDOWN:
            self.drawing = True
            self.start_point = (x, y)
            self.end_point = (x, y)
            
        elif event == cv2.EVENT_MOUSEMOVE:
            if self.drawing:
                self.end_point = (x, y)
                
        elif event == cv2.EVENT_LBUTTONUP:
            self.drawing = False
            self.end_point = (x, y)
            
            # Нормализуем координаты (чтобы x1 < x2, y1 < y2)
            x1 = min(self.start_point[0], self.end_point[0])
            y1 = min(self.start_point[1], self.end_point[1])
            x2 = max(self.start_point[0], self.end_point[0])
            y2 = max(self.start_point[1], self.end_point[1])
            
            self.roi_rect = (x1, y1, x2 - x1, y2 - y1)
            self.roi_selected = True
            print(f"Выделена область: x={x1}, y={y1}, w={x2-x1}, h={y2-y1}")


def load_config():
    """Загрузка конфигурации"""
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return None


def save_roi_config(roi_rect, video_path):
    """Сохранение конфигурации ROI"""
    config = {
        "roi": {
            "enabled": roi_rect is not None,
            "x": roi_rect[0] if roi_rect else 0,
            "y": roi_rect[1] if roi_rect else 0,
            "width": roi_rect[2] if roi_rect else 0,
            "height": roi_rect[3] if roi_rect else 0
        },
        "video_path": video_path,
        "video_width": 0,
        "video_height": 0
    }
    
    with open(ROI_CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=4, ensure_ascii=False)
    
    print(f"ROI сохранён в {ROI_CONFIG_FILE}")
    return config


def load_roi_config():
    """Загрузка конфигурации ROI"""
    if os.path.exists(ROI_CONFIG_FILE):
        with open(ROI_CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return None


def apply_roi(frame, roi_config):
    """Применение ROI к кадру"""
    if not roi_config or not roi_config.get("roi", {}).get("enabled"):
        return frame, None
    
    roi = roi_config["roi"]
    x, y, w, h = roi["x"], roi["y"], roi["width"], roi["height"]
    
    # Проверяем границы
    h_frame, w_frame = frame.shape[:2]
    x = max(0, min(x, w_frame - 1))
    y = max(0, min(y, h_frame - 1))
    w = min(w, w_frame - x)
    h = min(h, h_frame - y)
    
    # Вырезаем ROI
    roi_frame = frame[y:y+h, x:x+w]
    
    # Рисуем рамку ROI на оригинальном кадре
    display_frame = frame.copy()
    cv2.rectangle(display_frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
    cv2.putText(display_frame, "ROI Zone", (x, y - 5),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
    
    return roi_frame, display_frame


def main():
    """Основная функция"""
    # Загружаем конфигурацию
    config = load_config()
    if not config:
        print("Ошибка: не найден файл config.json")
        return
    
    video_path = config["main"].get("video_file_path", "video/0316.mp4")
    
    # Проверяем существование предыдущей конфигурации ROI
    roi_config = load_roi_config()
    
    # Открываем видео
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"Ошибка: не удалось открыть файл {video_path}")
        return
    
    # Получаем первый кадр для выбора ROI
    ret, frame = cap.read()
    if not ret:
        print("Ошибка: не удалось получить кадр из видео")
        return
    
    cap.release()
    
    print(f"\nВидео: {video_path}")
    print(f"Размер кадра: {frame.shape[1]}x{frame.shape[0]}")
    
    if roi_config and roi_config.get("roi", {}).get("enabled"):
        print(f"\nНайден сохранённый ROI: x={roi_config['roi']['x']}, y={roi_config['roi']['y']}, "
              f"w={roi_config['roi']['width']}, h={roi_config['roi']['height']}")
        
        choice = input("Использовать сохранённый ROI? (y/n/s - выбрать новый): ").strip().lower()
        
        if choice == 's':
            roi_config = None
        elif choice == 'n':
            roi_config = None
    
    # Создаём селектор
    selector = ROISelector()
    
    if not roi_config or not roi_config.get("roi", {}).get("enabled"):
        # Выбираем новый ROI
        print("\nВыберите зону контроля на изображении...")
        roi_rect = selector.select_roi(frame)
        
        if roi_rect:
            roi_config = save_roi_config(roi_rect, video_path)
            roi_config["video_width"] = frame.shape[1]
            roi_config["video_height"] = frame.shape[0]
            
            # Пересохраняем с размерами видео
            with open(ROI_CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(roi_config, f, indent=4, ensure_ascii=False)
        else:
            print("ROI не выбран. Обработка будет вестись по всему кадру.")
            roi_config = {"roi": {"enabled": False}}
    
    # Показываем результат
    print("\n" + "=" * 50)
    print("Настройка зоны контроля завершена")
    print("=" * 50)
    
    if roi_config.get("roi", {}).get("enabled"):
        print(f"ROI включён:")
        print(f"  x={roi_config['roi']['x']}, y={roi_config['roi']['y']}")
        print(f"  ширина={roi_config['roi']['width']}, высота={roi_config['roi']['height']}")
    else:
        print("ROI отключён - обработка по всему кадру")
    
    print("\nТеперь запустите line_tracker.py для обработки видео")
    print("=" * 50)


if __name__ == "__main__":
    main()
