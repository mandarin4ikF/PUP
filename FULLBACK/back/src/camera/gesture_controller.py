"""
Контроллер жестов - Управление жестами через камеру.
Использует MediaPipe для отслеживания руки и распознавания жестов.
"""
import cv2
import logging
import threading
import time
from typing import Optional, Callable, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# Пробуем импортировать зависимости
try:
    import mediapipe as mp
    import pyautogui
    GESTURE_AVAILABLE = True
except ImportError:
    GESTURE_AVAILABLE = False
    logger.warning("Зависимости для управления жестами недоступны. Установите mediapipe и pyautogui.")


@dataclass
class GestureConfig:
    """Конфигурация управления жестами."""
    camera_index: int = 0                     # Индекс камеры
    resolution: Tuple[int, int] = (1280, 720) # Разрешение камеры
    model_complexity: int = 0                 # Сложность модели MediaPipe
    detection_confidence: float = 0.5         # Уверенность обнаружения
    tracking_confidence: float = 0.5          # Уверенность отслеживания
    click_threshold: float = 0.04             # Порог для клика (щипок)
    smoothing: float = 0.65                   # Сглаживание движения
    move_threshold: int = 8                   # Порог движения (пиксели)
    click_cooldown: float = 0.4               # Задержка между кликами (сек)
    show_preview: bool = False                # Показывать предпросмотр камеры


class GestureController:
    """
    Контроллер жестов на базе камеры для управления мышью/курсором.
    
    Жесты:
    - Движение руки: Перемещение курсора
    - Щипок (большой + указательный): Клик
    """
    
    def __init__(
        self,
        config: Optional[GestureConfig] = None,
        on_gesture: Optional[Callable[[str, dict], None]] = None
    ):
        """
        Инициализация контроллера жестов.
        
        Args:
            config: Конфигурация жестов
            on_gesture: Callback для событий жестов (тип_жеста, данные)
        """
        self.config = config or GestureConfig()
        self.on_gesture = on_gesture
        
        self._running = False
        self._enabled = False
        self._thread: Optional[threading.Thread] = None
        self._cap = None
        
        # Отслеживание позиции
        self._prev_x = 0
        self._prev_y = 0
        self._screen_w = 0
        self._screen_h = 0
        self._last_click_time = 0
        
        # Настройка MediaPipe
        self._hands = None
        self._mp_hands = None
        self._mp_drawing = None
        
        if GESTURE_AVAILABLE:
            self._screen_w, self._screen_h = pyautogui.size()
            self._prev_x = self._screen_w // 2
            self._prev_y = self._screen_h // 2
            
            self._mp_hands = mp.solutions.hands
            self._mp_drawing = mp.solutions.drawing_utils
        
        logger.info(f"GestureController инициализирован (доступен={GESTURE_AVAILABLE})")
    
    @property
    def is_available(self) -> bool:
        """Проверить доступность управления жестами."""
        return GESTURE_AVAILABLE
    
    @property
    def is_running(self) -> bool:
        """Проверить, работает ли контроллер."""
        return self._running
    
    @property
    def is_enabled(self) -> bool:
        """Проверить, включено ли отслеживание жестов."""
        return self._enabled
    
    def start(self) -> bool:
        """
        Запуск контроллера жестов.
        
        Returns:
            True если успешно запущен
        """
        if not GESTURE_AVAILABLE:
            logger.error("Не удалось запустить: зависимости недоступны")
            return False
        
        if self._running:
            logger.warning("Контроллер жестов уже работает")
            return True
        
        try:
            # Инициализация камеры
            self._cap = cv2.VideoCapture(self.config.camera_index)
            self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.config.resolution[0])
            self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.config.resolution[1])
            
            # Инициализация MediaPipe hands
            self._hands = self._mp_hands.Hands(
                static_image_mode=False,
                max_num_hands=1,
                model_complexity=self.config.model_complexity,
                min_detection_confidence=self.config.detection_confidence,
                min_tracking_confidence=self.config.tracking_confidence
            )
            
            self._running = True
            self._enabled = True
            
            # Запуск потока обработки
            self._thread = threading.Thread(target=self._process_loop, daemon=True)
            self._thread.start()
            
            logger.info("Контроллер жестов запущен")
            return True
            
        except Exception as e:
            logger.error(f"Не удалось запустить контроллер жестов: {e}")
            return False
    
    def stop(self) -> None:
        """Остановка контроллера жестов."""
        self._running = False
        self._enabled = False
        
        if self._thread:
            self._thread.join(timeout=2.0)
            self._thread = None
        
        if self._cap:
            self._cap.release()
            self._cap = None
        
        if self._hands:
            self._hands.close()
            self._hands = None
        
        if self.config.show_preview:
            cv2.destroyAllWindows()
        
        logger.info("Контроллер жестов остановлен")
    
    def toggle(self) -> bool:
        """
        Переключить отслеживание жестов вкл/выкл.
        
        Returns:
            Новое состояние (включено/выключено)
        """
        self._enabled = not self._enabled
        logger.info(f"Отслеживание жестов {'включено' if self._enabled else 'выключено'}")
        return self._enabled
    
    def enable(self) -> None:
        """Включить отслеживание жестов."""
        self._enabled = True
    
    def disable(self) -> None:
        """Выключить отслеживание жестов."""
        self._enabled = False
    
    def _process_loop(self) -> None:
        """Главный цикл обработки (работает в потоке)."""
        while self._running:
            try:
                ret, frame = self._cap.read()
                if not ret:
                    time.sleep(0.01)
                    continue
                
                # Зеркалим кадр
                frame = cv2.flip(frame, 1)
                
                if not self._enabled:
                    if self.config.show_preview:
                        cv2.imshow("JARVIS Управление жестами", frame)
                        if cv2.waitKey(1) & 0xFF == 27:  # ESC
                            break
                    continue
                
                # Обработка через MediaPipe
                img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = self._hands.process(img_rgb)
                
                if results.multi_hand_landmarks:
                    for hand_landmarks in results.multi_hand_landmarks:
                        # Рисуем скелет руки
                        if self.config.show_preview:
                            self._mp_drawing.draw_landmarks(
                                frame, hand_landmarks, self._mp_hands.HAND_CONNECTIONS,
                                self._mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=2),
                                self._mp_drawing.DrawingSpec(color=(255, 0, 0), thickness=2)
                            )
                        
                        self._process_hand(hand_landmarks.landmark)
                
                if self.config.show_preview:
                    # Добавляем текст статуса
                    status = "ВКЛЮЧЕНО" if self._enabled else "ВЫКЛЮЧЕНО"
                    cv2.putText(frame, f"Жесты: {status}", (10, 30),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0) if self._enabled else (0, 0, 255), 2)
                    
                    cv2.imshow("JARVIS Управление жестами", frame)
                    if cv2.waitKey(1) & 0xFF == 27:  # ESC
                        break
                        
            except Exception as e:
                logger.error(f"Ошибка в обработке жестов: {e}")
                time.sleep(0.1)
    
    def _process_hand(self, landmarks) -> None:
        """Обработка точек руки для распознавания жестов."""
        # Опорная точка (средний палец, средняя фаланга)
        ref_x = landmarks[12].x
        ref_y = landmarks[12].y
        
        # Преобразование в экранные координаты (X инвертирован для зеркалирования)
        target_x = self._screen_w - (ref_x * self._screen_w)
        target_y = ref_y * self._screen_h
        
        # Сглаживание движения
        smooth_x = int(self._prev_x + (target_x - self._prev_x) * self.config.smoothing)
        smooth_y = int(self._prev_y + (target_y - self._prev_y) * self.config.smoothing)
        
        dx = abs(smooth_x - self._prev_x)
        dy = abs(smooth_y - self._prev_y)
        
        # Перемещение курсора, если движение превышает порог
        if dx > self.config.move_threshold or dy > self.config.move_threshold:
            pyautogui.moveTo(smooth_x, smooth_y, duration=0)
            self._prev_x, self._prev_y = smooth_x, smooth_y
            
            if self.on_gesture:
                self.on_gesture("move", {"x": smooth_x, "y": smooth_y})
        
        # Проверка жеста щипка (клик)
        thumb = landmarks[4]
        index_tip = landmarks[8]
        pinch_dist = ((thumb.x - index_tip.x) ** 2 + (thumb.y - index_tip.y) ** 2) ** 0.5
        
        now = time.time()
        if pinch_dist < self.config.click_threshold and (now - self._last_click_time) > self.config.click_cooldown:
            pyautogui.click()
            self._last_click_time = now
            logger.debug("Жест: клик")
            
            if self.on_gesture:
                self.on_gesture("click", {"x": smooth_x, "y": smooth_y})
    
    def get_status(self) -> dict:
        """Получить текущий статус."""
        return {
            "available": GESTURE_AVAILABLE,
            "running": self._running,
            "enabled": self._enabled,
            "camera_index": self.config.camera_index
        }
