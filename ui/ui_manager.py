# -*- coding: utf-8 -*-
"""
Менеджер пользовательского интерфейса
Управление окнами, полноэкранным режимом, обработка клавиш
"""
import cv2
import numpy as np
from typing import Optional, Callable
from dataclasses import dataclass, field
from enum import Enum

from utils.logger import log_event


class KeyAction(Enum):
    """Действия клавиш"""
    EXIT = "exit"
    RESET = "reset"
    TOGGLE_BINARY = "toggle_binary"
    TOGGLE_GLARE = "toggle_glare"
    TOGGLE_FULLSCREEN = "toggle_fullscreen"
    TOGGLE_HELP = "toggle_help"
    SELECT_ROI = "select_roi"
    EXPORT_CSV = "export_csv"
    NONE = "none"


@dataclass
class UIState:
    """Состояние UI"""
    show_binary: bool = True
    show_glare: bool = True
    show_help: bool = False
    fullscreen: bool = True
    roi_selection_mode: bool = False


class UIManager:
    """
    Менеджер пользовательского интерфейса
    
    Отвечает за:
    - Создание и управление окнами
    - Обработку клавиш
    - Полноэкранный режим
    - Состояние UI элементов
    """

    KEY_MAPPINGS = {
        ord('q'): KeyAction.EXIT,
        ord('r'): KeyAction.RESET,
        ord('b'): KeyAction.TOGGLE_BINARY,
        ord('g'): KeyAction.TOGGLE_GLARE,
        ord('h'): KeyAction.TOGGLE_HELP,
        ord('s'): KeyAction.SELECT_ROI,
        ord('e'): KeyAction.EXPORT_CSV,
        27: KeyAction.TOGGLE_FULLSCREEN,  # F11 mapped separately
        114: KeyAction.TOGGLE_FULLSCREEN  # F11 on some systems
    }

    def __init__(
        self,
        window_name: str = "Line Tracker",
        version: str = "1.0"
    ):
        """
        Инициализация менеджера
        
        Args:
            window_name: Имя окна
            version: Версия приложения
        """
        self.window_name = f"{window_name} v{version}"
        self.state = UIState()
        self._window_created = False
        self._key_callbacks: dict = {}

    def register_callback(self, action: KeyAction, callback: Callable):
        """
        Регистрация callback для действия
        
        Args:
            action: Действие
            callback: Функция обратного вызова
        """
        self._key_callbacks[action] = callback

    def create_window(self) -> bool:
        """
        Создание окна
        
        Returns:
            bool успешности создания
        """
        try:
            cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
            if self.state.fullscreen:
                cv2.setWindowProperty(
                    self.window_name, 
                    cv2.WND_PROP_FULLSCREEN, 
                    cv2.WINDOW_FULLSCREEN
                )
            self._window_created = True
            log_event("UI", f"Окно создано: {self.window_name}")
            return True
        except Exception as e:
            log_event("UI_ERROR", f"Ошибка создания окна: {e}")
            return False

    def show_frame(self, frame: np.ndarray, delay: int = 1) -> Optional[int]:
        """
        Показ кадра
        
        Args:
            frame: Кадр для отображения
            delay: Задержка в мс
            
        Returns:
            Код нажатой клавиши или None
        """
        if not self._window_created:
            self.create_window()

        cv2.imshow(self.window_name, frame)
        return cv2.waitKey(delay) & 0xFF

    def process_key(self, key: Optional[int]) -> KeyAction:
        """
        Обработка нажатой клавиши
        
        Args:
            key: Код клавиши
            
        Returns:
            KeyAction действие
        """
        if key is None:
            return KeyAction.NONE

        action = self.KEY_MAPPINGS.get(key, KeyAction.NONE)
        
        # Обработка F11 (код 122 на некоторых системах)
        if key == 122:
            action = KeyAction.TOGGLE_FULLSCREEN

        if action != KeyAction.NONE:
            self._handle_action(action)

        return action

    def _handle_action(self, action: KeyAction):
        """Обработка действия"""
        if action == KeyAction.TOGGLE_FULLSCREEN:
            self.state.fullscreen = not self.state.fullscreen
            if self.state.fullscreen:
                cv2.setWindowProperty(
                    self.window_name, 
                    cv2.WND_PROP_FULLSCREEN, 
                    cv2.WINDOW_FULLSCREEN
                )
            else:
                cv2.setWindowProperty(
                    self.window_name, 
                    cv2.WND_PROP_FULLSCREEN, 
                    cv2.WINDOW_NORMAL
                )
            log_event("UI", f"Полноэкранный режим: {'включён' if self.state.fullscreen else 'выключен'}")

        elif action == KeyAction.TOGGLE_HELP:
            self.state.show_help = not self.state.show_help
            log_event("UI", f"Справка: {'показана' if self.state.show_help else 'скрыта'}")

        elif action == KeyAction.TOGGLE_BINARY:
            self.state.show_binary = not self.state.show_binary
            log_event("UI", f"Binary окно: {'включено' if self.state.show_binary else 'выключено'}")

        elif action == KeyAction.TOGGLE_GLARE:
            self.state.show_glare = not self.state.show_glare
            log_event("UI", f"Glare окно: {'включено' if self.state.show_glare else 'выключено'}")

        # Вызов callback если зарегистрирован
        if action in self._key_callbacks:
            self._key_callbacks[action]()

    def set_fullscreen(self, fullscreen: bool):
        """Установка полноэкранного режима"""
        self.state.fullscreen = fullscreen
        if self._window_created:
            cv2.setWindowProperty(
                self.window_name, 
                cv2.WND_PROP_FULLSCREEN, 
                cv2.WINDOW_FULLSCREEN if fullscreen else cv2.WINDOW_NORMAL
            )

    def destroy(self):
        """Закрытие всех окон"""
        cv2.destroyAllWindows()
        log_event("UI", "Окна закрыты")

    @property
    def show_binary(self) -> bool:
        return self.state.show_binary

    @property
    def show_glare(self) -> bool:
        return self.state.show_glare

    @property
    def show_help(self) -> bool:
        return self.state.show_help

    @property
    def fullscreen(self) -> bool:
        return self.state.fullscreen
