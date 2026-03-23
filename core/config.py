# -*- coding: utf-8 -*-
"""
Конфигурация приложения
"""
import json
import os
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Optional

from utils.logger import log_success, log_warning, log_error


CONFIG_FILE = "config.json"
ROI_CONFIG_FILE = "roi_config.json"


@dataclass
class MainConfig:
    """Основные настройки"""
    use_video_file: bool = True
    video_file_path: str = "video/0316.mp4"
    expected_line_width_cm: float = 3.0
    expected_line_width_px: int = 100
    width_tolerance_percent: int = 20


@dataclass
class ProcessingConfig:
    """Параметры обработки изображений"""
    threshold_value: int = 70
    min_line_area: int = 500
    min_line_height: int = 100


@dataclass
class GlareFilterConfig:
    """Настройки фильтра бликов"""
    enable_glare_filter: bool = True
    glare_threshold: int = 220
    min_glare_area: int = 100
    glare_kernel_size: int = 5


@dataclass
class OutputConfig:
    """Настройки вывода"""
    save_output_video: bool = True
    output_video_path: str = "video/output_result.avi"
    output_fps_scale: float = 1.0


@dataclass
class ROIConfig:
    """Настройки области интереса"""
    enabled: bool = False
    x: int = 0
    y: int = 0
    width: int = 0
    height: int = 0


@dataclass
class AppConfig:
    """Основной класс конфигурации приложения"""
    main: MainConfig = field(default_factory=MainConfig)
    processing: ProcessingConfig = field(default_factory=ProcessingConfig)
    glare_filter: GlareFilterConfig = field(default_factory=GlareFilterConfig)
    output: OutputConfig = field(default_factory=OutputConfig)
    roi: ROIConfig = field(default_factory=ROIConfig)

    @classmethod
    def load(cls, config_file: str = CONFIG_FILE, roi_file: str = ROI_CONFIG_FILE) -> 'AppConfig':
        """Загрузка конфигурации из файлов"""
        config = cls()
        
        # Загрузка основного конфига
        if os.path.exists(config_file):
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Фильтрация полей с комментариями
                if 'main' in data:
                    main_data = {k: v for k, v in data['main'].items() if not k.startswith('_')}
                    config.main = MainConfig(**main_data)
                if 'processing' in data:
                    proc_data = {k: v for k, v in data['processing'].items() if not k.startswith('_')}
                    config.processing = ProcessingConfig(**proc_data)
                if 'glare_filter' in data:
                    glare_data = {k: v for k, v in data['glare_filter'].items() if not k.startswith('_')}
                    config.glare_filter = GlareFilterConfig(**glare_data)
                if 'output' in data:
                    out_data = {k: v for k, v in data['output'].items() if not k.startswith('_')}
                    config.output = OutputConfig(**out_data)
                
                log_success(f"Конфигурация загружена из {config_file}")
            except Exception as e:
                log_error(f"Ошибка загрузки конфига: {e}")
                log_warning("Используются значения по умолчанию")
        else:
            log_warning("Файл конфигурации не найден, используются значения по умолчанию")
        
        # Загрузка ROI конфига
        if os.path.exists(roi_file):
            try:
                with open(roi_file, 'r', encoding='utf-8') as f:
                    roi_data = json.load(f)
                if 'roi' in roi_data:
                    roi_vals = {k: v for k, v in roi_data['roi'].items() if not k.startswith('_')}
                    config.roi = ROIConfig(**roi_vals)
                log_success(f"ROI конфигурация загружена из {roi_file}")
            except Exception as e:
                log_error(f"Ошибка загрузки ROI конфига: {e}")
        
        return config

    def save(self, config_file: str = CONFIG_FILE) -> bool:
        """Сохранение конфигурации в файл"""
        try:
            data = asdict(self)
            # Переименуем roi в roi для совместимости
            data['roi'] = {'enabled': self.roi.enabled, 'x': self.roi.x, 
                          'y': self.roi.y, 'width': self.roi.width, 'height': self.roi.height}
            
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            
            log_success(f"Конфигурация сохранена в {config_file}")
            return True
        except Exception as e:
            log_error(f"Ошибка сохранения конфига: {e}")
            return False

    def get_width_range(self) -> tuple:
        """Получение допустимого диапазона ширины линии"""
        min_width = int(self.main.expected_line_width_px * 
                       (100 - self.main.width_tolerance_percent) / 100)
        max_width = int(self.main.expected_line_width_px * 
                       (100 + self.main.width_tolerance_percent) / 100)
        return min_width, max_width

    def to_dict(self) -> dict:
        """Преобразование в словарь"""
        return asdict(self)


class Config:
    """Статический класс для работы с конфигурацией"""
    _instance: Optional[AppConfig] = None

    @classmethod
    def get(cls) -> AppConfig:
        """Получение текущей конфигурации"""
        if cls._instance is None:
            cls._instance = AppConfig.load()
        return cls._instance

    @classmethod
    def load(cls) -> AppConfig:
        """Перезагрузка конфигурации"""
        cls._instance = AppConfig.load()
        return cls._instance

    @classmethod
    def save(cls) -> bool:
        """Сохранение текущей конфигурации"""
        if cls._instance:
            return cls._instance.save()
        return False
