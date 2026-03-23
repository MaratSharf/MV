# -*- coding: utf-8 -*-
"""
Детектор линий
Обнаружение и измерение ширины линии на изображении
"""
import cv2
import numpy as np
from dataclasses import dataclass
from typing import Optional, List, Tuple

from utils.logger import log_warning


@dataclass
class LineDetectionResult:
    """Результат детекции линии"""
    detected: bool = False
    width_px: Optional[int] = None
    width_cm: Optional[float] = None
    contour: Optional[np.ndarray] = None
    bounding_rect: Optional[Tuple[int, int, int, int]] = None  # (x, y, w, h)
    status: str = "NO LINE"  # NO LINE, OK, TOO NARROW, TOO WIDE
    is_valid: bool = False


class LineDetector:
    """
    Класс для обнаружения и измерения ширины линий
    
    Attributes:
        config: Конфигурация детектора
        expected_width_px: Ожидаемая ширина линии в пикселях
        expected_width_cm: Ожидаемая ширина линии в сантиметрах
        min_width_px: Минимальная допустимая ширина
        max_width_px: Максимальная допустимая ширина
    """

    def __init__(
        self,
        threshold_value: int = 70,
        min_line_area: int = 500,
        min_line_height: int = 100,
        expected_line_width_px: int = 100,
        expected_line_width_cm: float = 3.0,
        width_tolerance_percent: int = 20,
        enable_glare_filter: bool = True,
        glare_threshold: int = 220,
        min_glare_area: int = 100,
        glare_kernel_size: int = 5
    ):
        """
        Инициализация детектора линий
        
        Args:
            threshold_value: Порог бинаризации
            min_line_area: Минимальная площадь контура
            min_line_height: Минимальная высота линии
            expected_line_width_px: Ожидаемая ширина в пикселях
            expected_line_width_cm: Ожидаемая ширина в сантиметрах
            width_tolerance_percent: Допуск ширины в процентах
            enable_glare_filter: Включить фильтр бликов
            glare_threshold: Порог яркости для бликов
            min_glare_area: Минимальная площадь блика
            glare_kernel_size: Размер ядра морфологии для бликов
        """
        self.threshold_value = threshold_value
        self.min_line_area = min_line_area
        self.min_line_height = min_line_height
        self.expected_width_px = expected_line_width_px
        self.expected_width_cm = expected_line_width_cm
        self.width_tolerance_percent = width_tolerance_percent
        self.enable_glare_filter = enable_glare_filter
        self.glare_threshold = glare_threshold
        self.min_glare_area = min_glare_area
        self.glare_kernel_size = glare_kernel_size
        
        # Вычисление допустимого диапазона
        self.min_width_px, self.max_width_px = self._calculate_width_range()
        
        # Ядро морфологии
        self.kernel = np.ones((3, 3), np.uint8)

    def _calculate_width_range(self) -> Tuple[int, int]:
        """Вычисление допустимого диапазона ширины"""
        min_w = int(self.expected_width_px * 
                   (100 - self.width_tolerance_percent) / 100)
        max_w = int(self.expected_width_px * 
                   (100 + self.width_tolerance_percent) / 100)
        return min_w, max_w

    def set_parameters(self, **kwargs):
        """Обновление параметров детектора"""
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
        
        # Пересчёт диапазона ширины
        if any(k in kwargs for k in ['expected_width_px', 'width_tolerance_percent']):
            self.min_width_px, self.max_width_px = self._calculate_width_range()

    def preprocess(self, frame: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Предобработка изображения
        
        Args:
            frame: Входное изображение BGR
            
        Returns:
            (gray, binary) - изображение в оттенках серого и бинарная маска
        """
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        _, binary = cv2.threshold(
            blurred, 
            self.threshold_value, 
            255, 
            cv2.THRESH_BINARY_INV
        )
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, self.kernel)
        
        return gray, binary

    def detect_glare(
        self, 
        gray: np.ndarray, 
        binary: np.ndarray
    ) -> Tuple[Optional[np.ndarray], np.ndarray]:
        """
        Обнаружение и маскирование бликов
        
        Args:
            gray: Изображение в оттенках серого
            binary: Бинарная маска
            
        Returns:
            (glare_mask, binary_clean) - маска бликов и очищенная бинарная маска
        """
        if not self.enable_glare_filter:
            return None, binary
        
        try:
            # Маска бликов
            _, glare_mask = cv2.threshold(
                gray, 
                self.glare_threshold, 
                255, 
                cv2.THRESH_BINARY
            )
            
            # Морфологическая обработка
            glare_kernel = np.ones(
                (self.glare_kernel_size, self.glare_kernel_size), 
                np.uint8
            )
            glare_mask = cv2.morphologyEx(
                glare_mask, 
                cv2.MORPH_CLOSE, 
                glare_kernel
            )
            
            # Фильтрация по площади
            contours, _ = cv2.findContours(
                glare_mask, 
                cv2.RETR_EXTERNAL, 
                cv2.CHAIN_APPROX_SIMPLE
            )
            
            glare_fill_mask = np.zeros_like(glare_mask)
            for cnt in contours:
                if cv2.contourArea(cnt) >= self.min_glare_area:
                    cv2.drawContours(glare_fill_mask, [cnt], -1, 255, -1)
            
            # Удаление бликов из бинарной маски
            binary_clean = binary.copy()
            binary_clean[glare_fill_mask == 255] = 0
            binary_clean = cv2.morphologyEx(binary_clean, cv2.MORPH_CLOSE, self.kernel)
            
            return glare_fill_mask, binary_clean
            
        except Exception as e:
            log_warning(f"Ошибка фильтра бликов: {e}")
            return None, binary

    def find_line(
        self, 
        binary: np.ndarray,
        offset_x: int = 0,
        offset_y: int = 0
    ) -> LineDetectionResult:
        """
        Поиск линии на бинарном изображении
        
        Args:
            binary: Бинарная маска
            offset_x: Смещение по X (для ROI)
            offset_y: Смещение по Y (для ROI)
            
        Returns:
            LineDetectionResult - результат детекции
        """
        try:
            contours, _ = cv2.findContours(
                binary, 
                cv2.RETR_EXTERNAL, 
                cv2.CHAIN_APPROX_SIMPLE
            )
        except Exception as e:
            log_warning(f"Ошибка поиска контуров: {e}")
            return LineDetectionResult()

        for cnt in contours:
            try:
                area = cv2.contourArea(cnt)
                if area < self.min_line_area:
                    continue

                x, y, w, h = cv2.boundingRect(cnt)
                if h < self.min_line_height:
                    continue

                # Линия найдена
                width_cm = w * self.expected_width_cm / self.expected_width_px
                
                # Определение статуса
                if w < self.min_width_px:
                    status = "TOO NARROW"
                    is_valid = False
                elif w > self.max_width_px:
                    status = "TOO WIDE"
                    is_valid = False
                else:
                    status = "OK"
                    is_valid = True

                # Контур со смещением
                cnt_offset = cnt + np.array([[offset_x, offset_y]])

                return LineDetectionResult(
                    detected=True,
                    width_px=w,
                    width_cm=width_cm,
                    contour=cnt_offset,
                    bounding_rect=(x + offset_x, y + offset_y, w, h),
                    status=status,
                    is_valid=is_valid
                )

            except Exception as e:
                log_warning(f"Ошибка обработки контура: {e}")
                continue

        return LineDetectionResult()

    def process(
        self, 
        frame: np.ndarray,
        roi: Optional[dict] = None
    ) -> Tuple[LineDetectionResult, np.ndarray, Optional[np.ndarray]]:
        """
        Полный цикл обработки кадра
        
        Args:
            frame: Входное изображение BGR
            roi: Область интереса {'x', 'y', 'width', 'height', 'enabled'}
            
        Returns:
            (result, binary, glare_mask) - результат, бинарная маска, маска бликов
        """
        # Применение ROI
        if roi and roi.get('enabled'):
            x = max(0, roi['x'])
            y = max(0, roi['y'])
            w = min(roi['width'], frame.shape[1] - x)
            h = min(roi['height'], frame.shape[0] - y)
            process_frame = frame[y:y+h, x:x+w]
            offset_x, offset_y = x, y
        else:
            process_frame = frame
            offset_x, offset_y = 0, 0

        # Предобработка
        gray, binary = self.preprocess(process_frame)
        
        # Фильтр бликов
        glare_mask, binary_clean = self.detect_glare(gray, binary)
        
        # Поиск линии
        result = self.find_line(binary_clean, offset_x, offset_y)

        return result, binary, glare_mask
