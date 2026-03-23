# Архитектура Line Tracker v3.0

## Обзор

Версия 3.0 представляет модульную архитектуру с разделением ответственности между компонентами.

## Структура проекта

```
tvrus_openCV/
├── core/                      # Ядро приложения
│   ├── __init__.py
│   ├── config.py             # Конфигурация (dataclasses)
│   └── app.py                # Главный класс LineTrackerApp
│
├── detectors/                 # Детекция изображений
│   ├── __init__.py
│   └── line_detector.py      # LineDetector: обработка, детекция линий
│
├── trackers/                  # Трекинг состояния
│   ├── __init__.py
│   └── line_tracker.py       # LineTracker: подсчёт дефектов, статистика
│
├── ui/                        # Пользовательский интерфейс
│   ├── __init__.py
│   ├── overlay_renderer.py   # OverlayRenderer: отрисовка на кадре
│   └── ui_manager.py         # UIManager: окна, клавиши, fullscreen
│
├── recorders/                 # Запись видео
│   ├── __init__.py
│   └── video_recorder.py     # VideoRecorder: VideoWriter
│
├── utils/                     # Утилиты (существующие)
│   ├── logger.py
│   └── validator.py
│
├── line_tracker.py           # Точка входа (обратная совместимость)
├── configurator.py           # GUI конфигуратор
└── roi_selector.py           # Выделение ROI
```

## Компоненты

### 1. Core (Ядро)

**Config / AppConfig** (`core/config.py`)
- Dataclass-конфигурация с типизацией
- Загрузка/сохранение JSON
- Фильтрация `_comment` полей
- Метод `get_width_range()` для допусков

**LineTrackerApp** (`core/app.py`)
- Оркестрация всех компонентов
- Основной цикл обработки
- Инициализация video capture
- Обработка исключений

### 2. Detectors (Детекция)

**LineDetector** (`detectors/line_detector.py`)
```python
detector = LineDetector(
    threshold_value=70,
    min_line_area=500,
    expected_line_width_px=100,
    enable_glare_filter=True
)

result, binary, glare_mask = detector.process(frame, roi)
```

**LineDetectionResult** (dataclass)
- `detected`: bool — найдена ли линия
- `width_px`: int — ширина в пикселях
- `width_cm`: float — ширина в сантиметрах
- `contour`: np.ndarray — контур для отрисовки
- `status`: str — "OK", "TOO NARROW", "TOO WIDE", "NO LINE"
- `is_valid`: bool — в допуске ли

### 3. Trackers (Трекинг)

**LineTracker** (`trackers/line_tracker.py`)
```python
tracker = LineTracker()
state = tracker.update(result)

# Экспорт дефектов
tracker.export_defects_csv("defects.csv")
```

**TrackingState** (dataclass)
- `line_detected`: bool
- `error_active`: bool
- `defects_count`: int
- `defect_history`: list — журнал дефектов

### 4. UI (Интерфейс)

**OverlayRenderer** (`ui/overlay_renderer.py`)
```python
renderer = OverlayRenderer()
renderer.draw_detection_result(frame, result, roi)
renderer.draw_status_bar(frame, result)
renderer.draw_mini_windows(frame, binary, glare_mask)
renderer.draw_statistics(frame, stats)
renderer.draw_hotkeys(frame, y_position)
```

**UIManager** (`ui/ui_manager.py`)
```python
ui = UIManager(window_name="Line Tracker", version="3.0")
ui.register_callback(KeyAction.EXIT, on_exit)

key = ui.show_frame(frame, delay=1)
action = ui.process_key(key)

if action == KeyAction.EXIT:
    break
```

**KeyAction** (Enum)
- `EXIT`, `RESET`, `TOGGLE_BINARY`, `TOGGLE_GLARE`
- `TOGGLE_FULLSCREEN`, `TOGGLE_HELP`
- `SELECT_ROI`, `EXPORT_CSV`

### 5. Recorders (Запись)

**VideoRecorder** (`recorders/video_recorder.py`)
```python
recorder = VideoRecorder(
    output_path="video/result.avi",
    fps_scale=1.0,
    enabled=True
)
recorder.initialize(cap)
recorder.write(frame)
recorder.release()
```

## Поток данных

```
┌─────────────┐
│ Video Cap.  │
└──────┬──────┘
       │ frame
       ▼
┌─────────────┐
│ LineDetector│ ──► binary, glare_mask
└──────┬──────┘
       │ result
       ▼
┌─────────────┐
│ LineTracker │ ──► state, defects
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ Overlay     │
│ Renderer    │ ──► frame с оверлеями
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ UI Manager  │ ──► keyboard, windows
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ Video       │
│ Recorder    │ ──► output.avi
└─────────────┘
```

## Пример использования

### Запуск программы
```bash
python line_tracker.py
```

### Программный запуск
```python
from core import LineTrackerApp, AppConfig

# Конфигурация по умолчанию из файла
app = LineTrackerApp()
app.run()

# Или кастомная конфигурация
config = AppConfig(
    main=MainConfig(
        use_video_file=True,
        expected_line_width_px=150
    )
)
app = LineTrackerApp(config)
app.run()
```

### Использование детектора отдельно
```python
from detectors import LineDetector

detector = LineDetector(threshold_value=100)
result, binary, _ = detector.process(frame)

if result.detected:
    print(f"Ширина: {result.width_px} px, статус: {result.status}")
```

### Экспорт дефектов
```python
from core import LineTrackerApp

app = LineTrackerApp()
app.run()  # или обработка в цикле
app.export_defects("defects.csv")
```

## Преимущества новой архитектуры

| Было (v2.0) | Стало (v3.0) |
|-------------|--------------|
| 676 строк в одном файле | 5 модулей по 100-200 строк |
| Глобальные переменные | Инкапсуляция в классах |
| Нет тестов | Возможность unit-тестов |
| Сложно расширять | Открыто/закрыто (OOP) |
| Жёсткая связность | Слабая связанность |

## Расширение

### Добавление нового детектора
```python
# detectors/canny_detector.py
from .line_detector import LineDetector

class CannyLineDetector(LineDetector):
    def preprocess(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        return gray, edges
```

### Добавление нового UI элемента
```python
# ui/histogram_renderer.py
class HistogramRenderer:
    def draw_width_histogram(self, frame, history):
        # Отрисовка гистограммы ширины
        pass
```

### Добавление экспорта в Excel
```python
# trackers/line_tracker.py
def export_defects_excel(self, filepath):
    import pandas as pd
    df = pd.DataFrame(self.state.defect_history)
    df.to_excel(filepath, index=False)
```

## Миграция с v2.0

Старый код продолжает работать:
```python
# line_tracker.py (старый вызов)
python line_tracker.py  # ✓ работает

# configurator.py сохраняет в config.json ✓
```

Новый код использует классы:
```python
from core import LineTrackerApp
app = LineTrackerApp()
app.run()
```

## Тестирование

### Windows PowerShell
```powershell
# Проверка синтаксиса
python -m compileall core detectors trackers ui recorders

# Проверка импортов
python -c "from core import LineTrackerApp; from detectors import LineDetector"

# Запуск с тестовым видео
python line_tracker.py
```

### Linux/Mac (bash)
```bash
# Проверка синтаксиса
python -m py_compile core/*.py detectors/*.py trackers/*.py ui/*.py recorders/*.py

# Проверка импортов
python -c "from core import LineTrackerApp; from detectors import LineDetector"

# Запуск
python line_tracker.py
```

