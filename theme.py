"""Tema escuro/azul do BlueMediaDown, inspirado no BlueRecorder."""

BG = "#1e1e24"
PANEL = "#26262f"
FIELD = "#2a2a35"
BORDER = "#3a3a4a"
ACCENT = "#2196F3"
ACCENT_HOVER = "#1e88e5"
TEXT = "#e0e0e6"
MUTED = "#8a8a9e"
OK = "#4CAF50"
ERROR = "#f44336"

MAIN_STYLE = """
    QMainWindow, QWidget#Root {
        background-color: #1e1e24;
    }
    QWidget {
        color: #e0e0e6;
        font-family: 'Segoe UI', sans-serif;
        font-size: 13px;
    }
    QLabel { color: #e0e0e6; }
    QLabel#Title {
        font-size: 22px;
        font-weight: bold;
        color: #2196F3;
    }
    QLabel#Subtitle {
        color: #8a8a9e;
        font-size: 12px;
    }
    QLabel#Status {
        color: #8a8a9e;
        font-weight: 600;
    }

    QGroupBox {
        background-color: #26262f;
        border: 1px solid #3a3a4a;
        border-radius: 10px;
        margin-top: 16px;
        padding: 16px 14px 14px 14px;
        font-weight: 600;
    }
    QGroupBox::title {
        subcontrol-origin: margin;
        subcontrol-position: top left;
        left: 14px;
        padding: 0 6px;
        color: #2196F3;
    }

    QLineEdit, QComboBox, QSpinBox {
        background-color: #2a2a35;
        color: #ffffff;
        border: 1px solid #3a3a4a;
        border-radius: 6px;
        padding: 0px 9px;
        min-height: 28px;
        selection-background-color: #2196F3;
        selection-color: #ffffff;
    }
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
        border: 1px solid #2196F3;
    }
    QComboBox::drop-down {
        border: none;
        width: 24px;
    }
    QComboBox::down-arrow {
        width: 12px;
        height: 12px;
    }
    QComboBox QAbstractItemView {
        background-color: #2a2a35;
        color: #ffffff;
        border: 1px solid #3a3a4a;
        selection-background-color: #2196F3;
        selection-color: #ffffff;
        outline: none;
    }

    QPushButton {
        background-color: #3a3a4a;
        color: #e0e0e6;
        border: none;
        border-radius: 7px;
        padding: 9px 14px;
        font-weight: 600;
    }
    QPushButton:hover { background-color: #4a4a5a; }
    QPushButton:pressed { background-color: #33333f; }
    QPushButton:disabled { background-color: #2a2a33; color: #6a6a7a; }

    QPushButton#Primary {
        background-color: #2196F3;
        color: #ffffff;
        padding: 12px 16px;
        font-size: 13px;
    }
    QPushButton#Primary:hover { background-color: #1e88e5; }
    QPushButton#Primary:pressed { background-color: #1976d2; }
    QPushButton#Primary:disabled {
        background-color: #1b4a6e;
        color: #9bb6c9;
    }

    QPushButton#Browse {
        padding: 6px;
        font-weight: bold;
    }

    QPlainTextEdit, QTextEdit {
        background-color: #16161b;
        color: #cfd2dc;
        border: 1px solid #3a3a4a;
        border-radius: 8px;
        padding: 8px;
        selection-background-color: #2196F3;
        selection-color: #ffffff;
    }
    QPlainTextEdit#Log {
        font-family: 'Consolas', 'Courier New', monospace;
    }

    QScrollBar:vertical {
        background: #1e1e24;
        width: 12px;
        margin: 0;
    }
    QScrollBar::handle:vertical {
        background: #3a3a4a;
        min-height: 24px;
        border-radius: 6px;
    }
    QScrollBar::handle:vertical:hover { background: #4a4a5a; }
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
    QScrollBar:horizontal {
        background: #1e1e24;
        height: 12px;
        margin: 0;
    }
    QScrollBar::handle:horizontal {
        background: #3a3a4a;
        min-width: 24px;
        border-radius: 6px;
    }
    QScrollBar::handle:horizontal:hover { background: #4a4a5a; }
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }

    QToolTip {
        background-color: #2a2a35;
        color: #e0e0e6;
        border: 1px solid #3a3a4a;
        padding: 4px;
    }

    QTabWidget::pane {
        border: none;
        background-color: #1e1e24;
        top: -1px;
    }
    QTabBar::tab {
        background-color: #26262f;
        color: #c8c8d2;
        border: 1px solid #3a3a4a;
        border-bottom: none;
        border-top-left-radius: 8px;
        border-top-right-radius: 8px;
        padding: 9px 18px;
        margin-right: 4px;
        font-weight: 600;
    }
    QTabBar::tab:hover { background-color: #2f2f3a; }
    QTabBar::tab:selected {
        background-color: #2196F3;
        color: #ffffff;
        border-color: #2196F3;
    }

    QCheckBox {
        color: #e0e0e6;
        spacing: 8px;
    }
    QCheckBox::indicator {
        width: 16px;
        height: 16px;
        border: 1px solid #3a3a4a;
        border-radius: 4px;
        background-color: #2a2a35;
    }
    QCheckBox::indicator:hover { border: 1px solid #2196F3; }
    QCheckBox::indicator:checked {
        background-color: #2196F3;
        border: 1px solid #2196F3;
    }

    QProgressBar {
        background-color: #16161b;
        border: 1px solid #3a3a4a;
        border-radius: 6px;
        text-align: center;
        color: #e0e0e6;
        font-weight: 600;
        min-height: 18px;
    }
    QProgressBar::chunk {
        background-color: #2196F3;
        border-radius: 5px;
    }
"""
