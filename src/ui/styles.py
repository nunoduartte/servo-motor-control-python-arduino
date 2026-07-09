"""
styles.py
---------
Folha de estilo (QSS) para dar à aplicação uma aparência moderna,
escura e sofisticada, sem depender de bibliotecas externas de tema.
"""

APP_STYLESHEET = """
* {
    font-family: "Segoe UI", "Ubuntu", "Cantarell", sans-serif;
    font-size: 13px;
    color: #e6e6e6;
}

QMainWindow, QWidget {
    background-color: #1b1e26;
}

QTabWidget::pane {
    border: 1px solid #2c303c;
    border-radius: 8px;
    background-color: #20232d;
    top: -1px;
}

QTabBar::tab {
    background: #20232d;
    color: #9aa0ac;
    padding: 10px 22px;
    margin-right: 4px;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    font-weight: 600;
}

QTabBar::tab:selected {
    background: #2f3542;
    color: #7dd3fc;
    border-bottom: 2px solid #38bdf8;
}

QTabBar::tab:hover {
    color: #e6e6e6;
}

QGroupBox {
    border: 1px solid #2c303c;
    border-radius: 10px;
    margin-top: 14px;
    padding: 12px 10px 10px 10px;
    font-weight: 600;
    color: #7dd3fc;
    background-color: #20232d;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
}

QLabel {
    color: #e6e6e6;
}

QLabel[role="hint"] {
    color: #8b93a1;
    font-size: 11px;
}

QLabel[role="section"] {
    color: #38bdf8;
    font-weight: 700;
    font-size: 14px;
}

QPushButton {
    background-color: #2f80ed;
    color: white;
    border: none;
    border-radius: 8px;
    padding: 9px 16px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #4a90ff;
}

QPushButton:pressed {
    background-color: #2464c4;
}

QPushButton:disabled {
    background-color: #3a3f4d;
    color: #767c8a;
}

QPushButton[variant="secondary"] {
    background-color: #2c303c;
    color: #e6e6e6;
    border: 1px solid #3a3f4d;
}

QPushButton[variant="secondary"]:hover {
    background-color: #363c4a;
}

QPushButton[variant="danger"] {
    background-color: #ef4444;
}

QPushButton[variant="danger"]:hover {
    background-color: #f56565;
}

QPushButton[variant="success"] {
    background-color: #22c55e;
}

QPushButton[variant="success"]:hover {
    background-color: #34d873;
}

QLineEdit, QComboBox, QSpinBox, QListWidget, QTextEdit, QPlainTextEdit {
    background-color: #14161c;
    border: 1px solid #2c303c;
    border-radius: 6px;
    padding: 6px 8px;
    color: #e6e6e6;
    selection-background-color: #2f80ed;
}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
    border: 1px solid #38bdf8;
}

QComboBox::drop-down {
    border: none;
    width: 22px;
}

QListWidget::item {
    padding: 6px;
    border-radius: 4px;
}

QListWidget::item:selected {
    background-color: #2f80ed;
    color: white;
}

QListWidget::item:hover:!selected {
    background-color: #2c303c;
}

QSlider::groove:horizontal {
    height: 6px;
    background: #2c303c;
    border-radius: 3px;
}

QSlider::sub-page:horizontal {
    background: #38bdf8;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #7dd3fc;
    width: 16px;
    height: 16px;
    margin: -6px 0;
    border-radius: 8px;
}

QSlider::handle:horizontal:hover {
    background: #38bdf8;
}

QRadioButton, QCheckBox {
    spacing: 6px;
}

QScrollBar:vertical {
    background: #1b1e26;
    width: 10px;
}

QScrollBar::handle:vertical {
    background: #3a3f4d;
    border-radius: 5px;
    min-height: 24px;
}

QScrollBar::handle:vertical:hover {
    background: #4a4f5d;
}

QStatusBar {
    background-color: #14161c;
    color: #9aa0ac;
}

QTextEdit[role="preview"] {
    font-family: "JetBrains Mono", "Consolas", monospace;
    font-size: 12px;
    color: #a5f3fc;
    background-color: #101218;
}

QLabel[role="status-ok"] {
    color: #22c55e;
    font-weight: 700;
}

QLabel[role="status-error"] {
    color: #ef4444;
    font-weight: 700;
}

QLabel[role="status-idle"] {
    color: #9aa0ac;
    font-weight: 600;
}
"""
