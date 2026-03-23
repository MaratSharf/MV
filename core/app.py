# -*- coding: utf-8 -*-
"""
Основное приложение Line Tracker
"""
import cv2
import time
from pathlib import Path
from typing import Optional

from utils.logger import log_event, log_info, log_success, log_error
from utils.validator import ConfigValidator

from core.config import Config, AppConfig
from detectors import LineDetector, LineDetectionResult
from trackers import LineTracker, TrackingState
from ui import OverlayRenderer, UIManager, KeyAction, UIState
from recorders import VideoRecorder


VERSION = "3.0.0"


class LineTrackerApp:
    """
    Основное приложение Line Tracker
    
    Архитектура:
    1. Config - загрузка и хранение конфигурации
    2. LineDetector - обработка изображений, детекция линий
    3. LineTracker - отслеживание состояния, подсчёт дефектов
    4. OverlayRenderer - отрисовка результатов
    5. UIManager - управление окнами, обработка клавиш
    6. VideoRecorder - запись выходного видео
    """

    def __init__(self, config: Optional[AppConfig] = None):
        """
        Инициализация приложения
        
        Args:
            config: Конфигурация (если None, загружается из файла)
        """
        self.config = config or Config.load()
        self.version = VERSION
        
        # Компоненты
        self.detector: Optional[LineDetector] = None
        self.tracker: Optional[LineTracker] = None
        self.renderer: Optional[OverlayRenderer] = None
        self.ui: Optional[UIManager] = None
        self.recorder: Optional[VideoRecorder] = None
        
        # Состояние
        self._cap: Optional[cv2.VideoCapture] = None
        self._start_time: float = 0
        self._frame_count: int = 0
        self._fps_start_time: float = 0
        self._fps_frame_count: int = 0
        self._current_fps: float = 0.0

    def _init_components(self):
        """Инициализация компонентов"""
        # Детектор
        self.detector = LineDetector(
            threshold_value=self.config.processing.threshold_value,
            min_line_area=self.config.processing.min_line_area,
            min_line_height=self.config.processing.min_line_height,
            expected_line_width_px=self.config.main.expected_line_width_px,
            expected_line_width_cm=self.config.main.expected_line_width_cm,
            width_tolerance_percent=self.config.main.width_tolerance_percent,
            enable_glare_filter=self.config.glare_filter.enable_glare_filter,
            glare_threshold=self.config.glare_filter.glare_threshold,
            min_glare_area=self.config.glare_filter.min_glare_area,
            glare_kernel_size=self.config.glare_filter.glare_kernel_size
        )
        
        # Трекер
        self.tracker = LineTracker()
        
        # Рендерер
        self.renderer = OverlayRenderer()
        
        # UI
        self.ui = UIManager(
            window_name=f"Line Tracker - Mastics Control",
            version=self.version
        )
        
        # Регистрация callback
        self.ui.register_callback(KeyAction.EXIT, self._on_exit)
        self.ui.register_callback(KeyAction.RESET, self._on_reset)
        
        # Рекордер
        self.recorder = VideoRecorder(
            output_path=self.config.output.output_video_path,
            fps_scale=self.config.output.output_fps_scale,
            enabled=self.config.output.save_output_video and self.config.main.use_video_file
        )

    def _init_video_capture(self) -> bool:
        """
        Инициализация захвата видео
        
        Returns:
            bool успешности инициализации
        """
        try:
            if self.config.main.use_video_file:
                self._cap = cv2.VideoCapture(self.config.main.video_file_path)
                if not self._cap.isOpened():
                    log_error(f"Не удалось открыть файл: {self.config.main.video_file_path}")
                    return False
                log_success(f"Открыт видеофайл: {self.config.main.video_file_path}")
            else:
                self._cap = cv2.VideoCapture(0)
                if not self._cap.isOpened():
                    log_error("Не удалось открыть камеру")
                    return False
                log_success("Используется камера 0")

            # Валидация ROI
            self._validate_roi()
            
            # Инициализация рекордера
            if self.config.output.save_output_video and self.config.main.use_video_file:
                self.recorder.initialize(self._cap)

            return True

        except Exception as e:
            log_error(f"Ошибка при открытии видео: {e}")
            return False

    def _validate_roi(self):
        """Валидация ROI"""
        if not self._cap:
            return
            
        ret, test_frame = self._cap.read()
        if ret:
            frame_height, frame_width = test_frame.shape[:2]
            
            roi_config = {
                "enabled": self.config.roi.enabled,
                "x": self.config.roi.x,
                "y": self.config.roi.y,
                "width": self.config.roi.width,
                "height": self.config.roi.height
            }
            
            roi_valid, roi_msg, corrected_roi = ConfigValidator.validate_roi(
                roi_config,
                frame_width,
                frame_height
            )

            if not roi_valid:
                log_warning(f"Проблема с ROI: {roi_msg}")
            elif corrected_roi and corrected_roi != roi_config:
                log_success(f"ROI скорректирован: {roi_msg}")
                self.config.roi = corrected_roi

    def _print_info(self):
        """Вывод информации о конфигурации"""
        min_width, max_width = self.config.get_width_range()
        
        print("=" * 60)
        print(f" Line Tracker v{self.version} - Контроль ширины полосы мастики")
        print("=" * 60)
        print(f"Ожидаемая ширина: {self.config.main.expected_line_width_cm} см "
              f"({self.config.main.expected_line_width_px} px)")
        print(f"Допустимый диапазон: {min_width} - {max_width} px")

        if self.config.roi.enabled:
            print(f"ROI: x={self.config.roi.x}, y={self.config.roi.y}, "
                  f"w={self.config.roi.width}, h={self.config.roi.height}")
        else:
            print("ROI: весь кадр")
        print("=" * 60)

    def _on_exit(self):
        """Обработчик выхода"""
        log_event("EXIT", "Пользователь завершил программу")

    def _on_reset(self):
        """Обработчик сброса"""
        if self.tracker:
            self.tracker.reset()

    def _process_frame(self, frame) -> tuple:
        """
        Обработка кадра
        
        Args:
            frame: Входной кадр
            
        Returns:
            (processed_frame, result, binary, glare_mask)
        """
        # Подготовка ROI
        roi = None
        if self.config.roi.enabled:
            roi = {
                'enabled': True,
                'x': self.config.roi.x,
                'y': self.config.roi.y,
                'width': self.config.roi.width,
                'height': self.config.roi.height
            }

        # Детекция линии
        result, binary, glare_mask = self.detector.process(frame, roi)
        
        # Обновление трекера
        self.tracker.update(result)
        
        return frame, result, binary, glare_mask

    def _render_frame(self, frame, result, binary, glare_mask):
        """
        Отрисовка результатов на кадре
        
        Args:
            frame: Кадр
            result: Результат детекции
            binary: Бинарная маска
            glare_mask: Маска бликов
        """
        # Отрисовка результатов детекции
        self.renderer.draw_detection_result(
            frame, 
            result,
            {'enabled': self.config.roi.enabled,
             'x': self.config.roi.x,
             'y': self.config.roi.y,
             'width': self.config.roi.width,
             'height': self.config.roi.height}
        )
        
        # Статусная строка
        self.renderer.draw_status_bar(frame, result)
        
        # Индикатор ошибки
        if self.tracker.state.error_active:
            self.renderer.draw_error_overlay(frame, True, self._frame_count)
        
        # Мини-окна
        self.renderer.draw_mini_windows(
            frame,
            binary,
            glare_mask,
            show_binary=self.ui.show_binary,
            show_glare=self.ui.show_glare and glare_mask is not None
        )
        
        # Статистика
        stats = {
            'fps': self._current_fps,
            'frame_count': self._frame_count,
            'elapsed_time': time.time() - self._start_time,
            'defects_count': self.tracker.state.defects_count
        }
        self.renderer.draw_statistics(frame, stats)
        
        # Горячие клавиши
        self.renderer.draw_hotkeys(frame, frame.shape[0] - 25)
        
        # Экран помощи
        if self.ui.show_help:
            self.renderer.draw_help_overlay(frame)

    def run(self):
        """Запуск приложения"""
        log_event("START", f"Запуск Line Tracker v{self.version}")
        
        # Инициализация
        self._init_components()
        self._print_info()
        
        if not self._init_video_capture():
            return
        
        self._start_time = time.time()
        self._fps_start_time = time.time()
        
        log_event("PROCESSING", "Начало обработки видео")
        
        # Основной цикл
        try:
            while True:
                ret, frame = self._cap.read()
                if not ret:
                    log_info("Конец видео")
                    break

                self._frame_count += 1
                self._fps_frame_count += 1
                
                # Расчёт FPS
                current_time = time.time()
                if current_time - self._fps_start_time >= 1.0:
                    self._current_fps = self._fps_frame_count / (current_time - self._fps_start_time)
                    self._fps_frame_count = 0
                    self._fps_start_time = current_time

                # Обработка кадра
                frame, result, binary, glare_mask = self._process_frame(frame)
                
                # Отрисовка
                self._render_frame(frame, result, binary, glare_mask)
                
                # Показ кадра
                key = self.ui.show_frame(frame, 1)
                
                # Запись видео
                if self.recorder and self.recorder.enabled:
                    self.recorder.write(frame)
                
                # Обработка клавиш
                action = self.ui.process_key(key)
                if action == KeyAction.EXIT:
                    break

        except KeyboardInterrupt:
            log_event("EXIT", "Прервано пользователем (Ctrl+C)")
        except Exception as e:
            log_error(f"Неожиданная ошибка в цикле: {e}")
        finally:
            self._cleanup()

    def _cleanup(self):
        """Завершение работы"""
        # Завершение записи
        if self.recorder:
            self.recorder.release()
        
        # Освобождение захвата
        if self._cap:
            self._cap.release()
        
        # Закрытие окон
        if self.ui:
            self.ui.destroy()
        
        # Итоговый отчёт
        elapsed = time.time() - self._start_time
        log_event("STOP", "Программа завершена")
        
        print("\n" + "=" * 60)
        print(" ИТОГИ:")
        print(f"  Обработано кадров: {self._frame_count}")
        print(f"  Время работы: {elapsed:.1f} секунд")
        print(f"  Средняя скорость: {self._frame_count/elapsed:.1f} FPS")
        print(f"  Обнаружено дефектов: {self.tracker.state.defects_count if self.tracker else 0}")
        print("=" * 60)

    def export_defects(self, filepath: str) -> bool:
        """
        Экспорт дефектов в CSV
        
        Args:
            filepath: Путь к файлу
            
        Returns:
            bool успешности экспорта
        """
        if self.tracker:
            return self.tracker.export_defects_csv(filepath)
        return False


def main():
    """Точка входа"""
    try:
        app = LineTrackerApp()
        app.run()
    except Exception as e:
        log_error(f"Критическая ошибка: {e}")
        print(f"\nКритическая ошибка: {e}")
        input("Нажмите Enter для выхода...")


if __name__ == "__main__":
    main()
