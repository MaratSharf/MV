// Line Tracker Web Interface - Main JavaScript

let socket = null;
let isRunning = false;

// Инициализация при загрузке
document.addEventListener('DOMContentLoaded', function() {
    console.log('[JS] Страница загружена');
    initSocket();
    updateStatus();
});

// Подключение к WebSocket
function initSocket() {
    socket = io();
    
    socket.on('connect', function() {
        console.log('[WS] Подключено к серверу');
        showNotification('Подключено к серверу', 'success');
    });
    
    socket.on('disconnect', function() {
        console.log('[WS] Отключено от сервера');
        showNotification('Отключено от сервера', 'error');
    });
    
    socket.on('video_frame', function(data) {
        console.log('[WS] Получен кадр:', data.status);
        updateVideoFrame(data);
    });
    
    socket.on('stats_update', function(data) {
        console.log('[WS] Статистика:', data);
        updateStats(data);
    });
}

// Обновление видео кадра
function updateVideoFrame(data) {
    const img = document.getElementById('video-stream');
    if (!img) {
        console.error('[JS] Элемент video-stream не найден');
        return;
    }
    
    if (!data.frame) {
        console.warn('[JS] Пустой кадр в данных');
        return;
    }
    
    img.src = 'data:image/jpeg;base64,' + data.frame;
    console.log('[JS] Кадр отображён');

    // Обновление статуса
    const overlay = document.getElementById('status-overlay');
    const statusText = document.getElementById('status-text');

    if (data.is_valid) {
        overlay.className = 'status-overlay ok';
        statusText.textContent = data.status;
    } else if (data.status && data.status !== 'NO LINE') {
        overlay.className = 'status-overlay';
        statusText.textContent = data.status;
    } else {
        overlay.className = 'status-overlay hidden';
    }

    // Обновление информации о ширине
    document.getElementById('info-width-px').textContent = data.width_px || '--';
    document.getElementById('info-width-cm').textContent = 
        data.width_cm ? data.width_cm.toFixed(2) + ' cm' : '--';
    document.getElementById('info-result').textContent = data.status || '--';
    
    const lineStatus = data.detected ? '✅ Обнаружена' : '❌ Не обнаружена';
    document.getElementById('info-line').textContent = lineStatus;
}

// Обновление статистики
function updateStats(data) {
    document.getElementById('stat-fps').textContent = data.fps;
    document.getElementById('stat-frames').textContent = data.frame_count;
    document.getElementById('stat-defects').textContent = data.defects_count;
    
    if (data.width_cm) {
        document.getElementById('stat-width').textContent = data.width_cm.toFixed(2) + ' cm';
    }
}

// Запуск обработки
async function startProcessing() {
    console.log('[JS] Запуск обработки...');
    try {
        const response = await fetch('/api/start', { method: 'POST' });
        const data = await response.json();
        console.log('[JS] Ответ сервера:', data);
        
        if (data.success) {
            isRunning = true;
            updateControls();
            document.getElementById('info-status').textContent = '▶️ Запущено';
            showNotification('Обработка запущена', 'success');
        } else {
            showNotification('Ошибка: ' + data.error, 'error');
        }
    } catch (e) {
        console.error('[JS] Ошибка запуска:', e);
        showNotification('Ошибка соединения: ' + e.message, 'error');
    }
}

// Остановка обработки
async function stopProcessing() {
    console.log('[JS] Остановка обработки...');
    try {
        const response = await fetch('/api/stop', { method: 'POST' });
        const data = await response.json();
        console.log('[JS] Ответ сервера:', data);
        
        if (data.success) {
            isRunning = false;
            updateControls();
            document.getElementById('info-status').textContent = '⏹️ Остановлено';
            showNotification('Обработка остановлена', 'success');
        } else {
            showNotification('Ошибка: ' + data.error, 'error');
        }
    } catch (e) {
        console.error('[JS] Ошибка остановки:', e);
        showNotification('Ошибка соединения: ' + e.message, 'error');
    }
}

// Сброс дефектов
async function resetDefects() {
    try {
        const response = await fetch('/api/reset', { method: 'POST' });
        const data = await response.json();
        
        if (data.success) {
            document.getElementById('stat-defects').textContent = '0';
            showNotification('Дефекты сброшены', 'success');
        } else {
            showNotification('Ошибка: ' + data.error, 'error');
        }
    } catch (e) {
        showNotification('Ошибка соединения: ' + e.message, 'error');
    }
}

// Экспорт дефектов
async function exportDefects() {
    try {
        const response = await fetch('/api/export', { method: 'POST' });
        const data = await response.json();
        
        if (data.success) {
            showNotification('Дефекты экспортированы: ' + data.filepath, 'success');
        } else {
            showNotification('Ошибка: ' + data.error, 'error');
        }
    } catch (e) {
        showNotification('Ошибка соединения: ' + e.message, 'error');
    }
}

// Обновление состояния кнопок
function updateControls() {
    document.getElementById('btn-start').disabled = isRunning;
    document.getElementById('btn-stop').disabled = !isRunning;
}

// Обновление статуса
async function updateStatus() {
    try {
        const response = await fetch('/api/status');
        const data = await response.json();
        
        isRunning = data.running;
        updateControls();
        
        if (data.stats) {
            updateStats(data.stats);
        }
        
        if (data.last_result) {
            document.getElementById('info-result').textContent = data.last_result.status;
            document.getElementById('info-width-px').textContent = 
                data.last_result.width_px || '--';
            document.getElementById('info-width-cm').textContent = 
                data.last_result.width_cm ? data.last_result.width_cm.toFixed(2) + ' cm' : '--';
        }
        
        document.getElementById('info-status').textContent = 
            data.running ? '▶️ Запущено' : '⏹️ Остановлено';
    } catch (e) {
        console.error('[JS] Ошибка получения статуса:', e);
    }
}

// Уведомления
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.textContent = message;
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.remove();
    }, 3000);
}

// Периодическое обновление статуса
setInterval(updateStatus, 5000);
