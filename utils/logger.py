#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Модуль логгирования для Line Tracker
Записывает события, ошибки и предупреждения в файл
"""

import logging
import os
from datetime import datetime

# Создание директории для логов
LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)

# Формирование имени файла лога с датой
log_filename = os.path.join(LOG_DIR, f"linetracker_{datetime.now().strftime('%Y%m%d')}.log")

# Настройка логгера
logger = logging.getLogger("LineTracker")
logger.setLevel(logging.DEBUG)

# Очистка предыдущих обработчиков
if logger.hasHandlers():
    logger.handlers.clear()

# Файловый обработчик (запись всех сообщений)
file_handler = logging.FileHandler(log_filename, encoding='utf-8')
file_handler.setLevel(logging.DEBUG)
file_formatter = logging.Formatter(
    '%(asctime)s | %(levelname)-8s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
file_handler.setFormatter(file_formatter)
logger.addHandler(file_handler)

# Консольный обработчик (только важные сообщения)
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
console_formatter = logging.Formatter('%(levelname)s: %(message)s')
console_handler.setFormatter(console_formatter)
logger.addHandler(console_handler)


class Logger:
    """Класс для удобного логгирования"""
    
    @staticmethod
    def info(message):
        logger.info(message)
    
    @staticmethod
    def debug(message):
        logger.debug(message)
    
    @staticmethod
    def warning(message):
        logger.warning(message)
    
    @staticmethod
    def error(message):
        logger.error(message)
    
    @staticmethod
    def critical(message):
        logger.critical(message)
    
    @staticmethod
    def success(message):
        """Логгирование успешного события"""
        logger.info(f"✓ {message}")
    
    @staticmethod
    def event(event_type, details):
        """Логгирование события с типом"""
        logger.info(f"[{event_type}] {details}")


# Алиасы для быстрого доступа
log_info = Logger.info
log_debug = Logger.debug
log_warning = Logger.warning
log_error = Logger.error
log_success = Logger.success
log_event = Logger.event


def main():
    """Тестирование логгера"""
    Logger.info("Запуск тестирования логгера")
    Logger.debug("Отладочное сообщение")
    Logger.warning("Предупреждение")
    Logger.error("Ошибка")
    Logger.success("Успешное событие")
    Logger.event("TEST", "Тестовое событие")
    print(f"\nЛог записан в: {os.path.abspath(log_filename)}")


if __name__ == "__main__":
    main()
