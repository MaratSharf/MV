# -*- coding: utf-8 -*-
"""
Модуль записи видео
"""
import cv2
import numpy as np
from typing import Optional

from utils.logger import log_success, log_error, log_warning


class VideoRecorder:
    """
    Класс для записи видео
    
    Отвечает за:
    - Инициализацию VideoWriter
    - Запись кадров
    - Корректное завершение записи
    """

    def __init__(
        self,
        output_path: str = "video/output_result.avi",
        fps_scale: float = 1.0,
        enabled: bool = True
    ):
        """
        Инициализация рекордера
        
        Args:
            output_path: Путь к выходному файлу
            fps_scale: Масштаб FPS относительно исходного
            enabled: Включена ли запись
        """
        self.output_path = output_path
        self.fps_scale = fps_scale
        self.enabled = enabled
        self._writer: Optional[cv2.VideoWriter] = None
        self._fps: float = 0.0
        self._frame_count: int = 0

    def initialize(self, cap: cv2.VideoCapture) -> bool:
        """
        Инициализация записывающего устройства
        
        Args:
            cap: Захват видео (для получения параметров)
            
        Returns:
            bool успешности инициализации
        """
        if not self.enabled:
            return True

        try:
            # Получение параметров исходного видео
            fps = cap.get(cv2.CAP_PROP_FPS) * self.fps_scale
            if fps <= 0:
                fps = 25.0
                log_warning("FPS не определён, используется 25.0")
            
            frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

            if frame_width <= 0 or frame_height <= 0:
                log_error("Некорректное разрешение видео")
                return False

            # Создание VideoWriter
            fourcc = cv2.VideoWriter_fourcc(*'XVID')
            self._writer = cv2.VideoWriter(
                self.output_path, 
                fourcc, 
                fps, 
                (frame_width, frame_height)
            )

            if not self._writer.isOpened():
                log_error(f"Не удалось создать файл: {self.output_path}")
                self.enabled = False
                return False

            self._fps = fps
            log_success(
                f"Запись видео: {self.output_path} "
                f"({frame_width}x{frame_height}, {fps:.1f} FPS)"
            )
            return True

        except Exception as e:
            log_error(f"Ошибка инициализации записи: {e}")
            self.enabled = False
            return False

    def write(self, frame: np.ndarray):
        """
        Запись кадра
        
        Args:
            frame: Кадр для записи
        """
        if not self.enabled or self._writer is None:
            return

        try:
            self._writer.write(frame)
            self._frame_count += 1
        except Exception as e:
            log_warning(f"Ошибка записи кадра: {e}")

    def release(self) -> bool:
        """
        Завершение записи
        
        Returns:
            bool успешности завершения
        """
        if self._writer is not None:
            try:
                self._writer.release()
                log_success(f"Видео сохранено в {self.output_path} ({self._frame_count} кадров)")
                return True
            except Exception as e:
                log_error(f"Ошибка при завершении записи: {e}")
                return False
        return True

    @property
    def fps(self) -> float:
        """Получение FPS записи"""
        return self._fps

    @property
    def frame_count(self) -> int:
        """Получение количества записанных кадров"""
        return self._frame_count

    def __enter__(self):
        """Контекстный менеджер (вход)"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Контекстный менеджер (выход)"""
        self.release()
