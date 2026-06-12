import os
import sys
import subprocess
from pathlib import Path
from datetime import datetime

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFileDialog, QListWidget, QListWidgetItem, QProgressBar,
    QMessageBox, QGroupBox, QStatusBar, QMenu, QAction, QTabWidget,
    QCheckBox, QTextEdit
)
from PyQt5.QtCore import Qt, QCoreApplication, QUrl
from PyQt5.QtGui import QFont, QCursor, QColor

from src.search_worker import SearchWorker
from src.replace_worker import ReplaceWorker
from src.gui.styles import STYLESHEET


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.search_worker = None
        self.replace_worker = None
        self.found_files = {}
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Поиск и замена текста в документах")
        self.setMinimumSize(850, 900)
        self.setStyleSheet(STYLESHEET)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(15, 15, 15, 15)

        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        search_tab = QWidget()
        self.tabs.addTab(search_tab, "🔍 Поиск")
        self.setup_search_tab(search_tab)

        replace_tab = QWidget()
        self.tabs.addTab(replace_tab, "📝 Замена")
        self.setup_replace_tab(replace_tab)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Готов к работе")

    # ------------------ Вкладка поиска ------------------
    def setup_search_tab(self, tab):
        layout = QVBoxLayout(tab)
        layout.setSpacing(10)

        # Директория
        dir_group = QGroupBox("📁 Директория для поиска")
        dir_layout = QHBoxLayout(dir_group)
        self.dir_input = QLineEdit()
        self.dir_input.setPlaceholderText("Выберите папку...")
        self.browse_btn = QPushButton("Обзор")
        self.browse_btn.setFixedWidth(100)
        self.browse_btn.clicked.connect(self.browse_directory)
        dir_layout.addWidget(self.dir_input)
        dir_layout.addWidget(self.browse_btn)
        layout.addWidget(dir_group)

        # Поисковый запрос
        search_group = QGroupBox("🔍 Поисковый запрос")
        search_layout = QVBoxLayout(search_group)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Введите текст для поиска...")
        self.search_input.returnPressed.connect(self.start_search)
        search_layout.addWidget(self.search_input)

        options_layout = QHBoxLayout()
        self.case_sensitive_cb = QCheckBox("Учитывать регистр")
        options_layout.addWidget(self.case_sensitive_cb)
        options_layout.addStretch()
        search_layout.addLayout(options_layout)
        layout.addWidget(search_group)

        # Кнопки
        btn_layout = QHBoxLayout()
        self.search_btn = QPushButton("🔎 Начать поиск")
        self.search_btn.clicked.connect(self.start_search)
        self.stop_btn = QPushButton("⏹ Остановить")
        self.stop_btn.setObjectName("stopBtn")
        self.stop_btn.clicked.connect(self.stop_search)
        self.stop_btn.setEnabled(False)
        self.clear_btn = QPushButton("🗑 Очистить")
        self.clear_btn.clicked.connect(self.clear_results)
        btn_layout.addWidget(self.search_btn)
        btn_layout.addWidget(self.stop_btn)
        btn_layout.addWidget(self.clear_btn)
        layout.addLayout(btn_layout)

        # Прогресс
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        # Результаты
        results_group = QGroupBox("📄 Найденные документы (двойной клик — открыть, ПКМ — меню)")
        results_layout = QVBoxLayout(results_group)
        self.results_list = QListWidget()
        self.results_list.setAlternatingRowColors(True)
        self.results_list.itemDoubleClicked.connect(self.open_file)
        self.results_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.results_list.customContextMenuRequested.connect(self.show_context_menu)
        results_layout.addWidget(self.results_list)
        layout.addWidget(results_group, 1)

        formats_label = QLabel("Форматы: .docx, .doc, .pdf, .xlsx, .csv, .txt")
        formats_label.setStyleSheet("color: #666; font-size: 11px;")
        formats_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(formats_label)

    # ------------------ Вкладка замены ------------------
    def setup_replace_tab(self, tab):
        layout = QVBoxLayout(tab)
        layout.setSpacing(10)

        info_label = QLabel("⚠️ Сначала выполните поиск, затем замените текст в найденных файлах")
        info_label.setStyleSheet("color: #666; font-style: italic; padding: 7px;")
        info_label.setWordWrap(True)
        layout.addWidget(info_label)

        # Параметры замены
        replace_group = QGroupBox("📝 Параметры замены")
        replace_layout = QVBoxLayout(replace_group)

        find_layout = QHBoxLayout()
        find_layout.addWidget(QLabel("Найти:"))
        self.replace_search_input = QLineEdit()
        self.replace_search_input.setPlaceholderText("Текст для поиска")
        find_layout.addWidget(self.replace_search_input)
        replace_layout.addLayout(find_layout)

        replace_to_layout = QHBoxLayout()
        replace_to_layout.addWidget(QLabel("Заменить на:"))
        self.replace_to_input = QLineEdit()
        self.replace_to_input.setPlaceholderText("Текст для замены (может быть пустым)")
        replace_to_layout.addWidget(self.replace_to_input)
        replace_layout.addLayout(replace_to_layout)

        options_layout = QHBoxLayout()
        self.replace_case_cb = QCheckBox("Учитывать регистр")
        options_layout.addWidget(self.replace_case_cb)
        options_layout.addStretch()
        replace_layout.addLayout(options_layout)

        layout.addWidget(replace_group)

        # Резервное копирование
        backup_group = QGroupBox("💾 Резервное копирование")
        backup_layout = QVBoxLayout(backup_group)

        self.backup_cb = QCheckBox("Создавать резервные копии перед заменой")
        self.backup_cb.setChecked(True)
        self.backup_cb.stateChanged.connect(self.toggle_backup_options)
        backup_layout.addWidget(self.backup_cb)

        backup_dir_layout = QHBoxLayout()
        backup_dir_layout.addWidget(QLabel("Папка для копий:"))
        self.backup_dir_input = QLineEdit()
        self.backup_dir_input.setPlaceholderText("По умолчанию: создаётся рядом с приложением")
        self.backup_browse_btn = QPushButton("Обзор")
        self.backup_browse_btn.setObjectName("browseSmall")
        self.backup_browse_btn.setFixedWidth(80)
        self.backup_browse_btn.clicked.connect(self.browse_backup_directory)
        backup_dir_layout.addWidget(self.backup_dir_input)
        backup_dir_layout.addWidget(self.backup_browse_btn)
        backup_layout.addLayout(backup_dir_layout)

        self.open_backup_btn = QPushButton("📂 Открыть папку с копиями")
        self.open_backup_btn.setObjectName("browseSmall")
        self.open_backup_btn.clicked.connect(self.open_backup_folder)
        self.open_backup_btn.setEnabled(False)
        backup_layout.addWidget(self.open_backup_btn)

        layout.addWidget(backup_group)

        # Файлы для замены
        files_group = QGroupBox("📂 Файлы для замены")
        files_layout = QVBoxLayout(files_group)
        self.replace_files_list = QListWidget()
        self.replace_files_list.setAlternatingRowColors(True)
        self.replace_files_list.setSelectionMode(QListWidget.MultiSelection)
        files_layout.addWidget(self.replace_files_list)

        select_btns = QHBoxLayout()
        self.select_all_btn = QPushButton("Выбрать все")
        self.select_all_btn.clicked.connect(self.select_all_files)
        self.deselect_all_btn = QPushButton("Снять выделение")
        self.deselect_all_btn.clicked.connect(self.deselect_all_files)
        select_btns.addWidget(self.select_all_btn)
        select_btns.addWidget(self.deselect_all_btn)
        select_btns.addStretch()
        files_layout.addLayout(select_btns)

        layout.addWidget(files_group, 1)

        # Кнопки замены
        replace_btn_layout = QHBoxLayout()
        self.replace_btn = QPushButton("🔄 Выполнить замену")
        self.replace_btn.setObjectName("replaceBtn")
        self.replace_btn.clicked.connect(self.start_replace)
        self.stop_replace_btn = QPushButton("⏹ Остановить")
        self.stop_replace_btn.setObjectName("stopBtn")
        self.stop_replace_btn.clicked.connect(self.stop_replace)
        self.stop_replace_btn.setEnabled(False)
        replace_btn_layout.addWidget(self.replace_btn)
        replace_btn_layout.addWidget(self.stop_replace_btn)
        replace_btn_layout.addStretch()
        layout.addLayout(replace_btn_layout)

        # Прогресс
        self.replace_progress = QProgressBar()
        self.replace_progress.setVisible(False)
        layout.addWidget(self.replace_progress)

        # Лог
        log_group = QGroupBox("📋 Лог операций")
        log_layout = QVBoxLayout(log_group)
        self.replace_log = QTextEdit()
        self.replace_log.setReadOnly(True)
        self.replace_log.setMaximumHeight(120)
        log_layout.addWidget(self.replace_log)
        layout.addWidget(log_group)

        warning_label = QLabel("⚠️ PDF файлы не поддерживают редактирование")
        warning_label.setStyleSheet("color: #e74c3c; font-size: 11px;")
        warning_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(warning_label)

    # ------------------ Методы поиска ------------------
    def browse_directory(self):
        directory = QFileDialog.getExistingDirectory(
            self, "Выберите директорию", "",
            QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks
        )
        if directory:
            self.dir_input.setText(directory)

    def browse_backup_directory(self):
        directory = QFileDialog.getExistingDirectory(
            self, "Выберите папку для резервных копий", "",
            QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks
        )
        if directory:
            self.backup_dir_input.setText(directory)

    def toggle_backup_options(self, state):
        enabled = state == Qt.Checked
        self.backup_dir_input.setEnabled(enabled)
        self.backup_browse_btn.setEnabled(enabled)

    def open_backup_folder(self):
        backup_dir = self.backup_dir_input.text().strip()
        if backup_dir and os.path.isdir(backup_dir):
            try:
                if sys.platform == 'win32':
                    os.startfile(backup_dir)
                elif sys.platform == 'darwin':
                    subprocess.run(['open', backup_dir])
                else:
                    subprocess.run(['xdg-open', backup_dir])
            except Exception as e:
                QMessageBox.warning(self, "Ошибка", f"Не удалось открыть папку:\n{e}")
        else:
            QMessageBox.warning(self, "Ошибка", "Папка с резервными копиями не найдена!")

    def start_search(self):
        directory = self.dir_input.text().strip()
        pattern = self.search_input.text().strip()

        if not directory:
            QMessageBox.warning(self, "Ошибка", "Укажите директорию для поиска!")
            return
        if not os.path.isdir(directory):
            QMessageBox.warning(self, "Ошибка", "Директория не найдена!")
            return
        if not pattern:
            QMessageBox.warning(self, "Ошибка", "Введите поисковый запрос!")
            return

        self.results_list.clear()
        self.found_files.clear()
        self.replace_files_list.clear()
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.search_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.status_bar.showMessage(f"Поиск: \"{pattern}\"...")

        self.replace_search_input.setText(pattern)
        self.replace_case_cb.setChecked(self.case_sensitive_cb.isChecked())

        case_sensitive = self.case_sensitive_cb.isChecked()
        self.search_worker = SearchWorker(directory, pattern, case_sensitive)
        self.search_worker.progress.connect(self.update_progress)
        self.search_worker.file_found.connect(self.add_result)
        self.search_worker.finished_search.connect(self.search_finished)
        self.search_worker.start()

    def stop_search(self):
        if self.search_worker:
            self.search_worker.stop()
            self.status_bar.showMessage("Поиск остановлен")

    def update_progress(self, current: int, total: int):
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(current)
        self.status_bar.showMessage(f"Сканирование: {current}/{total}")

    def add_result(self, filename: str, filepath: str):
        item = QListWidgetItem(f"✅ {filename}")
        item.setData(Qt.UserRole, filepath)
        item.setToolTip(filepath)
        self.results_list.addItem(item)
        self.found_files[filename] = filepath

        ext = Path(filepath).suffix.lower()
        if ext == '.pdf':
            replace_item = QListWidgetItem(f"🚫 {filename} (PDF - только чтение)")
            replace_item.setData(Qt.UserRole, None)
            replace_item.setForeground(QColor("#999999"))
        else:
            replace_item = QListWidgetItem(f"📄 {filename}")
            replace_item.setData(Qt.UserRole, filepath)
            replace_item.setSelected(True)

        replace_item.setToolTip(filepath)
        self.replace_files_list.addItem(replace_item)

    def search_finished(self, found: int, total: int):
        self.progress_bar.setVisible(False)
        self.search_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)

        if total == 0:
            self.status_bar.showMessage("Файлы не найдены")
        else:
            self.status_bar.showMessage(f"Готово! Найдено: {found} из {total} файлов")

        if found == 0 and total > 0:
            QMessageBox.information(self, "Результат",
                f"Поиск завершён.\nСовпадений не найдено в {total} файлах.")
        elif found > 0:
            reply = QMessageBox.question(self, "Поиск завершён",
                f"Найдено {found} файлов.\n\nПерейти к замене?",
                QMessageBox.Yes | QMessageBox.No)
            if reply == QMessageBox.Yes:
                self.tabs.setCurrentIndex(1)

    def clear_results(self):
        self.results_list.clear()
        self.replace_files_list.clear()
        self.found_files.clear()
        self.replace_log.clear()
        self.status_bar.showMessage("Готов к работе")

    # ------------------ Работа с файлами ------------------
    def open_file(self, item: QListWidgetItem):
        filepath = item.data(Qt.UserRole)
        if filepath and os.path.exists(filepath):
            try:
                if sys.platform == 'win32':
                    os.startfile(filepath)
                elif sys.platform == 'darwin':
                    subprocess.run(['open', filepath])
                else:
                    subprocess.run(['xdg-open', filepath])
                self.status_bar.showMessage(f"Открыт: {Path(filepath).name}")
            except Exception as e:
                QMessageBox.warning(self, "Ошибка", f"Не удалось открыть файл:\n{e}")
        else:
            QMessageBox.warning(self, "Ошибка", "Файл не найден!")

    def show_context_menu(self, position):
        item = self.results_list.itemAt(position)
        if not item:
            return
        filepath = item.data(Qt.UserRole)
        if not filepath:
            return

        menu = QMenu(self)
        open_action = QAction("📄 Открыть файл", self)
        open_action.triggered.connect(lambda: self.open_file(item))
        menu.addAction(open_action)

        open_folder_action = QAction("📁 Открыть папку", self)
        open_folder_action.triggered.connect(lambda: self.open_folder(filepath))
        menu.addAction(open_folder_action)

        menu.addSeparator()
        copy_path_action = QAction("📋 Копировать путь", self)
        copy_path_action.triggered.connect(lambda: self.copy_path(filepath))
        menu.addAction(copy_path_action)
        menu.exec_(QCursor.pos())

    def open_folder(self, filepath: str):
        if os.path.exists(filepath):
            try:
                if sys.platform == 'win32':
                    subprocess.run(['explorer', '/select,', filepath])
                elif sys.platform == 'darwin':
                    subprocess.run(['open', '-R', filepath])
                else:
                    subprocess.run(['xdg-open', str(Path(filepath).parent)])
                self.status_bar.showMessage(f"Открыта папка: {Path(filepath).parent}")
            except Exception as e:
                QMessageBox.warning(self, "Ошибка", f"Не удалось открыть папку:\n{e}")

    def copy_path(self, filepath: str):
        clipboard = QCoreApplication.clipboard()
        clipboard.setText(filepath)
        self.status_bar.showMessage(f"Путь скопирован: {filepath}")

    # ------------------ Методы замены ------------------
    def select_all_files(self):
        for i in range(self.replace_files_list.count()):
            item = self.replace_files_list.item(i)
            if item.data(Qt.UserRole):
                item.setSelected(True)

    def deselect_all_files(self):
        for i in range(self.replace_files_list.count()):
            self.replace_files_list.item(i).setSelected(False)

    def start_replace(self):
        search = self.replace_search_input.text().strip()
        replace = self.replace_to_input.text()

        if not search:
            QMessageBox.warning(self, "Ошибка", "Укажите текст для поиска!")
            return

        selected_files = []
        for i in range(self.replace_files_list.count()):
            item = self.replace_files_list.item(i)
            if item.isSelected() and item.data(Qt.UserRole):
                selected_files.append(item.data(Qt.UserRole))

        if not selected_files:
            QMessageBox.warning(self, "Ошибка", "Выберите файлы для замены!")
            return

        msg = f"Заменить \"{search}\" на \"{replace}\"\nв {len(selected_files)} файлах?"
        reply = QMessageBox.question(self, "Подтверждение", msg,
            QMessageBox.Yes | QMessageBox.No)
        if reply != QMessageBox.Yes:
            return

        backup_dir = ""
        if self.backup_cb.isChecked():
            custom_dir = self.backup_dir_input.text().strip()
            if custom_dir:
                backup_dir = os.path.join(custom_dir, f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
            else:
                backup_dir = f"backups_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            Path(backup_dir).mkdir(parents=True, exist_ok=True)
            self.backup_dir_input.setText(backup_dir)
            self.open_backup_btn.setEnabled(True)

        self.replace_log.clear()
        self.replace_log.append(f"🚀 Начало замены: \"{search}\" → \"{replace}\"")
        self.replace_log.append(f"📂 Файлов для обработки: {len(selected_files)}")
        if backup_dir:
            self.replace_log.append(f"💾 Резервные копии: {backup_dir}\n")

        self.replace_progress.setVisible(True)
        self.replace_progress.setValue(0)
        self.replace_btn.setEnabled(False)
        self.stop_replace_btn.setEnabled(True)

        case_sensitive = self.replace_case_cb.isChecked()
        self.replace_worker = ReplaceWorker(
            selected_files, search, replace,
            case_sensitive, self.backup_cb.isChecked(), backup_dir
        )
        self.replace_worker.progress.connect(self.update_replace_progress)
        self.replace_worker.file_replaced.connect(self.on_file_replaced)
        self.replace_worker.file_skipped.connect(self.on_file_skipped)
        self.replace_worker.error.connect(self.on_replace_error)
        self.replace_worker.finished_replace.connect(self.replace_finished)
        self.replace_worker.start()

    def stop_replace(self):
        if self.replace_worker:
            self.replace_worker.stop()
            self.replace_log.append("\n⏹ Замена остановлена")

    def update_replace_progress(self, current: int, total: int, filename: str):
        self.replace_progress.setMaximum(total)
        self.replace_progress.setValue(current)
        self.status_bar.showMessage(f"Обработка: {filename} ({current}/{total})")

    def on_file_replaced(self, filename: str, filepath: str, count: int):
        self.replace_log.append(f"✅ {filename}: {count} замен")

    def on_file_skipped(self, filename: str, reason: str):
        self.replace_log.append(f"⏭️ {filename}: {reason}")

    def on_replace_error(self, filename: str, error: str):
        self.replace_log.append(f"❌ {filename}: {error}")

    def replace_finished(self, total_replacements: int, files_processed: int):
        self.replace_progress.setVisible(False)
        self.replace_btn.setEnabled(True)
        self.stop_replace_btn.setEnabled(False)

        self.replace_log.append(f"\n{'='*40}")
        self.replace_log.append(f"✅ Завершено: {total_replacements} замен в {files_processed} файлах")
        self.status_bar.showMessage(f"Замена завершена: {total_replacements} замен в {files_processed} файлах")
        QMessageBox.information(self, "Замена завершена",
            f"Выполнено {total_replacements} замен в {files_processed} файлах.")