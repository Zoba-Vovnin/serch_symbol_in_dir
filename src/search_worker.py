import os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from PyQt5.QtCore import QThread, pyqtSignal

from src.utils.file_handlers import (
    extract_text_docx, extract_text_pdf, extract_text_xlsx,
    extract_text_csv, extract_text_txt, extract_text_doc
)

class SearchWorker(QThread):
    progress = pyqtSignal(int, int)
    file_found = pyqtSignal(str, str)
    finished_search = pyqtSignal(int, int)

    def __init__(self, directory: str, pattern: str, case_sensitive: bool = False):
        super().__init__()
        self.directory = directory
        self.pattern = pattern
        self.case_sensitive = case_sensitive
        self.is_running = True

    def run(self):
        extensions = ('.doc', '.docx', '.pdf', '.xlsx', '.csv', '.txt')
        files = [
            str(p) for p in Path(self.directory).rglob('*')
            if p.suffix.lower() in extensions and not p.name.startswith('~$')
        ]

        total = len(files)
        found_count = 0

        if not files:
            self.finished_search.emit(0, 0)
            return

        with ThreadPoolExecutor(max_workers=min(8, len(files))) as executor:
            futures = {executor.submit(self.check_file, f): f for f in files}
            for i, future in enumerate(as_completed(futures), 1):
                if not self.is_running:
                    break
                filepath = futures[future]
                self.progress.emit(i, total)
                try:
                    if future.result(timeout=30):
                        found_count += 1
                        self.file_found.emit(Path(filepath).name, filepath)
                except Exception:
                    pass

        self.finished_search.emit(found_count, total)

    def check_file(self, filepath: str) -> bool:
        ext = Path(filepath).suffix.lower()
        handlers = {
            '.docx': self._extract_and_check(extract_text_docx),
            '.doc': self._extract_and_check(extract_text_doc),
            '.pdf': self._extract_and_check(extract_text_pdf),
            '.xlsx': self._extract_and_check(extract_text_xlsx),
            '.csv': self._extract_and_check(extract_text_csv),
            '.txt': self._extract_and_check(extract_text_txt),
        }
        handler = handlers.get(ext)
        return handler(filepath) if handler else False

    def _extract_and_check(self, extract_func):
        """Возвращает функцию, которая извлекает текст и проверяет наличие паттерна."""
        def wrapper(filepath: str) -> bool:
            try:
                text = extract_func(filepath)
                if self.case_sensitive:
                    return self.pattern in text
                else:
                    return self.pattern.lower() in text.lower()
            except Exception:
                return False
        return wrapper

    def stop(self):
        self.is_running = False