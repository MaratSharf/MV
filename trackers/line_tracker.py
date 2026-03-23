# -*- coding: utf-8 -*-
"""
Трекер линий
Отслеживание состояния линии во времени
"""
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime
import time

from utils.logger import log_event


@dataclass
class TrackingState:
    """Состояние трекинга"""
    line_detected: bool = False
    error_active: bool = False
    defects_count: int = 0
    consecutive_valid_frames: int = 0
    consecutive_invalid_frames: int = 0
    last_detection_time: Optional[float] = None
    last_defect_time: Optional[float] = None
    defect_history: list = field(default_factory=list)

    def reset(self):
        """Сброс состояния"""
        self.line_detected = False
        self.error_active = False
        self.consecutive_valid_frames = 0
        self.consecutive_invalid_frames = 0
        self.last_detection_time = None
        self.last_defect_time = None


class LineTracker:
    """
    Класс для отслеживания состояния линии во времени
    
    Отвечает за:
    - Отслеживание непрерывности детекции линии
    - Подсчёт дефектов (потеря линии, отклонение ширины)
    - Ведение истории дефектов
    """

    def __init__(
        self,
        min_consecutive_frames: int = 3,
        defect_cooldown_frames: int = 30
    ):
        """
        Инициализация трекера
        
        Args:
            min_consecutive_frames: Минимум кадров для подтверждения состояния
            defect_cooldown_frames: Задержка между регистрацией дефектов
        """
        self.min_consecutive_frames = min_consecutive_frames
        self.defect_cooldown_frames = defect_cooldown_frames
        self.state = TrackingState()
        self._frame_count = 0

    def update(self, detection_result) -> TrackingState:
        """
        Обновление состояния трекера
        
        Args:
            detection_result: Результат детекции линии
            
        Returns:
            TrackingState - обновлённое состояние
        """
        self._frame_count += 1
        current_time = time.time()

        if detection_result.detected:
            self.state.line_detected = True
            self.state.last_detection_time = current_time
            self.state.consecutive_valid_frames += 1
            self.state.consecutive_invalid_frames = 0

            if detection_result.is_valid:
                self.state.error_active = False
            else:
                self.state.error_active = True
                self._register_defect(
                    defect_type=detection_result.status,
                    width_px=detection_result.width_px,
                    timestamp=current_time
                )
        else:
            self.state.consecutive_invalid_frames += 1
            
            # Потеря линии считается дефектом если линия была обнаружена
            if self.state.line_detected:
                self.state.error_active = True
                self._register_defect(
                    defect_type="LINE LOST",
                    width_px=None,
                    timestamp=current_time
                )
            
            self.state.line_detected = False

        return self.state

    def _register_defect(
        self, 
        defect_type: str,
        width_px: Optional[int],
        timestamp: float
    ):
        """
        Регистрация дефекта
        
        Args:
            defect_type: Тип дефекта
            width_px: Ширина линии (если известна)
            timestamp: Время обнаружения
        """
        # Проверка cooldown
        if self.state.last_defect_time:
            frames_since_last = self._frame_count - self.state.defects_count
            if frames_since_last < self.defect_cooldown_frames:
                return

        self.state.defects_count += 1
        self.state.last_defect_time = timestamp
        
        defect_record = {
            'type': defect_type,
            'width_px': width_px,
            'timestamp': timestamp,
            'datetime': datetime.fromtimestamp(timestamp).isoformat(),
            'frame': self._frame_count
        }
        
        self.state.defect_history.append(defect_record)
        
        log_event(
            "DEFECT", 
            f"{defect_type}, ширина={width_px}px, кадр={self._frame_count}"
        )

    def reset(self):
        """Сброс состояния трекера"""
        self.state.reset()
        self._frame_count = 0
        log_event("RESET", "Трекер сброшен пользователем")

    def get_statistics(self) -> dict:
        """
        Получение статистики трекинга
        
        Returns:
            dict со статистикой
        """
        return {
            'total_frames': self._frame_count,
            'line_detected': self.state.line_detected,
            'error_active': self.state.error_active,
            'defects_count': self.state.defects_count,
            'consecutive_valid_frames': self.state.consecutive_valid_frames,
            'consecutive_invalid_frames': self.state.consecutive_invalid_frames,
            'detection_rate': (
                self.state.consecutive_valid_frames / self._frame_count 
                if self._frame_count > 0 else 0
            )
        }

    def get_defect_log(self) -> list:
        """
        Получение журнала дефектов
        
        Returns:
            list с записями о дефектах
        """
        return self.state.defect_history.copy()

    def export_defects_csv(self, filepath: str) -> bool:
        """
        Экспорт дефектов в CSV
        
        Args:
            filepath: Путь к файлу
            
        Returns:
            bool успешности экспорта
        """
        import csv
        
        try:
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Frame', 'Timestamp', 'DateTime', 'Type', 'Width_px'])
                
                for defect in self.state.defect_history:
                    writer.writerow([
                        defect['frame'],
                        defect['timestamp'],
                        defect['datetime'],
                        defect['type'],
                        defect['width_px'] or ''
                    ])
            
            log_event("EXPORT", f"Дефекты экспортированы в {filepath}")
            return True
            
        except Exception as e:
            log_event("EXPORT_ERROR", f"Ошибка экспорта дефектов: {e}")
            return False
