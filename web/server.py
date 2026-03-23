#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Веб-сервер для Line Tracker
Flask + SocketIO для стриминга видео и управления
"""

import os
import sys
import cv2
import time
import base64
import threading
from datetime import datetime
from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO, emit

# Добавляем путь к проекту
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.config import Config, AppConfig
from detectors import LineDetector
from trackers import LineTracker

app = Flask(__name__)
app.config['SECRET_KEY'] = 'line-tracker-secret-key'
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Глобальное состояние
state = {
    'running': False,
    'config': None,
    'detector': None,
    'tracker': None,
    'cap': None,
    'thread': None,
    'stats': {
        'fps': 0,
        'frame_count': 0,
        'defects_count': 0,
        'start_time': None
    },
    'last_result': None,
    'error': None
}


def video_stream_loop():
    """Основной цикл обработки видео"""
    frame_count = 0
    fps_start = time.time()
    fps_count = 0
    
    print("[VIDEO] Запуск потока обработки")
    
    while state['running']:
        try:
            ret, frame = state['cap'].read()
            if not ret:
                # Конец видео - перезапуск
                print("[VIDEO] Конец видео, перезапуск")
                state['cap'].set(cv2.CAP_PROP_POS_FRAMES, 0)
                continue
            
            # Обработка
            result, binary, glare_mask = state['detector'].process(frame)
            state['tracker'].update(result)
            
            # Отрисовка результатов на кадре
            display_frame = draw_results(frame, result, state['tracker'].state)
            
            # Кодирование в JPEG
            _, buffer = cv2.imencode('.jpg', display_frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
            frame_base64 = base64.b64encode(buffer).decode('utf-8')
            
            # Отправка через WebSocket
            socketio.emit('video_frame', {
                'frame': frame_base64,
                'width_px': result.width_px if result.detected else None,
                'width_cm': result.width_cm if result.detected else None,
                'status': result.status,
                'is_valid': result.is_valid if result.detected else False
            })
            
            # Обновление статистики
            frame_count += 1
            fps_count += 1
            current_time = time.time()
            
            if current_time - fps_start >= 1.0:
                fps = fps_count / (current_time - fps_start)
                state['stats']['fps'] = round(fps, 1)
                state['stats']['frame_count'] = frame_count
                state['stats']['defects_count'] = state['tracker'].state.defects_count
                fps_count = 0
                fps_start = current_time
                
                # Отправка статистики
                socketio.emit('stats_update', state['stats'])
                print(f"[VIDEO] FPS: {state['stats']['fps']}, Кадры: {state['stats']['frame_count']}")
            
            state['last_result'] = result
            state['error'] = None
            
            # Небольшая задержка для контроля FPS
            time.sleep(0.033)  # ~30 FPS
            
        except Exception as e:
            state['error'] = str(e)
            print(f"[VIDEO] Ошибка: {e}")
            time.sleep(1)


def draw_results(frame, result, track_state):
    """Отрисовка результатов на кадре"""
    import numpy as np
    
    # Отрисовка контура
    if result.detected and result.contour is not None:
        color = (0, 255, 0) if result.is_valid else (0, 0, 255)
        cv2.drawContours(frame, [result.contour], -1, color, 2)
        
        if result.bounding_rect:
            x, y, w, h = result.bounding_rect
            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
    
    # Статус
    status_color = (0, 255, 0) if (result.detected and result.is_valid) else (0, 0, 255)
    status_text = result.status if result.detected else "NO LINE"
    cv2.putText(frame, status_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, status_color, 2)
    
    # Ширина
    if result.detected:
        cv2.putText(frame, f"W: {result.width_cm:.2f} cm", (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 1)
        cv2.putText(frame, f"Width: {result.width_px} px", (10, 85),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    
    # Дефекты
    cv2.putText(frame, f"Defects: {track_state.defects_count}", (10, 110),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
    
    return frame


@app.route('/')
def index():
    """Главная страница"""
    return render_template('index.html')


@app.route('/favicon.ico')
def favicon():
    """Favicon - возвращает пустую заглушку"""
    return '', 204


@app.route('/config')
def config_page():
    """Страница конфигурации"""
    return render_template('config.html')


@app.route('/stats')
def stats_page():
    """Страница статистики"""
    return render_template('stats.html')


@app.route('/api/status')
def api_status():
    """Получение текущего статуса"""
    return jsonify({
        'running': state['running'],
        'stats': state['stats'],
        'last_result': {
            'detected': state['last_result'].detected if state['last_result'] else False,
            'width_px': state['last_result'].width_px if state['last_result'] and state['last_result'].detected else None,
            'width_cm': state['last_result'].width_cm if state['last_result'] and state['last_result'].detected else None,
            'status': state['last_result'].status if state['last_result'] else 'NO LINE'
        }
    })


@app.route('/api/config', methods=['GET'])
def api_get_config():
    """Получение текущей конфигурации"""
    config = Config.get()
    return jsonify(config.to_dict())


@app.route('/api/config', methods=['POST'])
def api_update_config():
    """Обновление конфигурации"""
    try:
        data = request.json
        config = Config.get()
        
        # Обновление параметров
        if 'main' in data:
            for key, value in data['main'].items():
                if hasattr(config.main, key):
                    setattr(config.main, key, value)
        
        if 'processing' in data:
            for key, value in data['processing'].items():
                if hasattr(config.processing, key):
                    setattr(config.processing, key, value)
        
        if 'glare_filter' in data:
            for key, value in data['glare_filter'].items():
                if hasattr(config.glare_filter, key):
                    setattr(config.glare_filter, key, value)
        
        # Сохранение
        config.save()
        
        # Пересоздание детектора с новыми параметрами
        if state['detector']:
            state['detector'].set_parameters(
                threshold_value=config.processing.threshold_value,
                min_line_area=config.processing.min_line_area,
                min_line_height=config.processing.min_line_height
            )
        
        return jsonify({'success': True, 'message': 'Конфигурация сохранена'})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400


@app.route('/api/defects', methods=['GET'])
def api_get_defects():
    """Получение списка дефектов"""
    if not state['tracker']:
        return jsonify([])
    
    defects = state['tracker'].get_defect_log()
    return jsonify(defects)


@app.route('/api/start', methods=['POST'])
def api_start():
    """Запуск обработки видео"""
    if state['running']:
        return jsonify({'success': False, 'error': 'Уже запущено'})
    
    try:
        config = Config.get()
        
        print(f"[START] use_video_file={config.main.use_video_file}")
        print(f"[START] video_path={config.main.video_file_path}")
        
        # Инициализация компонентов
        state['detector'] = LineDetector(
            threshold_value=config.processing.threshold_value,
            min_line_area=config.processing.min_line_area,
            min_line_height=config.processing.min_line_height,
            expected_line_width_px=config.main.expected_line_width_px,
            expected_line_width_cm=config.main.expected_line_width_cm,
            width_tolerance_percent=config.main.width_tolerance_percent,
            enable_glare_filter=config.glare_filter.enable_glare_filter,
            glare_threshold=config.glare_filter.glare_threshold,
            min_glare_area=config.glare_filter.min_glare_area,
            glare_kernel_size=config.glare_filter.glare_kernel_size
        )
        
        state['tracker'] = LineTracker()
        
        # Открытие видео
        if config.main.use_video_file:
            state['cap'] = cv2.VideoCapture(config.main.video_file_path)
            print(f"[START] Открытие файла: {config.main.video_file_path}")
        else:
            state['cap'] = cv2.VideoCapture(0)
            print("[START] Открытие камеры 0")
        
        if not state['cap'].isOpened():
            print("[START] НЕ УДАЛОСЬ ОТКРЫТЬ ВИДЕО")
            return jsonify({'success': False, 'error': 'Не удалось открыть видео'})
        
        # Информация о видео
        width = int(state['cap'].get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(state['cap'].get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = state['cap'].get(cv2.CAP_PROP_FPS)
        total = int(state['cap'].get(cv2.CAP_PROP_FRAME_COUNT))
        print(f"[START] Видео: {width}x{height}, {fps:.1f} FPS, {total} кадров")
        
        # Сброс статистики
        state['stats'] = {
            'fps': 0,
            'frame_count': 0,
            'defects_count': 0,
            'start_time': datetime.now().isoformat()
        }
        
        # Запуск потока
        state['running'] = True
        state['thread'] = threading.Thread(target=video_stream_loop, daemon=True)
        state['thread'].start()
        print("[START] Поток запущен")
        
        return jsonify({'success': True, 'message': 'Запущено'})
    
    except Exception as e:
        print(f"[START] Ошибка: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/stop', methods=['POST'])
def api_stop():
    """Остановка обработки"""
    state['running'] = False
    
    if state['cap']:
        state['cap'].release()
        state['cap'] = None
    
    return jsonify({'success': True, 'message': 'Остановлено'})


@app.route('/api/reset', methods=['POST'])
def api_reset():
    """Сброс счётчика дефектов"""
    if state['tracker']:
        state['tracker'].reset()
        state['stats']['defects_count'] = 0
    
    return jsonify({'success': True, 'message': 'Сброшено'})


@app.route('/api/export', methods=['POST'])
def api_export():
    """Экспорт дефектов в CSV"""
    if not state['tracker']:
        return jsonify({'success': False, 'error': 'Трекер не инициализирован'}), 400
    
    try:
        filepath = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'defects_export.csv')
        state['tracker'].export_defects_csv(filepath)
        return jsonify({'success': True, 'filepath': filepath})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@socketio.on('connect')
def handle_connect():
    """Подключение клиента"""
    print('Клиент подключился')
    emit('connected', {'message': 'Подключено к серверу'})


@socketio.on('disconnect')
def handle_disconnect():
    """Отключение клиента"""
    print('Клиент отключился')


def main():
    """Запуск сервера"""
    print("=" * 60)
    print(" Line Tracker Web Interface v3.0")
    print("=" * 60)
    print("Откройте в браузере: http://localhost:5000")
    print("=" * 60)
    
    socketio.run(app, host='0.0.0.0', port=5000, debug=False)


if __name__ == '__main__':
    main()
