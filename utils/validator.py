#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Модуль валидации для Line Tracker
Проверяет корректность конфигурации и ROI
"""

import os
import cv2


class ConfigValidator:
    """Класс для валидации конфигурации"""
    
    @staticmethod
    def validate_video_path(video_path):
        """
        Проверка пути к видеофайлу
        
        Returns:
            tuple: (is_valid, message)
        """
        if not video_path:
            return False, "Путь к видео не указан"
        
        if not os.path.exists(video_path):
            return False, f"Файл не найден: {video_path}"
        
        # Проверка расширения
        valid_extensions = ['.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv']
        ext = os.path.splitext(video_path)[1].lower()
        if ext not in valid_extensions:
            return False, f"Неподдерживаемый формат: {ext}"
        
        # Проверка возможности открытия
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            cap.release()
            return False, "Не удалось открыть видеофайл"
        
        # Получение информации о видео
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        cap.release()
        
        if width <= 0 or height <= 0:
            return False, "Некорректное разрешение видео"
        
        if fps <= 0:
            return False, "Некорректный FPS видео"
        
        return True, f"Видео: {width}x{height}, {fps:.1f} FPS, {total_frames} кадров"
    
    @staticmethod
    def validate_camera(camera_index=0):
        """
        Проверка камеры
        
        Returns:
            tuple: (is_valid, message)
        """
        cap = cv2.VideoCapture(camera_index)
        if not cap.isOpened():
            return False, f"Камера {camera_index} недоступна"
        
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        cap.release()
        
        if width <= 0 or height <= 0:
            return False, "Не удалось получить разрешение камеры"
        
        return True, f"Камера: {width}x{height}"
    
    @staticmethod
    def validate_roi(roi_config, frame_width, frame_height):
        """
        Проверка корректности ROI
        
        Args:
            roi_config: dict с параметрами ROI
            frame_width: ширина кадра
            frame_height: высота кадра
        
        Returns:
            tuple: (is_valid, message, corrected_roi)
        """
        if not roi_config or not roi_config.get("enabled"):
            return True, "ROI отключён", None
        
        x = roi_config.get("x", 0)
        y = roi_config.get("y", 0)
        w = roi_config.get("width", 0)
        h = roi_config.get("height", 0)
        
        errors = []
        warnings = []
        
        # Проверка размеров
        if w <= 0 or h <= 0:
            errors.append("Некорректные размеры ROI")
            return False, "; ".join(errors), None
        
        if w > frame_width or h > frame_height:
            warnings.append(f"ROI больше размера кадра ({w}x{h} > {frame_width}x{frame_height})")
        
        # Проверка выхода за границы
        corrected_x = max(0, min(x, frame_width - 1))
        corrected_y = max(0, min(y, frame_height - 1))
        corrected_w = min(w, frame_width - corrected_x)
        corrected_h = min(h, frame_height - corrected_y)
        
        if corrected_x != x or corrected_y != y or corrected_w != w or corrected_h != h:
            warnings.append(f"ROI скорректирован: ({x},{y},{w}x{h}) → ({corrected_x},{corrected_y},{corrected_w}x{corrected_h})")
        
        # Проверка минимального размера
        if corrected_w < 50 or corrected_h < 50:
            errors.append(f"ROI слишком мал: {corrected_w}x{corrected_h} (минимум 50x50)")
        
        if errors:
            return False, "; ".join(errors), None
        
        corrected_roi = {
            "enabled": True,
            "x": corrected_x,
            "y": corrected_y,
            "width": corrected_w,
            "height": corrected_h
        }
        
        message = f"ROI: {corrected_w}x{corrected_h} в ({corrected_x}, {corrected_y})"
        if warnings:
            message += " | " + "; ".join(warnings)
        
        return True, message, corrected_roi
    
    @staticmethod
    def validate_processing_params(config):
        """
        Проверка параметров обработки
        
        Returns:
            tuple: (is_valid, messages)
        """
        messages = []
        is_valid = True
        
        # Порог бинаризации
        threshold = config.get("threshold_value", 70)
        if not 0 <= threshold <= 255:
            messages.append(f"⚠ Порог бинаризации вне диапазона (0-255): {threshold}")
            is_valid = False
        
        # Минимальная площадь
        min_area = config.get("min_line_area", 500)
        if min_area <= 0:
            messages.append(f"⚠ Мин. площадь должна быть > 0: {min_area}")
            is_valid = False
        
        # Минимальная высота
        min_height = config.get("min_line_height", 100)
        if min_height <= 0:
            messages.append(f"⚠ Мин. высота должна быть > 0: {min_height}")
            is_valid = False
        
        # Параметры фильтра бликов
        if config.get("enable_glare_filter"):
            glare_threshold = config.get("glare_threshold", 220)
            if not 0 <= glare_threshold <= 255:
                messages.append(f"⚠ Порог бликов вне диапазона (0-255): {glare_threshold}")
                is_valid = False
            
            kernel_size = config.get("glare_kernel_size", 5)
            if kernel_size < 3 or kernel_size > 15 or kernel_size % 2 == 0:
                messages.append(f"⚠ Размер ядра должен быть нечётным (3-15): {kernel_size}")
                is_valid = False
        
        if is_valid:
            messages.append("✓ Все параметры обработки корректны")
        
        return is_valid, messages
    
    @staticmethod
    def validate_output_params(config):
        """
        Проверка параметров вывода
        
        Returns:
            tuple: (is_valid, messages)
        """
        messages = []
        is_valid = True
        
        if config.get("save_output_video"):
            output_path = config.get("output_video_path", "")
            
            if not output_path:
                messages.append("⚠ Путь к выходному файлу не указан")
                is_valid = False
            else:
                # Проверка директории
                output_dir = os.path.dirname(output_path)
                if output_dir and not os.path.exists(output_dir):
                    messages.append(f"⚠ Директория не существует: {output_dir}")
                    # Пытаемся создать
                    try:
                        os.makedirs(output_dir, exist_ok=True)
                        messages.append(f"✓ Директория создана: {output_dir}")
                    except Exception as e:
                        messages.append(f"✗ Не удалось создать директорию: {e}")
                        is_valid = False
            
            fps_scale = config.get("output_fps_scale", 1.0)
            if fps_scale <= 0:
                messages.append(f"⚠ Масштаб FPS должен быть > 0: {fps_scale}")
                is_valid = False
        
        if is_valid:
            messages.append("✓ Параметры вывода корректны")
        
        return is_valid, messages


def validate_all(config, roi_config=None, frame_size=None):
    """
    Комплексная проверка всей конфигурации
    
    Returns:
        dict: результаты проверок
    """
    results = {
        "video": {"valid": False, "message": ""},
        "roi": {"valid": False, "message": "", "corrected": None},
        "processing": {"valid": False, "messages": []},
        "output": {"valid": False, "messages": []},
        "overall": False
    }
    
    # Проверка видео
    if config.get("main", {}).get("use_video_file"):
        video_path = config["main"].get("video_file_path", "")
        results["video"] = {
            "valid": ConfigValidator.validate_video_path(video_path)[0],
            "message": ConfigValidator.validate_video_path(video_path)[1]
        }
    else:
        cam_result = ConfigValidator.validate_camera()
        results["video"] = {
            "valid": cam_result[0],
            "message": cam_result[1]
        }
    
    # Проверка ROI
    if frame_size and roi_config:
        roi_result = ConfigValidator.validate_roi(
            roi_config.get("roi", {}),
            frame_size[0],
            frame_size[1]
        )
        results["roi"] = {
            "valid": roi_result[0],
            "message": roi_result[1],
            "corrected": roi_result[2]
        }
    
    # Проверка параметров обработки
    proc_result = ConfigValidator.validate_processing_params(
        config.get("processing", {})
    )
    results["processing"] = {
        "valid": proc_result[0],
        "messages": proc_result[1]
    }
    
    # Проверка параметров вывода
    out_result = ConfigValidator.validate_output_params(
        config.get("output", {})
    )
    results["output"] = {
        "valid": out_result[0],
        "messages": out_result[1]
    }
    
    # Общий результат
    results["overall"] = (
        results["video"]["valid"] and
        results["roi"]["valid"] and
        results["processing"]["valid"] and
        results["output"]["valid"]
    )
    
    return results


def main():
    """Тестирование валидатора"""
    print("Тестирование ConfigValidator")
    print("=" * 50)
    
    # Тест валидации видео
    is_valid, message = ConfigValidator.validate_video_path("video/0316.mp4")
    print(f"Видео: {'✓' if is_valid else '✗'} {message}")
    
    # Тест валидации ROI
    roi_config = {
        "enabled": True,
        "x": 100,
        "y": 100,
        "width": 200,
        "height": 300
    }
    is_valid, message, corrected = ConfigValidator.validate_roi(roi_config, 640, 480)
    print(f"ROI: {'✓' if is_valid else '✗'} {message}")


if __name__ == "__main__":
    main()
