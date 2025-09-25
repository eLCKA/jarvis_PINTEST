# -*- coding: utf-8 -*-
import os, sys, time, queue, threading, webbrowser, random, subprocess
from datetime import datetime
import platform
import socket
import psutil # pyright: ignore[reportMissingModuleSource]
import pyttsx3
import speech_recognition as sr
import pygetwindow as gw

# Добавляем импорты для управления медиа
try:
    import pyautogui
    PYAutoGUI_AVAILABLE = True
except ImportError:
    PYAutoGUI_AVAILABLE = False

try:
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    from ctypes import cast, POINTER
    from comtypes import CLSCTX_ALL
    VOLUME_CONTROL_AVAILABLE = True
except ImportError:
    VOLUME_CONTROL_AVAILABLE = False

try:
    import openai
    OPENAI_AVAILABLE = True
except Exception:
    openai = None
    OPENAI_AVAILABLE = False

try:
    import nmap
    NMAP_AVAILABLE = True
except Exception:
    nmap = None
    NMAP_AVAILABLE = False

from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QFileDialog, QInputDialog, QDialog, QListWidget, QMessageBox,
    QProgressBar, QLineEdit, QFrame, QGridLayout
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QColor, QPainter, QBrush, QFont, QPixmap

from dotenv import load_dotenv
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if OPENAI_AVAILABLE and OPENAI_API_KEY:
    try:
        openai.api_key = OPENAI_API_KEY
    except Exception:
        pass

# -------------------------
# Класс для голосового запуска приложений
# -------------------------
class VoiceAppLauncher:
    voice_aliases = {
        # браузеры
        "хром": "chrome",
        "гугл": "chrome",
        "браузер": "chrome",
        "фаерфокс": "firefox",
        "файрфокс": "firefox",
        "мозила": "firefox",
        "эдж": "msedge",
        "сафари": "safari",
        "яндекс": "yandex",
        "опера": "opera",

        # офис
        "ворд": "winword",
        "эксель": "excel",
        "пауэрпоинт": "powerpoint",
        "пауэр поинт": "powerpoint",
        "паверпоинт": "powerpoint",

        # мессенджеры
        "телеграм": "telegram",
        "дискорд": "discord",
        "ватсап": "whatsapp",
        "вайбер": "viber",
        "скайп": "skype",

        # мультимедиа
        "спотифай": "spotify",
        "влц": "vlc",
        "видеоплеер": "vlc",
        "медиаплеер": "vlc",
        "виндовс медиа": "wmplayer",
        "киноматограф": "films&tv",

        # прочее
        "блокнот": "notepad",
        "калькулятор": "calc",
        "пейнт": "mspaint",
        "терминал": "cmd",
        "командная строка": "cmd",
        "панель управления": "control",
        "проводник": "explorer",
        "стим": "steam",
        "адобе": "acrobat",
        "пдф": "acrobat",
        "фотошоп": "photoshop"
    }

    app_commands = {
        "chrome": ["chrome.exe", "google chrome.exe"],
        "firefox": ["firefox.exe"],
        "msedge": ["msedge.exe"],
        "safari": ["safari.exe"],
        "yandex": ["browser.exe", "yandex.exe"],
        "opera": ["launcher.exe", "opera.exe"],
        "winword": ["winword.exe"],
        "excel": ["excel.exe"],
        "powerpoint": ["powerpnt.exe", "powerpoint.exe"],
        "telegram": ["telegram.exe"],
        "discord": ["discord.exe"],
        "whatsapp": ["whatsapp.exe"],
        "viber": ["viber.exe"],
        "skype": ["skype.exe"],
        "spotify": ["spotify.exe"],
        "vlc": ["vlc.exe"],
        "wmplayer": ["wmplayer.exe"],
        "notepad": ["notepad.exe"],
        "calc": ["calc.exe"],
        "mspaint": ["mspaint.exe"],
        "cmd": ["cmd.exe"],
        "control": ["control.exe"],
        "explorer": ["explorer.exe"],
        "steam": ["steam.exe"],
        "acrobat": ["acrobat.exe", "acrord32.exe"],
        "photoshop": ["photoshop.exe"],
        "films&tv": ["wmplayer.exe"],
    }

    @staticmethod
    def launch_application(app_name):
        """Запускает приложение по имени с улучшенной логикой"""
        try:
            if platform.system() == "Windows":
                app_key = None
                for alias, key in VoiceAppLauncher.voice_aliases.items():
                    if alias in app_name.lower():
                        app_key = key
                        break
                
                if app_key and app_key in VoiceAppLauncher.app_commands:
                    commands = VoiceAppLauncher.app_commands[app_key]
                    app_name = app_key
                else:
                    commands = [app_name + ".exe"] if not app_name.endswith('.exe') else [app_name]
                
                for command in commands:
                    try:
                        result = subprocess.run(
                            command, 
                            shell=True, 
                            capture_output=True, 
                            text=True,
                            timeout=5
                        )
                        if result.returncode in [0, 1]:
                            return True, f"Запускаю {app_name}"
                    except Exception:
                        continue
                
                try:
                    os.system(f'start {app_name}')
                    return True, f"Запускаю {app_name}"
                except Exception as e:
                    return False, f"Не удалось запустить {app_name}: {str(e)}"
            else:
                if platform.system() == "Darwin":
                    subprocess.Popen(["open", "-a", app_name])
                else:
                    subprocess.Popen([app_name])
                return True, f"Запускаю {app_name}"
                
        except Exception as e:
            return False, f"Ошибка при запуске {app_name}: {str(e)}"

# -------------------------
# Оптимизированные функции TTS и распознавания
# -------------------------
def speak_async_priority(text: str, priority=False):
    """Приоритетное озвучивание с возможностью прерывания"""
    def speak_task():
        try:
            engine = pyttsx3.init()
            engine.setProperty("rate", 185 if priority else 175)
            engine.setProperty("volume", 1.0)
            engine.say(text)
            engine.runAndWait()
        except Exception as e:
            print(f"Ошибка воспроизведения: {e} - jarvis_beta.py:199")

    thread = threading.Thread(target=speak_task, daemon=True)
    thread.start()
    return thread

def speak_async(text: str):
    """Озвучивает текст в отдельном потоке"""
    speak_async_priority(text, priority=False)

# -------------------------
# Оптимизированное распознавание с минимальными задержками
# -------------------------
recognizer = sr.Recognizer()
_mic = None

def initialize_microphone_optimized():
    """Быстрая инициализация микрофона"""
    global _mic
    try:
        if _mic is None:
            _mic = sr.Microphone()
            with _mic as source:
                recognizer.adjust_for_ambient_noise(source, duration=0.3)
        return _mic
    except Exception:
        return None

def recognize_audio_optimized(timeout=0.5, phrase_time_limit=3, listen_timeout=0.3):
    """Оптимизированное распознавание с минимальными задержками"""
    mic = initialize_microphone_optimized()
    if mic is None:
        return None
    
    try:
        with mic as src:
            recognizer.adjust_for_ambient_noise(src, duration=0.1)
            try:
                audio = recognizer.listen(src, timeout=listen_timeout, phrase_time_limit=phrase_time_limit)
            except sr.WaitTimeoutError:
                return None
    except Exception as e:
        return None
    
    try:
        return recognizer.recognize_google(audio, language="ru-RU,en-US").lower()
    except Exception:
        return None

# Инициализируем микрофон при старте
initialize_microphone_optimized()

def ask_openai(prompt: str):
    if not OPENAI_AVAILABLE:
        return "OpenAI библиотека не установлена."
    try:
        if not getattr(openai, 'api_key', None):
            return "OpenAI ключ не задан."
    except Exception:
        return "OpenAI ключ не задан."

    try:
        if hasattr(openai, 'ChatCompletion'):
            resp = openai.ChatCompletion.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=350
            )
            return resp.choices[0].message.content.strip()
        else:
            resp = openai.Completion.create(engine="text-davinci-003", prompt=prompt, max_tokens=350)
            return resp.choices[0].text.strip()
    except Exception as e:
        return f"OpenAI error: {e}"

# -------------------------
# Медиа управление
# -------------------------
class MediaController:
    def __init__(self):
        self.media_players = self.detect_media_players()
        
    def detect_media_players(self):
        players = []
        
        if platform.system() == "Windows":
            common_players = [
                "vlc", "wmplayer", "potplayer", "mpc-hc", 
                "spotify", "yandexmusic", "itunes"
            ]
            
            for player in common_players:
                try:
                    if os.system(f"where {player} >nul 2>nul") == 0:
                        players.append(player)
                except:
                    continue
                    
        elif platform.system() == "Darwin":
            players = ["vlc", "itunes", "quicktime", "spotify"]
        else:
            players = ["vlc", "mpv", "smplayer", "spotify"]
            
        return players
    
    def play_media(self, file_path):
        try:
            if platform.system() == "Windows":
                os.startfile(file_path)
            elif platform.system() == "Darwin":
                subprocess.call(["open", file_path])
            else:
                subprocess.call(["xdg-open", file_path])
            return True
        except Exception as e:
            print(f"Ошибка воспроизведения: {e} - jarvis_beta.py:314")
            return False
    
    def control_media(self, action):
        if not PYAutoGUI_AVAILABLE:
            return False
            
        try:
            if action == "play_pause":
                pyautogui.press('playpause')
            elif action == "next":
                pyautogui.press('nexttrack')
            elif action == "previous":
                pyautogui.press('prevtrack')
            elif action == "volume_up":
                pyautogui.press('volumeup')
            elif action == "volume_down":
                pyautogui.press('volumedown')
            elif action == "mute":
                pyautogui.press('volumemute')
                
            return True
        except Exception as e:
            print(f"Ошибка управления медиа: {e} - jarvis_beta.py:337")
            return False
    
    def set_system_volume(self, level):
        if not VOLUME_CONTROL_AVAILABLE:
            return False
            
        try:
            devices = AudioUtilities.GetSpeakers()
            interface = devices.Activate(
                IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            volume = cast(interface, POINTER(IAudioEndpointVolume))
            volume.SetMasterVolumeLevelScalar(level / 100, None)
            return True
        except Exception as e:
            print(f"Ошибка установки громкости: {e} - jarvis_beta.py:352")
            return False

media_controller = MediaController()

# -------------------------
# Nmap утилита
# -------------------------
class NmapScanner:
    def __init__(self):
        self.nm = None
        if NMAP_AVAILABLE:
            try:
                self.nm = nmap.PortScanner()
            except Exception:
                self.nm = None

    def is_available(self):
        return self.nm is not None

    def scan_target(self, target, ports="1-1000", arguments="-sS -sV -O"):
        if not self.is_available():
            return None, "Nmap не доступен. Установите python-nmap и сам Nmap."

        try:
            self.nm.scan(target, ports, arguments=arguments)
            if target in self.nm.all_hosts():
                return self.nm[target], None
            else:
                return self.nm, None
        except Exception as e:
            return None, f"Ошибка сканирования: {e}"

    def quick_scan(self, target):
        return self.scan_target(target, "21,22,23,25,53,80,110,139,143,443,445,993,995,1433,3306,3389,5432,5900,8080")

    def full_scan(self, target):
        return self.scan_target(target, "1-65535", "-sS -sV -O -A")

    def os_detection(self, target):
        return self.scan_target(target, "1-1000", "-O")

    def vulnerability_scan(self, target):
        return self.scan_target(target, "1-1000", "-sS -sV --script vuln")

# -------------------------
# Оптимизированный поток Jarvis с минимальными задержками
# -------------------------
class JarvisThreadOptimized(threading.Thread):
    WAKE_WORDS = ["джарвис", "jarvis", "джар", "джа", "джа́рвис", "джа́рвис", "джарви́с"]
    
    def __init__(self, q: queue.Queue):
        super().__init__(daemon=True)
        self.q = q
        self._stopped = threading.Event()
        self.nmap_scanner = NmapScanner()
        self.last_activation = 0
        self.activation_cooldown = 1.5  # 1.5 секунды между активациями

    def stop_thread(self):
        self._stopped.set()

    def contains_wake_word(self, text):
        """Более агрессивное определение wake word"""
        if not text:
            return False
            
        text = text.lower().strip()
        
        # Проверяем точное совпадение в начале фразы
        words = text.split()
        if words and any(words[0].startswith(w) for w in self.WAKE_WORDS):
            return True
        
        # Проверяем наличие в любом месте фразы с меньшим порогом
        for wake_word in self.WAKE_WORDS:
            if wake_word in text:
                # Проверяем, что это не часть другого слова
                words = text.split()
                for word in words:
                    if wake_word in word and len(word) - len(wake_word) <= 2:
                        return True
        
        return False

    def run(self):
        self.q.put(("status", "listening"))
        
        while not self._stopped.is_set():
            current_time = time.time()
            
            # Быстрое прослушивание для wake word с минимальным таймаутом
            phrase = recognize_audio_optimized(timeout=0.2, phrase_time_limit=1.5, listen_timeout=0.2)
            
            if phrase and self.contains_wake_word(phrase):
                # Защита от повторной активации
                if current_time - self.last_activation < self.activation_cooldown:
                    continue
                    
                self.last_activation = current_time
                self.q.put(("status", "active"))
                self.q.put(("indicators", "start"))
                self.q.put(("heard", phrase))
                
                # Немедленный ответ без задержки
                speak_async_priority("Да, слушаю", priority=True)
                
                # Быстрое получение команды
                cmd = recognize_audio_optimized(timeout=1.5, phrase_time_limit=5, listen_timeout=0.5)
                
                if cmd:
                    self.q.put(("cmd", cmd))
                    # Обработка в отдельном потоке без блокировки
                    threading.Thread(target=self.handle_command_fast, args=(cmd,), daemon=True).start()
                else:
                    self.q.put(("resp", "Не расслышал команду"))
                    speak_async_priority("Не расслышал команду", priority=True)
                
                # Быстрое возвращение в режим прослушивания
                self.q.put(("indicators", "stop"))
                self.q.put(("status", "listening"))

    def handle_command_fast(self, text: str):
        """Быстрая обработка команд с минимальными задержками"""
        text = text.lower().strip()
        resp = ""
        
        try:
            # Быстрые команды без внешних запросов
            if "время" in text:
                resp = datetime.now().strftime("Сейчас %H:%M")
                self.q.put(("resp", resp))
                speak_async_priority(resp, priority=True)
                return
                
            elif "дата" in text:
                resp = datetime.now().strftime("Сегодня %d.%m.%Y")
                self.q.put(("resp", resp))
                speak_async_priority(resp, priority=True)
                return
                
            elif "выключись" in text or "пока" in text:
                resp = "До свидания!"
                self.q.put(("resp", resp))
                speak_async_priority(resp, priority=True)
                return

            # Остальная логика обработки команд...
            elif any(k in text for k in ["запусти сайт"]):
                target = text
                for k in ["запусти сайт"]:
                    target = target.replace(k, "")
                target = target.strip()
                if not target:
                    resp = "Не указано название сайта."
                    self.q.put(("resp", resp))
                    speak_async_priority("Не указано название сайта", priority=True)
                else:
                    if not target.startswith("http"):
                        if "." in target:
                            target = "https://" + target
                        else:
                            target = "https://www.google.com/search?q=" + target.replace("", "+")
                    self.q.put(("resp", f"Открываю {target}"))
                    speak_async_priority(f"Открываю сайт {target}", priority=True)
                    webbrowser.open(target)
                return
                
            elif "открой программу" in text:
                prog_name = text.replace("открой программу", "").strip()
                if prog_name:
                    success, message = VoiceAppLauncher.launch_application(prog_name)
                    self.q.put(("resp", message))
                    speak_async_priority(message, priority=True)
                    
                    if not success:
                        webbrowser.open(f"https://www.google.com/search?q={prog_name}")
                        self.q.put(("resp", f"Ищу информацию о {prog_name}"))
                        speak_async_priority(f"Ищу информацию о программе {prog_name}", priority=True)
                else:
                    resp = "Не указана программа"
                    self.q.put(("resp", resp))
                    speak_async_priority("Не указано название программы", priority=True)
                return

            # Медиа команды
            elif any(k in text for k in ["включи музыку", "запусти музыку", "включи песню"]):
                self.q.put(("resp", "Включаю музыку"))
                speak_async_priority("Включаю музыку", priority=True)
                webbrowser.open("https://music.yandex.ru")
                return
            
            elif any(k in text for k in ["старт", "запуск музыки", "запуск видео", "start", "старт"]):
                self.q.put(("resp", "Запускаю"))
                speak_async_priority("Запускаю", priority=True)
                media_controller.control_media("play_pause")
                return
                
            elif any(k in text for k in ["пауза", "останови музыку", "останови видео", "stop", "стоп"]):
                self.q.put(("resp", "Ставлю на паузу"))
                speak_async_priority("Ставлю на паузу", priority=True)
                media_controller.control_media("play_pause")
                return

            # Если команда не распознана - быстрый ответ
            else:
                self.q.put(("resp", "Обрабатываю ваш запрос"))
                speak_async_priority("Обрабатываю ваш запрос", priority=True)
                
                # OpenAI запрос в отдельном потоке чтобы не блокировать основной
                def openai_request():
                    resp = ask_openai(text)
                    self.q.put(("resp", resp))
                    speak_async_priority(resp)
                
                threading.Thread(target=openai_request, daemon=True).start()
                
        except Exception as e:
            resp = f"Ошибка: {e}"
            self.q.put(("resp", resp))
            speak_async_priority("Произошла ошибка при выполнении команды", priority=True)

    def run_nmap_scan(self, target, scan_type):
        """Запускает nmap сканирование в отдельном потоке"""
        try:
            self.q.put(("nmap_status", f"Начинаю {scan_type} сканирование {target}"))

            if scan_type == "quick":
                result, error = self.nmap_scanner.quick_scan(target)
            elif scan_type == "full":
                result, error = self.nmap_scanner.full_scan(target)
            elif scan_type == "os":
                result, error = self.nmap_scanner.os_detection(target)
            elif scan_type == "vuln":
                result, error = self.nmap_scanner.vulnerability_scan(target)
            else:
                result, error = None, "Неизвестный тип сканирования"

            if error:
                self.q.put(("nmap_result", f"Ошибка: {error}"))
                speak_async_priority(f"Ошибка при сканировании: {error}")
                return

            output = f"=== Результаты сканирования {target} ===\n"
            try:
                state = result.state() if hasattr(result, 'state') else 'unknown'
            except Exception:
                state = 'unknown'
            output += f"Состояние: {state}\n"

            try:
                tcp_dict = result.get('tcp') if isinstance(result, dict) else getattr(result, 'tcp', None)
            except Exception:
                tcp_dict = None

            if tcp_dict:
                output += "\nОткрытые порты:\n"
                for port in tcp_dict:
                    service = tcp_dict[port]
                    output += f"Порт {port}: {service.get('name', 'unknown')} - {service.get('state', 'unknown')}\n"
                    output += f"  Версия: {service.get('version', 'unknown')}\n"
                    output += f"  Продукт: {service.get('product', 'unknown')}\n"

            try:
                osmatch = result.get('osmatch') if isinstance(result, dict) else getattr(result, 'osmatch', None)
            except Exception:
                osmatch = None

            if osmatch:
                output += "\nОпределение ОС:\n"
                for os_m in osmatch:
                    name = os_m.get('name', 'unknown')
                    acc = os_m.get('accuracy', 'unknown')
                    output += f"{name} (точность: {acc}%)\n"

            self.q.put(("nmap_result", output))
            speak_async_priority("Сканирование завершено. Результаты готовы.")

        except Exception as e:
            self.q.put(("nmap_result", f"Ошибка при сканировании: {e}"))
            speak_async_priority("Произошла ошибка при сканировании сети")

# -------------------------
# Индикаторы (без изменений)
# -------------------------
class MicIndicator(QLabel):
    def __init__(self):
        super().__init__()
        self.active = False
        self.toggle = False
        self.timer = QTimer()
        self.timer.timeout.connect(self._tick)
        self.setFixedSize(28, 28)
    def _tick(self):
        self.toggle = not self.toggle
        self.update()
    def start(self):
        self.active = True
        self.timer.start(360)
        self.update()
    def stop(self):
        self.active = False
        self.timer.stop()
        self.update()
    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        color = QColor("#ff4b5c" if self.toggle else "#a8001a") if self.active else QColor("#444444")
        painter.setBrush(QBrush(color))
        painter.setPen(Qt.NoPen)
        size = min(self.width(), self.height()) - 6
        painter.drawEllipse(3, 3, size, size)

class WaveIndicator(QWidget):
    def __init__(self, bars=10):
        super().__init__()
        self.bars = bars
        self.levels = [4]*bars
        self.active = False
        self.timer = QTimer()
        self.timer.timeout.connect(self._update)
        self.setFixedHeight(28)
        self.setFixedWidth(140)
    def _update(self):
        if self.active:
            self.levels = [random.randint(3,26) for _ in range(self.bars)]
        else:
            self.levels = [max(3,l-1) for l in self.levels]
        self.update()
    def start(self):
        self.active=True
        self.timer.start(90)
    def stop(self):
        self.active=False
        self.timer.stop()
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setPen(Qt.NoPen)
        width = self.width()/self.bars
        for i,h in enumerate(self.levels):
            x=int(i*width)
            w=int(width*0.75)
            y=int(self.height()-h)
            painter.setBrush(QBrush(QColor("#000000")))
            painter.drawRect(x,y,w,int(h))

# -------------------------
# Разрешённые адреса (без изменений)
# -------------------------
ALLOWED_TARGETS = ["example.com", "192.168.1.1"]

class AllowedTargetsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Разрешённые адреса для глобального пентеста")
        self.resize(400,300)
        self.layout = QVBoxLayout()
        self.setLayout(self.layout)

        self.list_widget = QListWidget()
        self.refresh_list()
        self.layout.addWidget(self.list_widget)

        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("Добавить")
        self.btn_remove = QPushButton("Удалить")
        self.btn_close = QPushButton("Закрыть")
        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_remove)
        btn_layout.addWidget(self.btn_close)
        self.layout.addLayout(btn_layout)

        self.btn_add.clicked.connect(self.add_target)
        self.btn_remove.clicked.connect(self.remove_target)
        self.btn_close.clicked.connect(self.close)

    def refresh_list(self):
        self.list_widget.clear()
        for t in ALLOWED_TARGETS:
            self.list_widget.addItem(t)

    def add_target(self):
        text, ok = QInputDialog.getText(self, "Добавить адрес", "Введите IP или домен:")
        if ok and text and text.strip():
            target = text.strip()
            if target not in ALLOWED_TARGETS:
                ALLOWED_TARGETS.append(target)
                self.refresh_list()
            else:
                QMessageBox.information(self, "Info", "Адрес уже в списке!")

    def remove_target(self):
        selected = self.list_widget.currentRow()
        if selected >= 0:
            ALLOWED_TARGETS.pop(selected)
            self.refresh_list()

# -------------------------
# Nmap сканирование окно (без изменений)
# -------------------------
class NmapScanWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Nmap Сканирование")
        self.resize(600, 500)
        self.layout = QVBoxLayout()
        self.setLayout(self.layout)

        input_layout = QHBoxLayout()
        input_layout.addWidget(QLabel("Цель:"))
        self.target_input = QLineEdit()
        self.target_input.setText("192.168.1.1/24")
        input_layout.addWidget(self.target_input)

        input_layout.addWidget(QLabel("Порты:"))
        self.ports_input = QLineEdit()
        self.ports_input.setText("1-1000")
        input_layout.addWidget(self.ports_input)
        self.layout.addLayout(input_layout)

        scan_buttons = QHBoxLayout()
        self.btn_quick = QPushButton("Быстрое сканирование")
        self.btn_full = QPushButton("Полное сканирование")
        self.btn_os = QPushButton("Определение ОС")
        self.btn_vuln = QPushButton("Проверка уязвимостей")

        self.btn_quick.setStyleSheet("background-color:#2ecc71; color:white;")
        self.btn_full.setStyleSheet("background-color:#e74c3c; color:white;")
        self.btn_os.setStyleSheet("background-color:#3498db; color:white;")
        self.btn_vuln.setStyleSheet("background-color:#f39c12; color:white;")

        scan_buttons.addWidget(self.btn_quick)
        scan_buttons.addWidget(self.btn_full)
        scan_buttons.addWidget(self.btn_os)
        scan_buttons.addWidget(self.btn_vuln)
        self.layout.addLayout(scan_buttons)

        self.progress = QProgressBar()
        self.progress.setVisible(False)
        self.layout.addWidget(self.progress)

        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setStyleSheet("background-color:#222; color:#eee; border-radius:6px;")
        self.layout.addWidget(self.log)

        btn_layout = QHBoxLayout()
        self.btn_clear = QPushButton("Очистить")
        self.btn_save = QPushButton("Сохранить результаты")
        self.btn_close = QPushButton("Закрыть")
        btn_layout.addWidget(self.btn_clear)
        btn_layout.addWidget(self.btn_save)
        btn_layout.addWidget(self.btn_close)
        self.layout.addLayout(btn_layout)

        self.btn_quick.clicked.connect(lambda: self.start_scan("quick"))
        self.btn_full.clicked.connect(lambda: self.start_scan("full"))
        self.btn_os.clicked.connect(lambda: self.start_scan("os"))
        self.btn_vuln.clicked.connect(lambda: self.start_scan("vuln"))
        self.btn_clear.clicked.connect(self.clear_log)
        self.btn_save.clicked.connect(self.save_results)
        self.btn_close.clicked.connect(self.close)

        self.nmap_scanner = NmapScanner()
        self.scan_thread = None

    def start_scan(self, scan_type):
        target = self.target_input.text().strip()
        ports = self.ports_input.text().strip()
        if not target:
            QMessageBox.warning(self, "Ошибка", "Введите цель для сканирования")
            return

        self.progress.setVisible(True)
        self.progress.setRange(0, 0)

        self.log_msg(f"Начинаю {scan_type} сканирование {target}")
        speak_async_priority(f"Начинаю {scan_type} сканирование {target}")

        self.scan_thread = threading.Thread(
            target=self.run_scan,
            args=(target, scan_type, ports),
            daemon=True
        )
        self.scan_thread.start()

    def run_scan(self, target, scan_type, ports):
        try:
            if scan_type == "quick":
                result, error = self.nmap_scanner.quick_scan(target)
            elif scan_type == "full":
                result, error = self.nmap_scanner.full_scan(target)
            elif scan_type == "os":
                result, error = self.nmap_scanner.os_detection(target)
            elif scan_type == "vuln":
                result, error = self.nmap_scanner.vulnerability_scan(target)
            else:
                result, error = None, "Неизвестный тип сканирования"

            if error:
                self.log_msg(f"Ошибка: {error}")
                speak_async_priority(f"Ошибка при сканировании: {error}")
                return

            output = f"=== Результаты {scan_type} сканирования {target} ===\n"
            try:
                state = result.state() if hasattr(result, 'state') else 'unknown'
            except Exception:
                state = 'unknown'
            output += f"Состояние: {state}\n"

            try:
                tcp_dict = result.get('tcp') if isinstance(result, dict) else getattr(result, 'tcp', None)
            except Exception:
                tcp_dict = None

            if tcp_dict:
                output += "\nОткрытые порты:\n"
                for port in tcp_dict:
                    service = tcp_dict[port]
                    output += f"Порт {port}: {service.get('name', 'unknown')} - {service.get('state', 'unknown')}\n"
                    output += f"  Версия: {service.get('version', 'unknown')}\n"
                    output += f"  Продукт: {service.get('product', 'unknown')}\n"

            try:
                osmatch = result.get('osmatch') if isinstance(result, dict) else getattr(result, 'osmatch', None)
            except Exception:
                osmatch = None

            if osmatch:
                output += "\nОпределение ОС:\n"
                for os_m in osmatch:
                    name = os_m.get('name', 'unknown')
                    acc = os_m.get('accuracy', 'unknown')
                    output += f"{name} (точность: {acc}%)\n"

            self.log_msg(output)
            speak_async_priority("Сканирование завершено. Результаты готовы.")

        except Exception as e:
            self.log_msg(f"Ошибка при сканировании: {e}")
            speak_async_priority("Произошла ошибка при сканировании сети")
        finally:
            self.progress.setVisible(False)

    def log_msg(self, text: str):
        ts = datetime.now().strftime("%H:%M:%S")
        self.log.append(f"[{ts}] {text}")
        self.log.verticalScrollBar().setValue(self.log.verticalScrollBar().maximum())

    def clear_log(self):
        self.log.clear()
        speak_async_priority("Лог очищен")

    def save_results(self):
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить результаты", "", "Text Files (*.txt)")
        if path:
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(self.log.toPlainText())
                self.log_msg(f"Результаты сохранены в {path}")
                speak_async_priority("Результаты сканирования сохранены")
            except Exception as e:
                QMessageBox.warning(self, "Ошибка", f"Не удалось сохранить: {e}")
                speak_async_priority("Ошибка при сохранении результатов")

# -------------------------
# Pentest окна (без изменений)
# -------------------------
class PentestWindow(QDialog):
    def __init__(self, title="AI Пентест", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(500, 600)
        self.layout = QVBoxLayout()
        self.setLayout(self.layout)

        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setStyleSheet("background-color:#222; color:#eee; border-radius:6px;")
        self.layout.addWidget(self.log)

        btn_close = QPushButton("Закрыть")
        btn_close.clicked.connect(self.close)
        self.layout.addWidget(btn_close)

    def log_msg(self, text: str):
        ts = datetime.now().strftime("%H:%M:%S")
        self.log.append(f"[{ts}] {text}")
        self.log.verticalScrollBar().setValue(self.log.verticalScrollBar().maximum())

class GlobalPentestWindow(PentestWindow):
    def __init__(self, target, parent=None):
        super().__init__(f"AI Глобальный Пентест: {target}", parent)
        self.target = target
        self.nmap_scanner = NmapScanner()
        speak_async_priority(f"Начинаю глобальный пентест цели {target}")
        threading.Thread(target=self.run_scan, daemon=True).start()

    def run_scan(self):
        self.log_msg(f"=== AI Глобальный Пентест: {self.target} ===")
        try:
            self.log_msg("Проверка доступности...")
            speak_async_priority("Проверяю доступность цели")
            cmd = f"ping -n 1 {self.target}" if platform.system() == "Windows" else f"ping -c 1 {self.target}"
            res = os.system(cmd)
            self.log_msg("Доступен" if res == 0 else "Недоступен")
            if res == 0:
                speak_async_priority("Цель доступна")
            else:
                speak_async_priority("Цель недоступна")

            self.log_msg("Запуск Nmap сканирования...")
            speak_async_priority("Запускаю сканирование портов")
            if self.nmap_scanner.is_available():
                result, error = self.nmap_scanner.quick_scan(self.target)
                if error:
                    self.log_msg(f"Ошибка Nmap: {error}")
                    speak_async_priority("Ошибка при сканировании портов")
                else:
                    self.log_msg("Результаты Nmap сканирования:")
                    speak_async_priority("Сканирование портов завершено")
                    try:
                        tcp_dict = result.get('tcp') if isinstance(result, dict) else getattr(result, 'tcp', None)
                    except Exception:
                        tcp_dict = None
                    if tcp_dict:
                        for port in tcp_dict:
                            service = tcp_dict[port]
                            if service.get('state') == 'open':
                                self.log.append(f"<span style='color:red;'>  Порт {port}: {service.get('name', 'unknown')} - OPEN</span>")
            else:
                self.log_msg("Nmap не доступен, используем базовое сканирование портов...")
                speak_async_priority("Использую базое сканирование портов")
                for port in [21,22,80,443,3389]:
                    s = socket.socket()
                    s.settimeout(1)
                    try:
                        s.connect((self.target, port))
                        self.log.append(f"<span style='color:red;'>  {self.target}:{port} открыт</span>")
                    except Exception:
                        self.log.append(f"<span style='color:green;'>  {self.target}:{port} закрыт/безопасен</span>")
                    finally:
                        s.close()

            speak_async_priority("Анализирую результаты и формирую рекомендации")
            prompt = f"Проверка безопасности удалённого хоста: {self.target}. Дай рекомендации по безопасности."
            resp = ask_openai(prompt)
            self.log_msg("AI рекомендации:")
            self.log_msg(resp)
            speak_async_priority("Рекомендации по безопасности готовы")
        except Exception as e:
            self.log_msg(f"Ошибка: {e}")
            speak_async_priority("Произошла ошибка при выполнении пентеста")
        self.log_msg("=== Глобальный Pentest завершён ===")
        speak_async_priority("Глобальный пентест завершён")

# -------------------------
# Оптимизированный GUI
# -------------------------
class JarvisZapretUIOptimized(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Jarvis GUI [OPTIMIZED]")
        self.resize(800, 600)
        self.setStyleSheet("""
            QWidget { 
                background-color: #1e1e2e; 
                color: #cdd6f4; 
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QLabel#title { 
                font-size: 24px; 
                font-weight: 700; 
                color: #89b4fa; 
                padding: 10px;
            }
            QLabel#subtitle { 
                color: #f5c2e7; 
                font-weight: 600; 
                font-size: 14px;
            }
            QPushButton { 
                border-radius: 8px; 
                padding: 12px; 
                font-weight: 700;
                border: none;
                font-size: 12px;
            }
            QTextEdit {
                background-color: #11111b;
                color: #cdd6f4;
                border-radius: 8px;
                border: 1px solid #313244;
                padding: 10px;
            }
            QLineEdit {
                background-color: #11111b;
                color: #cdd6f4;
                border-radius: 8px;
                border: 1px solid #313244;
                padding: 8px;
            }
            QProgressBar {
                background-color: #11111b;
                color: #cdd6f4;
                border-radius: 4px;
                border: 1px solid #313244;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #89b4fa;
                border-radius: 4px;
            }
        """)

        self.q = queue.Queue()
        self.jarvis = JarvisThreadOptimized(self.q)
        self.jarvis.start()

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        title = QLabel("JARVIS AI ASSISTANT [OPTIMIZED]")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title)

        status_layout = QHBoxLayout()
        status_layout.addWidget(QLabel("Статус:"))
        self.status_value = QLabel("LISTENING")
        self.status_value.setObjectName("subtitle")
        status_layout.addWidget(self.status_value)
        status_layout.addStretch()
        
        self.mic = MicIndicator()
        self.mic.stop()
        self.wave = WaveIndicator()
        self.wave.stop()
        status_layout.addWidget(self.mic)
        status_layout.addWidget(self.wave)
        
        main_layout.addLayout(status_layout)

        self.log = QTextEdit()
        self.log.setFixedHeight(150)
        main_layout.addWidget(self.log)

        grid_layout = QGridLayout()
        grid_layout.setSpacing(10)

        btn_preset = QPushButton("⚙️\nСМЕНИТЬ ПРЕСЕТ\nОБХОДА БЛОКИРОВОК")
        btn_stopzap = QPushButton("■\nОСТАНОВИТЬ\nZAPRET")
        btn_folder = QPushButton("📁\nПАПКА\nJARVIS")
        btn_test = QPushButton("📶\nТЕСТ\nСОЕДИНЕНИЯ")
        
        btn_preset.setStyleSheet("background-color: #89b4fa; color: #1e1e2e;")
        btn_stopzap.setStyleSheet("background-color: #f38ba8; color: #1e1e2e;")
        btn_folder.setStyleSheet("background-color: #74c7ec; color: #1e1e2e;")
        btn_test.setStyleSheet("background-color: #a6e3a1; color: #1e1e2e;")
        
        grid_layout.addWidget(btn_preset, 0, 0)
        grid_layout.addWidget(btn_stopzap, 0, 1)
        grid_layout.addWidget(btn_folder, 0, 2)
        grid_layout.addWidget(btn_test, 0, 3)

        btn_premium = QPushButton("⭐\nПОЛУЧИТЬ\nPREMIUM")
        btn_dns = QPushButton("⚙️\nНАСТРОЙКА DNS\nAI PENTEST")
        btn_nmap = QPushButton("🔍\nNMAP\nСКАНИРОВАНИЕ")
        
        btn_premium.setStyleSheet("background-color: #f9e2af; color: #1e1e2e;")
        btn_dns.setStyleSheet("background-color: #89b4fa; color: #1e1e2e;")
        btn_nmap.setStyleSheet("background-color: #cba6f7; color: #1e1e2e;")
        
        grid_layout.addWidget(btn_premium, 1, 0)
        grid_layout.addWidget(btn_dns, 1, 1)
        grid_layout.addWidget(btn_nmap, 1, 2)

        btn_unlock = QPushButton("🔒\nОТКЛЮЧИТЬ\nРАЗБЛОКИРОВКУ")
        btn_update = QPushButton("⟳\nПРОВЕРИТЬ\nОБНОВЛЕНИЯ")
        btn_clear_log = QPushButton("🗑️\nОЧИСТИТЬ\nЛОГ")
        btn_save_log = QPushButton("💾\nСОХРАНИТЬ\nЛОГ")
        
        btn_unlock.setStyleSheet("background-color: #f38ba8; color: #1e1e2e;")
        btn_update.setStyleSheet("background-color: #a6e3a1; color: #1e1e2e;")
        btn_clear_log.setStyleSheet("background-color: #bac2de; color: #1e1e2e;")
        btn_save_log.setStyleSheet("background-color: #74c7ec; color: #1e1e2e;")
        
        grid_layout.addWidget(btn_unlock, 2, 0)
        grid_layout.addWidget(btn_update, 2, 1)
        grid_layout.addWidget(btn_clear_log, 2, 2)
        grid_layout.addWidget(btn_save_log, 2, 3)

        main_layout.addLayout(grid_layout)

        btn_set_key = QPushButton("🔑 УСТАНОВИТЬ OPENAI KEY")
        btn_set_key.setStyleSheet("background-color: #f5c2e7; color: #1e1e2e; padding: 10px;")
        main_layout.addWidget(btn_set_key)

        self.setLayout(main_layout)

        btn_clear_log.clicked.connect(self.clear_log)
        btn_save_log.clicked.connect(self.save_log)
        btn_set_key.clicked.connect(self.set_key)
        btn_folder.clicked.connect(self.open_folder)
        btn_test.clicked.connect(self.test_connection)
        btn_preset.clicked.connect(lambda: self.log_msg("Preset changed (demo)"))
        btn_dns.clicked.connect(self.show_pentest_options)
        btn_nmap.clicked.connect(self.show_nmap_scanner)
        btn_stopzap.clicked.connect(lambda: self.log_msg("Zapret остановлен (demo)"))
        btn_premium.clicked.connect(lambda: self.log_msg("Premium функции недоступны в бесплатной версии"))
        btn_unlock.clicked.connect(lambda: self.log_msg("Разблокировка отключена (demo)"))
        btn_update.clicked.connect(lambda: self.log_msg("Проверка обновлений..."))

        self.timer = QTimer()
        self.timer.timeout.connect(self.process_queue_optimized)
        self.timer.start(30)  # Увеличена частота обработки до 30мс
        self._closing=False

    def log_msg(self, text:str):
        ts=datetime.now().strftime("%H:%M:%S")
        self.log.append(f"[{ts}] {text}")
        self.log.verticalScrollBar().setValue(self.log.verticalScrollBar().maximum())

    def clear_log(self):
        self.log.clear()
        speak_async_priority("Лог очищен")

    def save_log(self):
        path,_=QFileDialog.getSaveFileName(self,"Сохранить лог","","Text Files (*.txt)")
        if path:
            try:
                with open(path,"w",encoding="utf-8") as f:
                    f.write(self.log.toPlainText())
                self.log_msg(f"Лог сохранён в {path}")
                speak_async_priority("Лог успешно сохранён")
            except Exception as e:
                QMessageBox.warning(self, "Ошибка", f"Не удалось сохранить лог: {e}")
                speak_async_priority("Ошибка при сохранении лога")

    def set_key(self):
        key,ok=QInputDialog.getText(self,"OpenAI Key","Введи OPENAI_API_KEY:")
        if ok:
            if key.strip()=="":
                os.environ.pop("OPENAI_API_KEY",None)
                self.log_msg("OpenAI ключ удалён")
                speak_async_priority("OpenAI ключ удалён")
            else:
                os.environ["OPENAI_API_KEY"]=key.strip()
                if OPENAI_AVAILABLE and openai is not None:
                    try:
                        openai.api_key=key.strip()
                    except Exception:
                        pass
                self.log_msg("OpenAI ключ установлен")
                speak_async_priority("OpenAI ключ успешно установлен")

    def open_folder(self):
        p=os.path.abspath(".")
        webbrowser.open("file://"+p)
        self.log_msg("Открываю папку приложения")
        speak_async_priority("Открываю папку приложения")

    def test_connection(self):
        self.log_msg("Тест соединения: проверка...")
        speak_async_priority("Проверяю соединение с интернетом")
        ok=False
        try:
            socket.create_connection(("8.8.8.8",53),timeout=2)
            ok=True
        except Exception:
            ok=False
        self.log_msg("Соединение OK" if ok else "Нет соединения")
        if ok:
            speak_async_priority("Соединение с интернетом установлено")
        else:
            speak_async_priority("Нет соединения с интернетом")

    def show_nmap_scanner(self):
        if not NMAP_AVAILABLE:
            QMessageBox.warning(self, "Nmap не доступен", 
                               "Установите python-nmap: pip install python-nmap\nИ убедитесь, что сам Nmap установлен в системе")
            speak_async_priority("Nmap не доступен. Установите необходимые компоненты")
            return
        nmap_window = NmapScanWindow(self)
        nmap_window.exec_()

    def show_pentest_options(self):
        items = ["Локальный", "Глобальный"]
        choice, ok = QInputDialog.getItem(self, "Выберите тип пентеста", "Локальный или Глобальный?", items, 0, False)
        if ok:
            if choice == "Локальный":
                self.safe_pentest()
            elif choice == "Глобальный":
                self.select_global_target()

    def safe_pentest(self):
        win = PentestWindow(self)
        win.show()
        speak_async_priority("Начинаю локальный пентест системы")
        win.log_msg("=== AI Локальный Пентест старт ===")
        os_info = f"OS: {platform.system()} {platform.release()}, Version: {platform.version()}"
        win.log_msg(os_info)
        hostname = socket.gethostname()
        try:
            local_ip = socket.gethostbyname(hostname)
        except Exception:
            local_ip = '127.0.0.1'
        win.log_msg(f"Hostname: {hostname}, Local IP: {local_ip}")

        if NMAP_AVAILABLE:
            win.log_msg("Nmap сканирование локальных портов:")
            speak_async_priority("Сканирую открытые порты")
            scanner = NmapScanner()
            result, error = scanner.quick_scan("127.0.0.1")
            if error:
                win.log_msg(f"Ошибка Nmap: {error}")
                speak_async_priority("Ошибка при сканировании портов")
            else:
                try:
                    tcp_dict = result.get('tcp') if isinstance(result, dict) else getattr(result, 'tcp', None)
                except Exception:
                    tcp_dict = None
                if tcp_dict:
                    for port in tcp_dict:
                        service = tcp_dict[port]
                        if service.get('state') == 'open':
                            win.log.append(f"<span style='color:red;'>  Порт {port}: {service.get('name', 'unknown')} - OPEN</span>")
        else:
            win.log_msg("Открытые TCP-порты:")
            speak_async_priority("Проверяю сетевые соединения")
            for conn in psutil.net_connections(kind='inet'):
                if conn.status == 'LISTEN':
                    try:
                        pname = psutil.Process(conn.pid).name() if conn.pid else 'unknown'
                    except Exception:
                        pname = 'unknown'
                    win.log.append(f"<span style='color:red;'>  {conn.laddr.ip}:{conn.laddr.port} - {pname}</span>")

        win.log_msg("Процессы:")
        speak_async_priority("Анализирую запущенные процессы")
        for p in psutil.process_iter(['name']):
            pname = p.info.get('name') if isinstance(p.info, dict) else getattr(p, 'name', 'unknown')
            if not pname:
                pname = 'unknown'
            safe_processes = ['explorer', 'svchost', 'system', 'chrome', 'firefox']
            suspicious_processes = ['python', 'cmd', 'powershell', 'java']
            if any(s in pname.lower() for s in safe_processes):
                win.log.append(f"<span style='color:green;'>  {pname}</span>")
            elif any(s in pname.lower() for s in suspicious_processes):
                win.log.append(f"<span style='color:orange;'>  {pname}</span>")
            else:
                win.log.append(f"<span style'color:#ddd;'>  {pname}</span>")

        speak_async_priority("Формирую рекомендации по безопасности")
        ai_prompt = f"""
        Это анализ безопасности локального ПК:
        {os_info}
        Hostname: {hostname}, IP: {local_ip}
        Открытые порты: {[getattr(c.laddr, 'port', c.laddr[1]) if hasattr(c.laddr, 'port') else c.laddr[1] for c in psutil.net_connections(kind='inet') if c.status=='LISTEN']}
        Процессы: {[p.info.get('name') for p in psutil.process_iter(['name'])]}
        Дай рекомендации по повышению безопасности, только для этого ПК.
        """
        resp = ask_openai(ai_prompt)
        win.log_msg("AI рекомендации:")
        win.log_msg(resp)
        win.log_msg("=== AI Локальный Пентест завершён ===")
        speak_async_priority("Локальный пентест завершён. Рекомендации готовы")

    def select_global_target(self):
        dlg = AllowedTargetsDialog(self)
        dlg.exec_()
        for target in ALLOWED_TARGETS:
            win = GlobalPentestWindow(target, self)
            win.show()

    def process_queue_optimized(self):
        """Оптимизированная обработка очереди с высокой частотой"""
        try:
            while True:
                typ, payload = self.q.get_nowait()
                if typ == "heard": 
                    self.log_msg(f"You: {payload}")
                elif typ == "cmd": 
                    self.log_msg(f"Command: {payload}")
                elif typ == "resp": 
                    self.log_msg(f"Jarvis: {payload}")
                elif typ == "status": 
                    self.status_value.setText(payload.upper())
                elif typ == "indicators":
                    if payload == "start":
                        self.mic.start()
                        self.wave.start()
                    elif payload == "stop":
                        self.mic.stop()
                        self.wave.stop()
                elif typ == "nmap_status": 
                    self.log_msg(payload)
                elif typ == "nmap_result": 
                    self.log_msg(payload)
        except queue.Empty:
            pass

    def closeEvent(self,event):
        self.jarvis.stop_thread()
        time.sleep(0.05)  # Уменьшено время ожидания
        event.accept()

# -------------------------
# Точка входа
# -------------------------
def main():
    app=QApplication(sys.argv)
    gui=JarvisZapretUIOptimized()
    gui.show()
    sys.exit(app.exec_())

if __name__=="__main__":
    main()