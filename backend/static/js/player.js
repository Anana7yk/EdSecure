// Инициализация элементов и переменных
const video = document.getElementById('video');
const videoSrc = window.videoSrc; // Извлечено из глобальной переменной
const videoId = window.videoId;   // Извлечено из глобальной переменной
const playPauseBtn = document.getElementById('playPauseBtn');
const clearLogBtn = document.getElementById('clearLogBtn');
const volumeRange = document.getElementById('volumeRange');
const speedSelect = document.getElementById('speedSelect');
const qualitySelect = document.getElementById('qualitySelect');
const fullscreenBtn = document.getElementById('fullscreenBtn');
const progressContainer = document.getElementById('progressContainer');
const bufferBar = document.getElementById('bufferBar');
const timeBar = document.getElementById('timeBar');
const currentTimeEl = document.getElementById('currentTime');
const durationEl = document.getElementById('duration');
const bufferPercentEl = document.getElementById('bufferPercent');
const currentLevelNameEl = document.getElementById('currentLevelName');
const consoleDiv = document.getElementById('console');

let hls = null;

// Логирование

function log(msg, type='info') {
    const entry = document.createElement('div');
    entry.className = 'log-entry';
    const time = new Date().toLocaleTimeString('ru-RU');
    const typeClass = type === 'error' ? 'log-error' : (type === 'warn' ? 'log-warn' : 'log-info');
    
    entry.innerHTML = `<span class="log-time">[${time}]</span> <span class="${typeClass}">${msg}</span>`;
    consoleDiv.appendChild(entry);
    consoleDiv.scrollTop = consoleDiv.scrollHeight; 
}

clearLogBtn.addEventListener('click', () => {
    consoleDiv.innerHTML = '';
    log('Log cleared.', 'warn');
});

// Аналитика (Отправка на бэкенд)

async function sendAnalytics(eventName, position) {
    try {
        const payload = {
            event: eventName,
            video_id: videoId,
            position: position,
            timestamp: new Date().toISOString()
        };

        await fetch('/frontend/player/analytics', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        log(`Analytics sent: ${eventName}`, 'info');
    } catch (err) {
        log(`Analytics error (check network tab and FastAPI routing for 404): ${err.message}`, 'error');
    }
}

// Управление Плеером и HLS

function initHlsPlayer() {
    if (Hls.isSupported()) {
        log('HLS.js is supported. Initializing...');
        hls = new Hls({ debug: false });

        hls.loadSource(videoSrc);
        hls.attachMedia(video);

        // HLS события
        hls.on(Hls.Events.MANIFEST_PARSED, function (event, data) {
            log(`Manifest loaded. Found ${data.levels.length} quality levels.`);
            data.levels.forEach((level, index) => {
                const option = document.createElement('option');
                option.value = index;
                const res = level.height ? `${level.height}p` : 'Source';
                const bitrate = Math.round(level.bitrate / 1000);
                option.text = `${res} (${bitrate} kbps)`;
                qualitySelect.appendChild(option);
            });
        });

        hls.on(Hls.Events.LEVEL_SWITCHED, function (event, data) {
            const levelIndex = data.level;
            const level = hls.levels[levelIndex];
            const res = level.height ? `${level.height}p` : 'unknown';
            log(`Quality switched to Level ${levelIndex} (${res})`);
            currentLevelNameEl.textContent = `(Act: ${res})`;
        });

        hls.on(Hls.Events.ERROR, function (event, data) {
            if (data.fatal) {
                log(`Fatal Error: ${data.type}`, 'error');
                if (data.type === Hls.ErrorTypes.NETWORK_ERROR) {
                    hls.startLoad(); 
                } else if (data.type === Hls.ErrorTypes.MEDIA_ERROR) {
                    hls.recoverMediaError();
                } else {
                    hls.destroy();
                }
            } else {
                 // log(`Error: ${data.details}`, 'warn');
            }
        });

    } else if (video.canPlayType('application/vnd.apple.mpegurl')) {
        log('Using native HLS (Safari/iOS).', 'warn');
        video.src = videoSrc;
        qualitySelect.disabled = true;
        currentLevelNameEl.textContent = '(Native)';
    } else {
        log('Browser does not support HLS.', 'error');
    }
}

// Обработчики событий плеера (UI)

// Play / Pause
playPauseBtn.addEventListener('click', () => {
    if (video.paused) {
        video.play();
        playPauseBtn.textContent = '⏸️';
        sendAnalytics('play', video.currentTime);
    } else {
        video.pause();
        playPauseBtn.textContent = '▶️';
        sendAnalytics('pause', video.currentTime);
    }
});
video.addEventListener('play', () => playPauseBtn.textContent = "⏸️");
video.addEventListener('pause', () => playPauseBtn.textContent = "▶️");

// Volume
volumeRange.addEventListener('input', (e) => {
    video.volume = e.target.value;
});

// Speed
speedSelect.addEventListener('change', (e) => {
    video.playbackRate = parseFloat(e.target.value);
    log(`Speed changed to ${e.target.value}x`);
});

// Quality Select (для HLS.js)
qualitySelect.addEventListener('change', (e) => {
    if (!hls) return;
    const level = parseInt(e.target.value);
    hls.currentLevel = level; 
    log(`Quality force set to Level ${level}`);
});

// Fullscreen
fullscreenBtn.addEventListener('click', () => {
    const container = document.getElementById('videoContainer');
    if (!document.fullscreenElement) {
        container.requestFullscreen().catch(err => {
            log(`Error in fullscreen: ${err.message}`, 'error');
        });
    } else {
        document.exitFullscreen();
    }
});

// Прогресс бар и Время
video.addEventListener('timeupdate', () => {
    updateProgressBar();
    updateTimeDisplay();
});

function updateProgressBar() {
    if (!video.duration) return;

    // Current Time
    const pos = (video.currentTime / video.duration) * 100;
    timeBar.style.width = `${pos}%`;

    // Buffer
    let bufferEnd = 0;
    const buffered = video.buffered;
    for (let i = 0; i < buffered.length; i++) {
        if (video.currentTime >= buffered.start(i) && video.currentTime <= buffered.end(i)) {
            bufferEnd = buffered.end(i);
            break;
        }
    }
    
    const bufferPos = (bufferEnd / video.duration) * 100;
    bufferBar.style.width = `${bufferPos}%`;
    
    const percentLoaded = Math.round(bufferPos);
    bufferPercentEl.textContent = `[Buf: ${percentLoaded}%]`;
}

function updateTimeDisplay() {
    const format = (seconds) => {
        const m = Math.floor(seconds / 60);
        const s = Math.floor(seconds % 60);
        return `${m}:${s < 10 ? '0' : ''}${s}`;
    };
    currentTimeEl.textContent = format(video.currentTime);
    if(video.duration) durationEl.textContent = format(video.duration);
}

// Клик по прогресс бару (Seek)
progressContainer.addEventListener('click', (e) => {
    const rect = progressContainer.getBoundingClientRect();
    const clickX = e.clientX - rect.left;
    const width = rect.width;
    const percentage = clickX / width;
    const newTime = percentage * video.duration;
    
    video.currentTime = newTime;
    log(`Seeked to ${Math.round(newTime)}s`);
    sendAnalytics('seek', newTime);
});

// Complete (Окончание видео)
video.addEventListener('ended', () => {
    log('Video playback finished.', 'info');
    // Отправляем аналитику об окончании просмотра
    sendAnalytics('complete', video.duration); 
    // Сбрасываем кнопку на "Play"
    playPauseBtn.textContent = '▶️';
});

// Запуск плеера
initHlsPlayer();