#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Line Tracker Configurator
Графический интерфейс для настройки программы контроля ширины полосы мастики
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json
import os

CONFIG_FILE = "config.json"


class ConfiguratorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Line Tracker - Конфигуратор")
        self.root.geometry("750x650")
        self.root.resizable(True, True)
        
        # Загрузка конфигурации
        self.config = self.load_config()
        
        # Создание вкладок
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Вкладки
        self.main_frame = ttk.Frame(self.notebook)
        self.processing_frame = ttk.Frame(self.notebook)
        self.glare_frame = ttk.Frame(self.notebook)
        self.output_frame = ttk.Frame(self.notebook)
        
        self.notebook.add(self.main_frame, text="📁 Основные настройки")
        self.notebook.add(self.processing_frame, text="⚙️ Обработка")
        self.notebook.add(self.glare_frame, text="💡 Фильтр бликов")
        self.notebook.add(self.output_frame, text="💾 Выходные данные")
        
        # Создание элементов управления
        self.create_main_tab()
        self.create_processing_tab()
        self.create_glare_tab()
        self.create_output_tab()
        
        # Кнопки управления
        self.create_buttons()
        
    def load_config(self):
        """Загрузка конфигурации из файла"""
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось загрузить конфиг:\n{e}")
                return self.get_default_config()
        else:
            return self.get_default_config()
    
    def get_default_config(self):
        """Конфигурация по умолчанию"""
        return {
            "main": {
                "use_video_file": True,
                "video_file_path": "video/0316.mp4",
                "expected_line_width_cm": 3.0,
                "expected_line_width_px": 100,
                "width_tolerance_percent": 20
            },
            "processing": {
                "threshold_value": 70,
                "min_line_area": 500,
                "min_line_height": 100
            },
            "glare_filter": {
                "enable_glare_filter": True,
                "glare_threshold": 220,
                "min_glare_area": 100,
                "glare_kernel_size": 5
            },
            "output": {
                "save_output_video": True,
                "output_video_path": "video/output_result.avi",
                "output_fps_scale": 1.0
            }
        }
    
    def save_config(self):
        """Сохранение конфигурации в файл"""
        try:
            # Сбор данных из всех вкладок
            self.config["main"]["use_video_file"] = self.var_use_video.get()
            self.config["main"]["video_file_path"] = self.entry_video_path.get()
            self.config["main"]["expected_line_width_cm"] = float(self.entry_width_cm.get())
            self.config["main"]["expected_line_width_px"] = int(self.entry_width_px.get())
            self.config["main"]["width_tolerance_percent"] = int(self.entry_tolerance.get())
            
            self.config["processing"]["threshold_value"] = int(self.entry_threshold.get())
            self.config["processing"]["min_line_area"] = int(self.entry_min_area.get())
            self.config["processing"]["min_line_height"] = int(self.entry_min_height.get())
            
            self.config["glare_filter"]["enable_glare_filter"] = self.var_enable_glare.get()
            self.config["glare_filter"]["glare_threshold"] = int(self.entry_glare_threshold.get())
            self.config["glare_filter"]["min_glare_area"] = int(self.entry_min_glare_area.get())
            self.config["glare_filter"]["glare_kernel_size"] = int(self.entry_glare_kernel.get())
            
            self.config["output"]["save_output_video"] = self.var_save_video.get()
            self.config["output"]["output_video_path"] = self.entry_output_path.get()
            self.config["output"]["output_fps_scale"] = float(self.entry_fps_scale.get())
            
            # Сохранение в файл
            with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=4, ensure_ascii=False)
            
            messagebox.showinfo("Успех", "Конфигурация сохранена в config.json")
            return True
        except ValueError as e:
            messagebox.showerror("Ошибка", f"Неверное значение параметра:\n{e}")
            return False
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить конфиг:\n{e}")
            return False
    
    def create_main_tab(self):
        """Создание вкладки основных настроек"""
        # Источник видео
        main_label = ttk.Label(self.main_frame, text="Источник видео", font=('Arial', 11, 'bold'))
        main_label.grid(row=0, column=0, columnspan=2, pady=10, sticky='w', padx=10)
        
        self.var_use_video = tk.BooleanVar(value=self.config["main"].get("use_video_file", True))
        self.check_video = ttk.Checkbutton(
            self.main_frame, 
            text="Использовать видеофайл (снять галочку для камеры)",
            variable=self.var_use_video
        )
        self.check_video.grid(row=1, column=0, columnspan=2, sticky='w', padx=20, pady=5)
        
        # Путь к видео
        ttk.Label(self.main_frame, text="Путь к видео:").grid(row=2, column=0, sticky='w', padx=20, pady=5)
        
        frame_path = ttk.Frame(self.main_frame)
        frame_path.grid(row=2, column=1, sticky='ew', padx=10, pady=5)
        
        self.entry_video_path = ttk.Entry(frame_path, width=50)
        self.entry_video_path.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.entry_video_path.insert(0, self.config["main"].get("video_file_path", "video/0316.mp4"))
        
        btn_browse = ttk.Button(frame_path, text="Обзор...", command=self.browse_video)
        btn_browse.pack(side=tk.RIGHT, padx=5)
        
        # Параметры линии
        params_label = ttk.Label(self.main_frame, text="Параметры линии", font=('Arial', 11, 'bold'))
        params_label.grid(row=3, column=0, columnspan=2, pady=(20, 10), sticky='w', padx=10)
        
        # Ожидаемая ширина (см)
        ttk.Label(self.main_frame, text="Ожидаемая ширина (см):").grid(row=4, column=0, sticky='w', padx=20, pady=5)
        self.entry_width_cm = ttk.Entry(self.main_frame, width=20)
        self.entry_width_cm.grid(row=4, column=1, sticky='w', padx=10, pady=5)
        self.entry_width_cm.insert(0, str(self.config["main"].get("expected_line_width_cm", 3.0)))
        
        # Ожидаемая ширина (px)
        ttk.Label(self.main_frame, text="Ожидаемая ширина (px):").grid(row=5, column=0, sticky='w', padx=20, pady=5)
        self.entry_width_px = ttk.Entry(self.main_frame, width=20)
        self.entry_width_px.grid(row=5, column=1, sticky='w', padx=10, pady=5)
        self.entry_width_px.insert(0, str(self.config["main"].get("expected_line_width_px", 100)))
        
        # Допуск
        ttk.Label(self.main_frame, text="Допуск ширины (%):").grid(row=6, column=0, sticky='w', padx=20, pady=5)
        self.entry_tolerance = ttk.Entry(self.main_frame, width=20)
        self.entry_tolerance.grid(row=6, column=1, sticky='w', padx=10, pady=5)
        self.entry_tolerance.insert(0, str(self.config["main"].get("width_tolerance_percent", 20)))
        
        # Подсказка
        hint = ttk.Label(
            self.main_frame, 
            text="💡 Для калибровки: запустите программу и посмотрите значение Width в пикселях",
            font=('Arial', 9),
            foreground='gray'
        )
        hint.grid(row=7, column=0, columnspan=2, sticky='w', padx=20, pady=10)
        
        self.main_frame.columnconfigure(1, weight=1)
    
    def create_processing_tab(self):
        """Создание вкладки обработки"""
        # Порог бинаризации
        ttk.Label(self.processing_frame, text="Порог бинаризации (0-255):", font=('Arial', 10)).grid(
            row=0, column=0, sticky='w', padx=20, pady=10)
        self.entry_threshold = ttk.Entry(self.processing_frame, width=20)
        self.entry_threshold.grid(row=0, column=1, sticky='w', padx=10, pady=10)
        self.entry_threshold.insert(0, str(self.config["processing"].get("threshold_value", 70)))
        
        ttk.Label(
            self.processing_frame, 
            text="↑ больше = чувствительнее к тёмным областям",
            font=('Arial', 9),
            foreground='gray'
        ).grid(row=0, column=2, sticky='w', padx=5, pady=10)
        
        # Минимальная площадь
        ttk.Label(self.processing_frame, text="Мин. площадь контура:").grid(
            row=1, column=0, sticky='w', padx=20, pady=10)
        self.entry_min_area = ttk.Entry(self.processing_frame, width=20)
        self.entry_min_area.grid(row=1, column=1, sticky='w', padx=10, pady=10)
        self.entry_min_area.insert(0, str(self.config["processing"].get("min_line_area", 500)))
        
        ttk.Label(
            self.processing_frame, 
            text="↑ больше = игнорировать мелкий шум",
            font=('Arial', 9),
            foreground='gray'
        ).grid(row=1, column=2, sticky='w', padx=5, pady=10)
        
        # Минимальная высота
        ttk.Label(self.processing_frame, text="Мин. высота линии:").grid(
            row=2, column=0, sticky='w', padx=20, pady=10)
        self.entry_min_height = ttk.Entry(self.processing_frame, width=20)
        self.entry_min_height.grid(row=2, column=1, sticky='w', padx=10, pady=10)
        self.entry_min_height.insert(0, str(self.config["processing"].get("min_line_height", 100)))
        
        ttk.Label(
            self.processing_frame, 
            text="↑ больше = только длинные линии",
            font=('Arial', 9),
            foreground='gray'
        ).grid(row=2, column=2, sticky='w', padx=5, pady=10)
        
        # Рекомендации
        rec_frame = ttk.LabelFrame(self.processing_frame, text="Рекомендации", padding=10)
        rec_frame.grid(row=3, column=0, columnspan=3, sticky='ew', padx=20, pady=20)
        
        rec_text = """
        • Линия не обнаруживается → увеличьте порог бинаризации (до 100-150)
        • Много ложных срабатываний → уменьшите порог (до 40-60) или увеличьте мин. площадь
        • Шум детектируется как линия → увеличьте мин. площадь и мин. высоту
        """
        ttk.Label(rec_frame, text=rec_text, font=('Arial', 9), 
                  foreground='darkblue').pack(anchor='w')
        
        self.processing_frame.columnconfigure(2, weight=1)
    
    def create_glare_tab(self):
        """Создание вкладки фильтра бликов"""
        # Включение фильтра
        self.var_enable_glare = tk.BooleanVar(value=self.config["glare_filter"].get("enable_glare_filter", True))
        self.check_glare = ttk.Checkbutton(
            self.glare_frame, 
            text="Включить фильтр бликов",
            variable=self.var_enable_glare,
            command=self.toggle_glare_settings
        )
        self.check_glare.grid(row=0, column=0, columnspan=2, sticky='w', padx=20, pady=10)
        
        # Порог бликов
        ttk.Label(self.glare_frame, text="Порог яркости бликов (0-255):").grid(
            row=1, column=0, sticky='w', padx=20, pady=5)
        self.entry_glare_threshold = ttk.Entry(self.glare_frame, width=20)
        self.entry_glare_threshold.grid(row=1, column=1, sticky='w', padx=10, pady=5)
        self.entry_glare_threshold.insert(0, str(self.config["glare_filter"].get("glare_threshold", 220)))
        
        ttk.Label(
            self.glare_frame, 
            text="↓ меньше = больше областей считается бликами",
            font=('Arial', 9),
            foreground='gray'
        ).grid(row=1, column=2, sticky='w', padx=5, pady=5)
        
        # Мин. площадь блика
        ttk.Label(self.glare_frame, text="Мин. площадь блика:").grid(
            row=2, column=0, sticky='w', padx=20, pady=5)
        self.entry_min_glare_area = ttk.Entry(self.glare_frame, width=20)
        self.entry_min_glare_area.grid(row=2, column=1, sticky='w', padx=10, pady=5)
        self.entry_min_glare_area.insert(0, str(self.config["glare_filter"].get("min_glare_area", 100)))
        
        ttk.Label(
            self.glare_frame, 
            text="↓ меньше = удалять мелкие блики",
            font=('Arial', 9),
            foreground='gray'
        ).grid(row=2, column=2, sticky='w', padx=5, pady=5)
        
        # Размер ядра
        ttk.Label(self.glare_frame, text="Размер ядра (3-9):").grid(
            row=3, column=0, sticky='w', padx=20, pady=5)
        self.entry_glare_kernel = ttk.Entry(self.glare_frame, width=20)
        self.entry_glare_kernel.grid(row=3, column=1, sticky='w', padx=10, pady=5)
        self.entry_glare_kernel.insert(0, str(self.config["glare_filter"].get("glare_kernel_size", 5)))
        
        ttk.Label(
            self.glare_frame, 
            text="↑ больше = объединять соседние блики",
            font=('Arial', 9),
            foreground='gray'
        ).grid(row=3, column=2, sticky='w', padx=5, pady=5)
        
        # Окно предпросмотра
        preview_frame = ttk.LabelFrame(self.glare_frame, text="Предпросмотр", padding=10)
        preview_frame.grid(row=4, column=0, columnspan=3, sticky='ew', padx=20, pady=20)
        
        preview_text = """
        При работе программы открывается окно "Glare Mask":
        • Белые области = обнаруженные блики (будут удалены)
        • Чёрные области = полезное изображение
        
        Настройте порог так, чтобы были видны только блики, а не линия.
        """
        ttk.Label(preview_frame, text=preview_text, font=('Arial', 9)).pack(anchor='w')
        
        self.glare_frame.columnconfigure(2, weight=1)
        
        # Обновление состояния
        self.toggle_glare_settings()
    
    def create_output_tab(self):
        """Создание вкладки выходных данных"""
        # Сохранение видео
        self.var_save_video = tk.BooleanVar(value=self.config["output"].get("save_output_video", True))
        self.check_save = ttk.Checkbutton(
            self.output_frame, 
            text="Сохранять результат обработки в файл",
            variable=self.var_save_video,
            command=self.toggle_output_settings
        )
        self.check_save.grid(row=0, column=0, columnspan=2, sticky='w', padx=20, pady=10)
        
        # Путь к выходному файлу
        ttk.Label(self.output_frame, text="Выходной файл:").grid(
            row=1, column=0, sticky='w', padx=20, pady=5)
        
        frame_out_path = ttk.Frame(self.output_frame)
        frame_out_path.grid(row=1, column=1, sticky='ew', padx=10, pady=5)
        
        self.entry_output_path = ttk.Entry(frame_out_path, width=50)
        self.entry_output_path.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.entry_output_path.insert(0, self.config["output"].get("output_video_path", "video/output_result.avi"))
        
        btn_browse_out = ttk.Button(frame_out_path, text="Обзор...", command=self.browse_output)
        btn_browse_out.pack(side=tk.RIGHT, padx=5)
        
        # FPS масштаб
        ttk.Label(self.output_frame, text="Масштаб FPS:").grid(
            row=2, column=0, sticky='w', padx=20, pady=5)
        self.entry_fps_scale = ttk.Entry(self.output_frame, width=20)
        self.entry_fps_scale.grid(row=2, column=1, sticky='w', padx=10, pady=5)
        self.entry_fps_scale.insert(0, str(self.config["output"].get("output_fps_scale", 1.0)))
        
        ttk.Label(
            self.output_frame, 
            text="1.0 = как в исходном, 0.5 = половина, 2.0 = двойной",
            font=('Arial', 9),
            foreground='gray'
        ).grid(row=2, column=2, sticky='w', padx=5, pady=5)
        
        # Информация о формате
        info_frame = ttk.LabelFrame(self.output_frame, text="Формат видео", padding=10)
        info_frame.grid(row=3, column=0, columnspan=3, sticky='ew', padx=20, pady=20)
        
        info_text = """
        • Кодек: XVID (совместим с большинством плееров)
        • Расширение: .avi
        • Разрешение: как у исходного видео
        • FPS: как в исходном (можно изменить через масштаб)
        
        Примечание: Запись работает только с видеофайлом (не с камеры)
        """
        ttk.Label(info_frame, text=info_text, font=('Arial', 9)).pack(anchor='w')
        
        self.output_frame.columnconfigure(2, weight=1)
        
        # Обновление состояния
        self.toggle_output_settings()
    
    def create_buttons(self):
        """Создание кнопок управления"""
        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        
        btn_save = ttk.Button(btn_frame, text="💾 Сохранить", command=self.save_config)
        btn_save.pack(side=tk.RIGHT, padx=5)
        
        btn_reset = ttk.Button(btn_frame, text="🔄 Сбросить", command=self.reset_config)
        btn_reset.pack(side=tk.RIGHT, padx=5)
        
        btn_run = ttk.Button(btn_frame, text="▶️ Запустить программу", command=self.run_program)
        btn_run.pack(side=tk.LEFT, padx=5)
        
        # Статус бар
        self.status_var = tk.StringVar(value="Готов к работе")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(fill=tk.X, padx=10, pady=(0, 10))
    
    def toggle_glare_settings(self):
        """Переключение доступности настроек бликов"""
        enabled = self.var_enable_glare.get()
        state = tk.NORMAL if enabled else tk.DISABLED
        
        self.entry_glare_threshold.config(state=state)
        self.entry_min_glare_area.config(state=state)
        self.entry_glare_kernel.config(state=state)
    
    def toggle_output_settings(self):
        """Переключение доступности настроек вывода"""
        enabled = self.var_save_video.get()
        state = tk.NORMAL if enabled else tk.DISABLED
        
        self.entry_output_path.config(state=state)
        self.entry_fps_scale.config(state=state)
    
    def browse_video(self):
        """Выбор файла видео"""
        filename = filedialog.askopenfilename(
            title="Выберите видеофайл",
            filetypes=[("Video files", "*.mp4 *.avi *.mov *.mkv"), ("All files", "*.*")]
        )
        if filename:
            self.entry_video_path.delete(0, tk.END)
            self.entry_video_path.insert(0, filename)
            self.status_var.set(f"Выбран файл: {filename}")
    
    def browse_output(self):
        """Выбор пути для выходного файла"""
        filename = filedialog.asksaveasfilename(
            title="Сохранить результат как",
            defaultextension=".avi",
            filetypes=[("AVI files", "*.avi"), ("All files", "*.*")]
        )
        if filename:
            self.entry_output_path.delete(0, tk.END)
            self.entry_output_path.insert(0, filename)
            self.status_var.set(f"Выходной файл: {filename}")
    
    def reset_config(self):
        """Сброс к конфигурации по умолчанию"""
        if messagebox.askyesno("Подтверждение", "Сбросить все настройки к значениям по умолчанию?"):
            self.config = self.get_default_config()
            self.refresh_ui()
            self.status_var.set("Настройки сброшены к значениям по умолчанию")
    
    def refresh_ui(self):
        """Обновление UI из конфигурации"""
        # Main tab
        self.var_use_video.set(self.config["main"]["use_video_file"])
        self.entry_video_path.delete(0, tk.END)
        self.entry_video_path.insert(0, self.config["main"]["video_file_path"])
        self.entry_width_cm.delete(0, tk.END)
        self.entry_width_cm.insert(0, str(self.config["main"]["expected_line_width_cm"]))
        self.entry_width_px.delete(0, tk.END)
        self.entry_width_px.insert(0, str(self.config["main"]["expected_line_width_px"]))
        self.entry_tolerance.delete(0, tk.END)
        self.entry_tolerance.insert(0, str(self.config["main"]["width_tolerance_percent"]))
        
        # Processing tab
        self.entry_threshold.delete(0, tk.END)
        self.entry_threshold.insert(0, str(self.config["processing"]["threshold_value"]))
        self.entry_min_area.delete(0, tk.END)
        self.entry_min_area.insert(0, str(self.config["processing"]["min_line_area"]))
        self.entry_min_height.delete(0, tk.END)
        self.entry_min_height.insert(0, str(self.config["processing"]["min_line_height"]))
        
        # Glare tab
        self.var_enable_glare.set(self.config["glare_filter"]["enable_glare_filter"])
        self.entry_glare_threshold.delete(0, tk.END)
        self.entry_glare_threshold.insert(0, str(self.config["glare_filter"]["glare_threshold"]))
        self.entry_min_glare_area.delete(0, tk.END)
        self.entry_min_glare_area.insert(0, str(self.config["glare_filter"]["min_glare_area"]))
        self.entry_glare_kernel.delete(0, tk.END)
        self.entry_glare_kernel.insert(0, str(self.config["glare_filter"]["glare_kernel_size"]))
        self.toggle_glare_settings()
        
        # Output tab
        self.var_save_video.set(self.config["output"]["save_output_video"])
        self.entry_output_path.delete(0, tk.END)
        self.entry_output_path.insert(0, self.config["output"]["output_video_path"])
        self.entry_fps_scale.delete(0, tk.END)
        self.entry_fps_scale.insert(0, str(self.config["output"]["output_fps_scale"]))
        self.toggle_output_settings()
    
    def run_program(self):
        """Запуск основной программы"""
        if self.save_config():
            self.status_var.set("Запуск программы...")
            self.root.after(500, lambda: os.system('python line_tracker.py'))


def main():
    root = tk.Tk()
    app = ConfiguratorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
