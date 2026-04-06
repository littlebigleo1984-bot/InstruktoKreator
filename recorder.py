import os
import mss
import mss.tools
from PIL import Image, ImageDraw
from pynput import mouse
from PyQt6.QtCore import QObject, pyqtSignal

class Recorder(QObject):
    click_detected = pyqtSignal(int, int)
    
    def __init__(self, output_dir):
        super().__init__()
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)
        
        self.listener = None
        self.recording = False
        self.screenshots_data = []
        self.current_img_path = None
        self.ignore_rects = []
        self.capture_area = None # krotka: (x, y, w, h)
        
    def set_capture_area(self, x, y, w, h):
        self.capture_area = (x, y, w, h)
        
    def start_recording(self):
        if self.recording: return
        self.recording = True
        self.listener = mouse.Listener(on_click=self.on_click)
        self.listener.start()

    def pause_recording(self):
        self.recording = False
        if self.listener:
            try:
                self.listener.stop()
            except Exception:
                pass
            self.listener = None

    def resume_recording(self):
        self.start_recording()
        
    def stop_recording(self):
        self.pause_recording()
        
    def set_ignore_rects(self, rects):
        self.ignore_rects = rects

    def is_ignored(self, x, y):
        MARGIN = 15
        for r in self.ignore_rects:
            if (r['x'] - MARGIN) <= x <= (r['x'] + r['w'] + MARGIN) and (r['y'] - MARGIN) <= y <= (r['y'] + r['h'] + MARGIN):
                return True
        return False

    def on_click(self, x, y, button, pressed):
        try:
            if not self.recording or not pressed or button != mouse.Button.left:
                return

            if self.is_ignored(x, y):
                print(f"Zignorowano - kliknięto w UI")
                return

            self.recording = False # wstrzymanie po kliknięciu
            
            # Zgłaszamy do głównego wątku że zauważono kliknięcie
            self.click_detected.emit(int(x), int(y))
        except Exception as e:
            print(f"Błąd ukryty nasłuchiwacza pynput: {e}")
            # Pomimo błędu nie uśmiercamy nasłuchiwacza na amen, jeśli to możliwe 
            self.recording = True

    def take_screenshot(self, x, y):
        # Wywoływane z głównego wątku (main.py) żeby okna mogły się przed tym ukryć
        try:
            filename = f"krok_{len(self.screenshots_data) + 1}.png"
            self.current_img_path = os.path.join(self.output_dir, filename)
            
            with mss.mss() as sct:
                if self.capture_area:
                    ax, ay, aw, ah = self.capture_area
                    monitor = {"top": ay, "left": ax, "width": aw, "height": ah}
                else:
                    monitor = sct.monitors[1] 
                    
                img_data = sct.grab(monitor)
                mss.tools.to_png(img_data.rgb, img_data.size, output=self.current_img_path)
            
            img = Image.open(self.current_img_path)
            draw = ImageDraw.Draw(img)
            
            # Przesunięcie współrzędnych "x, y" jeśli wycinamy kawałek ekranu
            # bo x i y od myszki są absolutne na ekranie, a zdjęcie to wycinek.
            local_x = x
            local_y = y
            if self.capture_area:
                local_x = x - self.capture_area[0]
                local_y = y - self.capture_area[1]
            
            radius = 30
            thickness = 6
            # Czerwone kółko oznaczające naciśnięcie (tylko zarysuj jeśli w ogóle mieści się w kadrze)
            if 0 <= local_x < img.width + radius and 0 <= local_y < img.height + radius:
                draw.ellipse((local_x - radius, local_y - radius, local_x + radius, local_y + radius), outline="#ff0000", width=thickness)
                
            img.save(self.current_img_path)
            return True
        except Exception as e:
            print(f"Błąd screena: {e}")
            return False

    def save_step(self, comment):
        if self.current_img_path:
            self.screenshots_data.append((self.current_img_path, comment))
        self.current_img_path = None
        self.recording = True
        
    def skip_step(self):
        if self.current_img_path:
            self.screenshots_data.append((self.current_img_path, ""))
        self.current_img_path = None
        self.recording = True
        
    def get_data(self):
        return self.screenshots_data
