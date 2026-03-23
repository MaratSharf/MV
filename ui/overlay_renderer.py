# -*- coding: utf-8 -*-
"""
Отрисовка оверлеев на изображении
"""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from typing import Optional, Tuple, List
from dataclasses import dataclass

from detectors.line_detector import LineDetectionResult
from trackers.line_tracker import TrackingState


@dataclass
class DrawConfig:
    """Конфигурация отрисовки"""
    font_size: int = 20
    font_path: Optional[str] = None
    line_thickness: int = 2
    roi_alpha: float = 0.15
    error_alpha: float = 0.3
    mini_window_scale: float = 0.25


class OverlayRenderer:
    """
    Класс для отрисовки оверлеев на изображении
    
    Отвечает за:
    - Отрисовку контуров и рамок
    - Текстовые надписи с поддержкой кириллицы
    - Мини-окна (Binary, Glare Mask)
    - Статистику и горячие клавиши
    - Экран помощи
    """

    STANDARD_FONTS = [
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/times.ttf",
        "C:/Windows/Fonts/calibri.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/TTF/DejaVuSans.ttf"
    ]

    def __init__(self, config: Optional[DrawConfig] = None):
        """
        Инициализация рендерера
        
        Args:
            config: Конфигурация отрисовки
        """
        self.config = config or DrawConfig()
        self._font = self._load_font()

    def _load_font(self, size: Optional[int] = None) -> ImageFont:
        """Загрузка шрифта с поддержкой кириллицы"""
        font_size = size or self.config.font_size
        
        try:
            if self.config.font_path and hasattr(self.config.font_path, 'exists'):
                if self.config.font_path.exists():
                    return ImageFont.truetype(str(self.config.font_path), font_size)
            
            for fp in self.STANDARD_FONTS:
                if cv2.samples.findFile(fp, False) or cv2.utils.io.fileExists(fp):
                    return ImageFont.truetype(fp, font_size)
        except Exception:
            pass
        
        return ImageFont.load_default()

    def draw_text(
        self,
        img: np.ndarray,
        text: str,
        position: Tuple[int, int],
        font_size: Optional[int] = None,
        color: Tuple[int, int, int] = (255, 255, 255)
    ) -> np.ndarray:
        """
        Отрисовка текста с поддержкой кириллицы
        
        Args:
            img: Изображение BGR
            text: Текст
            position: Позиция (x, y)
            font_size: Размер шрифта
            color: Цвет BGR
            
        Returns:
            Изображение с текстом
        """
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(img_rgb)
        draw = ImageDraw.Draw(pil_image)

        font = self._load_font(font_size)
        draw.text(position, text, font=font, fill=(color[2], color[1], color[0]))

        return cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)

    def draw_detection_result(
        self,
        frame: np.ndarray,
        result: LineDetectionResult,
        roi: Optional[dict] = None
    ) -> np.ndarray:
        """
        Отрисовка результатов детекции
        
        Args:
            frame: Кадр
            result: Результат детекции
            roi: Область интереса
            
        Returns:
            Кадр с отрисованными результатами
        """
        # Отрисовка ROI
        if roi and roi.get('enabled'):
            overlay = frame.copy()
            cv2.rectangle(
                overlay, 
                (roi['x'], roi['y']), 
                (roi['x'] + roi['width'], roi['y'] + roi['height']),
                (0, 255, 0), 
                -1
            )
            cv2.addWeighted(overlay, self.config.roi_alpha, frame, 1 - self.config.roi_alpha, 0, frame)
            cv2.rectangle(
                frame, 
                (roi['x'], roi['y']), 
                (roi['x'] + roi['width'], roi['y'] + roi['height']),
                (0, 255, 0), 
                2
            )
            cv2.putText(
                frame, 
                f"ROI: {roi['width']}x{roi['height']}", 
                (roi['x'], roi['y'] - 5),
                cv2.FONT_HERSHEY_SIMPLEX, 
                0.6, 
                (0, 255, 0), 
                2
            )

        # Отрисовка контура и рамки
        if result.detected and result.contour is not None:
            color = (0, 255, 0) if result.is_valid else (0, 0, 255)
            cv2.drawContours(frame, [result.contour], -1, color, self.config.line_thickness)
            
            if result.bounding_rect:
                x, y, w, h = result.bounding_rect
                cv2.rectangle(frame, (x, y), (x + w, y + h), color, self.config.line_thickness)

        return frame

    def draw_status_bar(
        self,
        frame: np.ndarray,
        result: LineDetectionResult,
        position: Tuple[int, int] = (10, 30)
    ) -> np.ndarray:
        """
        Отрисовка статусной строки
        
        Args:
            frame: Кадр
            result: Результат детекции
            position: Позиция
            
        Returns:
            Кадр со статусной строкой
        """
        if result.detected:
            color = (0, 255, 0) if result.is_valid else (0, 0, 255)
            status_text = f"W: {result.width_cm:.2f} cm ({result.status})"
            
            cv2.putText(
                frame, 
                status_text, 
                position,
                cv2.FONT_HERSHEY_SIMPLEX, 
                0.7, 
                color, 
                2
            )
            cv2.putText(
                frame, 
                f"Width: {result.width_px} px", 
                (position[0], position[1] + 30),
                cv2.FONT_HERSHEY_SIMPLEX, 
                0.6, 
                (255, 255, 255), 
                1
            )
        else:
            cv2.putText(
                frame, 
                "NO LINE", 
                position,
                cv2.FONT_HERSHEY_SIMPLEX, 
                0.7, 
                (0, 0, 255), 
                2
            )

        return frame

    def draw_error_overlay(
        self,
        frame: np.ndarray,
        error_active: bool,
        frame_count: int
    ) -> np.ndarray:
        """
        Отрисовка индикатора ошибки
        
        Args:
            frame: Кадр
            error_active: Флаг активной ошибки
            frame_count: Счётчик кадров
            
        Returns:
            Кадр с индикатором ошибки
        """
        if not error_active:
            return frame

        height, width = frame.shape[:2]
        
        # Мигающая рамка
        if (frame_count // 15) % 2 == 0:
            cv2.rectangle(frame, (0, 0), (width, height), (0, 0, 255), 3)

        return frame

    def draw_mini_windows(
        self,
        frame: np.ndarray,
        binary: np.ndarray,
        glare_mask: Optional[np.ndarray],
        show_binary: bool = True,
        show_glare: bool = True
    ) -> np.ndarray:
        """
        Отрисовка мини-окон (Binary, Glare Mask)
        
        Args:
            frame: Кадр
            binary: Бинарная маска
            glare_mask: Маска бликов
            show_binary: Показывать Binary окно
            show_glare: Показывать Glare окно
            
        Returns:
            Кадр с мини-окнами
        """
        height, width = frame.shape[:2]
        mini_w = int(width * self.config.mini_window_scale)
        mini_h = int(height * self.config.mini_window_scale)

        # Binary окно
        if show_binary:
            binary_bgr = cv2.cvtColor(binary, cv2.COLOR_GRAY2BGR)
            binary_resized = cv2.resize(binary_bgr, (mini_w, mini_h))
            binary_with_label = cv2.copyMakeBorder(
                binary_resized, 
                25, 5, 5, 5, 
                cv2.BORDER_CONSTANT, 
                value=(50, 50, 50)
            )
            cv2.putText(
                binary_with_label, 
                "Binary", 
                (10, 18),
                cv2.FONT_HERSHEY_SIMPLEX, 
                0.5, 
                (0, 255, 0), 
                1
            )

            y1, y2 = 0, binary_with_label.shape[0]
            x1, x2 = width - binary_with_label.shape[1], width
            frame[y1:y2, x1:x2] = binary_with_label

        # Glare Mask окно
        if show_glare and glare_mask is not None:
            glare_resized = cv2.resize(glare_mask, (mini_w, mini_h))
            glare_bgr = cv2.cvtColor(glare_resized, cv2.COLOR_GRAY2BGR)
            glare_with_label = cv2.copyMakeBorder(
                glare_bgr, 
                25, 5, 5, 5, 
                cv2.BORDER_CONSTANT, 
                value=(50, 50, 50)
            )
            cv2.putText(
                glare_with_label, 
                "Glare Mask", 
                (10, 18),
                cv2.FONT_HERSHEY_SIMPLEX, 
                0.5, 
                (0, 255, 255), 
                1
            )

            gh, gw = glare_with_label.shape[:2]
            y1, y2 = height - gh, height
            x1, x2 = width - gw, width
            frame[y1:y2, x1:x2] = glare_with_label

        return frame

    def draw_statistics(
        self,
        frame: np.ndarray,
        stats: dict
    ) -> np.ndarray:
        """
        Отрисовка статистики
        
        Args:
            frame: Кадр
            stats: Статистика {'fps', 'frame_count', 'elapsed_time', 'defects_count'}
            
        Returns:
            Кадр со статистикой
        """
        y_start = frame.shape[0] - 100
        cv2.rectangle(
            frame, 
            (10, y_start), 
            (250, frame.shape[0] - 10), 
            (40, 40, 40), 
            -1
        )

        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.5

        cv2.putText(
            frame, 
            f"FPS: {stats['fps']:.1f}", 
            (20, y_start + 20),
            font, 
            font_scale, 
            (0, 255, 0), 
            1
        )
        cv2.putText(
            frame, 
            f"Frames: {stats['frame_count']}", 
            (20, y_start + 40),
            font, 
            font_scale, 
            (200, 200, 200), 
            1
        )
        cv2.putText(
            frame, 
            f"Time: {stats['elapsed_time']:.1f}s", 
            (20, y_start + 60),
            font, 
            font_scale, 
            (200, 200, 200), 
            1
        )

        if stats.get('defects_count', 0) > 0:
            cv2.putText(
                frame, 
                f"Defects: {stats['defects_count']}", 
                (20, y_start + 80),
                font, 
                font_scale, 
                (0, 0, 255), 
                1
            )

        return frame

    def draw_hotkeys(
        self,
        frame: np.ndarray,
        y_position: int
    ) -> np.ndarray:
        """
        Отрисовка горячих клавиш
        
        Args:
            frame: Кадр
            y_position: Позиция Y
            
        Returns:
            Кадр с горячими клавишами
        """
        hotkeys = [
            ("Q", "Exit"),
            ("R", "Reset"),
            ("B", "Binary"),
            ("G", "Glare"),
            ("F11", "Fullscr"),
            ("H", "Help"),
            ("S", "ROI Select"),
            ("E", "Export CSV")
        ]

        x_start = 10
        frame_width = frame.shape[1]

        for i, (key, desc) in enumerate(hotkeys):
            x = x_start + (i * 120)
            if x + 110 > frame_width:
                break

            # Фон
            cv2.rectangle(
                frame, 
                (x, y_position - 15), 
                (x + 110, y_position + 5), 
                (40, 40, 40), 
                -1
            )

            # Клавиша
            cv2.putText(
                frame, 
                key, 
                (x + 5, y_position + 5),
                cv2.FONT_HERSHEY_SIMPLEX, 
                0.5, 
                (0, 255, 255), 
                1, 
                cv2.LINE_AA
            )

            # Описание
            cv2.putText(
                frame, 
                desc, 
                (x + 35, y_position + 5),
                cv2.FONT_HERSHEY_SIMPLEX, 
                0.4, 
                (180, 180, 180), 
                1
            )

        return frame

    def draw_help_overlay(self, frame: np.ndarray) -> np.ndarray:
        """
        Отрисовка экрана помощи
        
        Args:
            frame: Кадр
            
        Returns:
            Кадр с оверлеем помощи
        """
        overlay = frame.copy()
        h, w = frame.shape[:2]

        # Полупрозрачный фон
        cv2.rectangle(overlay, (w//4, h//4), (3*w//4, 3*h//4), (0, 0, 0), -1)
        cv2.addWeighted(overlay, self.config.error_alpha, frame, 1 - self.config.error_alpha, 0, frame)

        # Заголовок
        cv2.putText(
            frame, 
            "HELP", 
            (w//2 - 40, h//2 - 100),
            cv2.FONT_HERSHEY_SIMPLEX, 
            1.2, 
            (0, 255, 255), 
            2
        )

        # Клавиши
        help_text = [
            "Q - Exit program",
            "R - Reset error",
            "B - Toggle Binary view",
            "G - Toggle Glare Mask",
            "F11 - Toggle fullscreen",
            "H - Show/hide this help",
            "S - Select ROI",
            "E - Export defects to CSV",
            "",
            "Press any key to continue"
        ]

        for i, text in enumerate(help_text):
            color = (0, 255, 255) if text.startswith(("Q -", "R -", "S -", "E -")) else (200, 200, 200)
            cv2.putText(
                frame, 
                text, 
                (w//2 - 150, h//2 - 40 + i * 25),
                cv2.FONT_HERSHEY_SIMPLEX, 
                0.6, 
                color, 
                1
            )

        return frame
