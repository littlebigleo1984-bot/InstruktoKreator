import sys
from PyQt6.QtWidgets import (QApplication, QWidget, QPushButton, QVBoxLayout, 
                             QHBoxLayout, QLabel, QTextEdit, QFrame, QRubberBand)
from PyQt6.QtCore import Qt, pyqtSignal, QRect, QPoint

class SelectAreaWidget(QFrame):
    area_selected = pyqtSignal(int, int, int, int)
    
    def __init__(self):
        super().__init__()
        # Usunięcie samego flagi Tool, dodanie Frameless
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.FramelessWindowHint | Qt.WindowType.ToolTip)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setStyleSheet("background-color: transparent;")
        
        self.origin = QPoint()
        self.rubberBand = QRubberBand(QRubberBand.Shape.Rectangle, self)

    def paintEvent(self, event):
        from PyQt6.QtGui import QPainter, QColor
        painter = QPainter(self)
        # Rysuje bezwzględne tło prześwitujące niezależnie od wsparcia styli w Win
        painter.fillRect(self.rect(), QColor(0, 0, 0, 100))
        
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.origin = event.position().toPoint()
            self.rubberBand.setGeometry(QRect(self.origin, self.origin))
            self.rubberBand.show()

    def mouseMoveEvent(self, event):
        if not self.origin.isNull():
            current = event.position().toPoint()
            self.rubberBand.setGeometry(QRect(self.origin, current).normalized())

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            rect = self.rubberBand.geometry()
            self.rubberBand.hide()
            self.hide()
            # Upewnienie się że przekazujemy koordynaty w przestrzeni globalnej, jeśli okno na cały ekran
            self.area_selected.emit(self.x() + rect.x(), self.y() + rect.y(), rect.width(), rect.height())

class FloatingMenu(QWidget):
    record_requested = pyqtSignal()
    pause_requested = pyqtSignal()
    stop_requested = pyqtSignal()
    area_requested = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.frame = QFrame()
        self.frame.setStyleSheet("""
            QFrame {
                background-color: rgba(40, 44, 52, 220);
                border-radius: 10px;
                border: 1px solid #555;
            }
            QPushButton {
                background-color: #61afef;
                color: #282c34;
                border: none;
                border-radius: 5px;
                padding: 10px 15px;
                font-weight: bold;
                font-size: 13px;
                margin: 2px;
            }
            QPushButton:hover { background-color: #98c379; }
            QPushButton:pressed { background-color: #e06c75; }
            QPushButton#AreaBtn { background-color: #e5c07b; }
            QPushButton#AreaBtn:hover { background-color: #d19a66; }
        """)
        
        frame_layout = QVBoxLayout()
        self.lbl_title = QLabel("InstruktoCreator", self)
        self.lbl_title.setStyleSheet("color: white; font-weight: bold; font-family: Arial; padding: 5px;")
        self.lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        frame_layout.addWidget(self.lbl_title)
        
        self.btn_record = QPushButton("▶ Nagraj")
        self.btn_pause = QPushButton("⏸ Pauza")
        self.btn_area = QPushButton("Wyznacz Obszar")
        self.btn_area.setObjectName("AreaBtn")
        self.btn_stop = QPushButton("⏹ Zakończ")

        self.btn_record.clicked.connect(self.record_requested.emit)
        self.btn_pause.clicked.connect(self.pause_requested.emit)
        self.btn_area.clicked.connect(self.area_requested.emit)
        self.btn_stop.clicked.connect(self.stop_requested.emit)

        frame_layout.addWidget(self.btn_record)
        frame_layout.addWidget(self.btn_pause)
        frame_layout.addWidget(self.btn_area)
        frame_layout.addWidget(self.btn_stop)
        
        self.frame.setLayout(frame_layout)
        layout.addWidget(self.frame)
        self.setLayout(layout)
        
        self.dragPos = None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragPos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event):
        if self.dragPos is not None:
            self.move(self.pos() + event.globalPosition().toPoint() - self.dragPos)
            self.dragPos = event.globalPosition().toPoint()
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragPos = None

class CommentDialog(QWidget):
    comment_submitted = pyqtSignal(str)
    comment_skipped = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.frame = QFrame()
        self.frame.setStyleSheet("""
            QFrame {
                background-color: rgba(250, 250, 250, 245);
                border-radius: 8px;
                border: 2px solid #61afef;
            }
            QLabel { font-family: Arial; font-size: 13px; color: #333; font-weight: bold; padding: 2px; }
            QTextEdit { border: 1px solid #ccc; border-radius: 4px; font-size: 13px; background-color: white; }
            QPushButton { background-color: #61afef; color: white; border: none; border-radius: 4px; padding: 8px; font-weight: bold; font-family: Arial; }
            QPushButton:hover { background-color: #528bba; }
            QPushButton#SkipBtn { background-color: #e06c75; }
            QPushButton#SkipBtn:hover { background-color: #be5058; }
        """)
        
        frame_layout = QVBoxLayout()
        self.lbl = QLabel("Wpisz komentarz (Enter=Zapisz, Shift+Enter=Dodaj linię,\nEsc=Pomiń):")
        self.text_edit = QTextEdit()
        self.text_edit.setFixedHeight(70)
        self.text_edit.installEventFilter(self)
        
        btn_layout = QHBoxLayout()
        self.btn_save = QPushButton("Zapisz")
        self.btn_skip = QPushButton("Pomiń")
        self.btn_skip.setObjectName("SkipBtn")
        
        self.btn_save.clicked.connect(self.submit_comment)
        self.btn_skip.clicked.connect(self.skip_comment)
        
        btn_layout.addWidget(self.btn_save)
        btn_layout.addWidget(self.btn_skip)
        
        frame_layout.addWidget(self.lbl)
        frame_layout.addWidget(self.text_edit)
        frame_layout.addLayout(btn_layout)
        
        self.frame.setLayout(frame_layout)
        layout.addWidget(self.frame)
        self.setLayout(layout)
        
        self.setFixedSize(300, 200)
        
    def show_dialog(self, x, y):
        self.text_edit.clear()
        self.move(x + 30, y + 30)
        
        self.show()
        # Wyciąganie na wierzch i Wymuszanie focusu
        self.setWindowState(self.windowState() & ~Qt.WindowState.WindowMinimized | Qt.WindowState.WindowActive)
        self.raise_()
        self.activateWindow()
        self.text_edit.setFocus(Qt.FocusReason.ActiveWindowFocusReason)
        
    def submit_comment(self):
        text = self.text_edit.toPlainText().strip()
        self.hide()
        self.comment_submitted.emit(text)
        
    def skip_comment(self):
        self.hide()
        self.comment_skipped.emit()

    def eventFilter(self, obj, event):
        if obj is self.text_edit and event.type() == event.Type.KeyPress:
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                if event.modifiers() == Qt.KeyboardModifier.ShiftModifier:
                    return False
                else:
                    self.submit_comment()
                    return True
            elif event.key() == Qt.Key.Key_Escape:
                self.skip_comment()
                return True
        return super().eventFilter(obj, event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.skip_comment()
        else:
            super().keyPressEvent(event)
