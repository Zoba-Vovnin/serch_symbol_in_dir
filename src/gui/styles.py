STYLESHEET = """
QMainWindow { background-color: #f5f5f5; }
QGroupBox {
    font-weight: bold;
    border: 2px solid #cccccc;
    border-radius: 8px;
    margin-top: 10px;
    padding-top: 10px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 5px;
}
QLineEdit, QTextEdit {
    padding: 6px;
    border: 2px solid #cccccc;
    border-radius: 5px;
    font-size: 12px;
}
QLineEdit:focus, QTextEdit:focus { border-color: #4a90d9; }
QPushButton {
    padding: 10px 20px;
    background-color: #4a90d9;
    color: white;
    border: none;
    border-radius: 5px;
    font-size: 12px;
    font-weight: bold;
}
QPushButton:hover { background-color: #357abd; }
QPushButton:pressed { background-color: #2a5f8f; }
QPushButton:disabled { background-color: #cccccc; }
QPushButton#stopBtn { background-color: #e74c3c; }
QPushButton#stopBtn:hover { background-color: #c0392b; }
QPushButton#replaceBtn { background-color: #27ae60; }
QPushButton#replaceBtn:hover { background-color: #1e8449; }
QPushButton#browseSmall { padding: 8px 15px; font-size: 12px; }
QListWidget {
    border: 2px solid #cccccc;
    border-radius: 5px;
    font-size: 10px;
    padding: 5px;
}
QListWidget::item { padding: 5px; border-radius: 3px; }
QListWidget::item:hover { background-color: #e3f2fd; }
QListWidget::item:selected { background-color: #4a90d9; color: white; }
QProgressBar {
    border: 2px solid #cccccc;
    border-radius: 5px;
    text-align: center;
    font-weight: bold;
}
QProgressBar::chunk { background-color: #4a90d9; border-radius: 3px; }
QTabWidget::pane { border: 2px solid #cccccc; border-radius: 5px; }
QTabBar::tab {
    padding: 10px 20px;
    background-color: #e0e0e0;
    border: 1px solid #cccccc;
    border-bottom: none;
    border-top-left-radius: 5px;
    border-top-right-radius: 5px;
}
QTabBar::tab:selected { background-color: white; }
QCheckBox { font-size: 13px; }
"""