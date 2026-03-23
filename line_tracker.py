#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Line Tracker - Контроль ширины полосы мастики
Версия 3.0 - Модульная архитектура

Этот файл сохранён для обратной совместимости.
Основная логика перемещена в модуль core.app
"""

from core.app import main as app_main, VERSION

# Алиасы для совместимости
__version__ = VERSION


def main():
    """Точка входа (для обратной совместимости)"""
    app_main()


if __name__ == "__main__":
    main()
