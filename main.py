import sys
import os
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import QTimer
import gui
import recorder
import exporter

class InstruktoApp:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.app.setQuitOnLastWindowClosed(False)
        
        self.menu = gui.FloatingMenu()
        self.dialog = gui.CommentDialog()
        self.area_selector = gui.SelectAreaWidget()
        
        output_dir = os.path.join(os.getcwd(), "zrzuty")
        self.rec = recorder.Recorder(output_dir=output_dir)
        
        # Łączenie zdarzeń (sygnały)
        self.menu.record_requested.connect(self.on_record)
        self.menu.pause_requested.connect(self.on_pause)
        self.menu.stop_requested.connect(self.on_stop)
        self.menu.area_requested.connect(self.on_area_requested)
        
        self.area_selector.area_selected.connect(self.on_area_selected)
        
        self.rec.click_detected.connect(self.on_click_detected)
        
        self.dialog.comment_submitted.connect(self.on_comment_submitted)
        self.dialog.comment_skipped.connect(self.on_comment_skipped)
        
        self.update_ignore_rects()
        
        self.menu.move(50, 50)
        self.menu.show()
        
    def update_ignore_rects(self):
        rects = []
        if self.menu.isVisible():
            geo = self.menu.geometry()
            rects.append({'x': geo.x(), 'y': geo.y(), 'w': geo.width(), 'h': geo.height()})
        if self.dialog.isVisible():
            geo = self.dialog.geometry()
            rects.append({'x': geo.x(), 'y': geo.y(), 'w': geo.width(), 'h': geo.height()})
            
        self.rec.set_ignore_rects(rects)
        
    def on_area_requested(self):
        self.rec.pause_recording()
        self.menu.hide()
        screen_geo = self.app.primaryScreen().geometry()
        screen_geo.setHeight(screen_geo.height() - 1)
        self.area_selector.setGeometry(screen_geo)
        self.area_selector.show()
        
    def on_area_selected(self, x, y, w, h):
        self.rec.set_capture_area(x, y, w, h)
        QMessageBox.information(None, "Obszar", "Obszar przechwytywania ograniczony!\nWłącz nagrywanie by kontynuować.")
        self.menu.show()
        self.update_ignore_rects()
        
    def on_record(self):
        self.update_ignore_rects()
        self.rec.start_recording()
        self.menu.btn_record.setStyleSheet("background-color: #98c379; color: black; font-weight: bold;")
        self.menu.btn_record.setText("⏺ Nagrywam...")
        
    def on_pause(self):
        self.rec.pause_recording()
        self.menu.btn_record.setStyleSheet("background-color: #61afef; color: #282c34; font-weight: bold;")
        self.menu.btn_record.setText("▶ Wznów")
        
    def on_click_detected(self, x, y):
        # Ukryj menu i dymek żeby upewnić się, że nie znajdą się na zdjęciu
        self.menu.hide()
        self.dialog.hide()
        
        # Wywołaj asynchronicznie funkcję za 150 ms aby system zdążył przetworzyć ukrycie okien
        QTimer.singleShot(150, lambda: self.process_screenshot(x, y))
        
    def process_screenshot(self, x, y):
        # Zdjęcie wykonane po chwili żeby okienka absolutnie znikły z kadru
        success = self.rec.take_screenshot(x, y)
        self.menu.show()
        if success:
            self.dialog.show_dialog(x, y)
            self.update_ignore_rects()
        else:
            self.rec.resume_recording()
        
    def on_comment_submitted(self, text):
        self.rec.save_step(text)
        self.update_ignore_rects()
        
    def on_comment_skipped(self):
        self.rec.skip_step()
        self.update_ignore_rects()
        
    def on_stop(self):
        self.rec.stop_recording()
        self.menu.hide()
        data = self.rec.get_data()
        
        if not data:
            QMessageBox.information(None, "Koniec", "Zakończono. Nie zarejestrowano żadnych kroków.")
            sys.exit(0)
            
        out_path = os.path.join(os.getcwd(), "GotowaInstrukcja.docx")
        try:
            exporter.export_to_docx(data, out_path)
            QMessageBox.information(None, "Zakończono z sukcesem!", f"Instrukcja została wygenerowana i zapisana lokalnie jako:\n\n{out_path}")
        except Exception as e:
            QMessageBox.critical(None, "Błąd eksportu", f"Wystąpił błąd przy zapisie pliku docx:\n{str(e)}")
            
        sys.exit(0)

    def run(self):
        sys.exit(self.app.exec())

if __name__ == "__main__":
    app = InstruktoApp()
    app.run()
