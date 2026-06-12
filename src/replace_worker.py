from pathlib import Path
from PyQt5.QtCore import QThread, pyqtSignal

from src.utils.file_handlers import (
    get_regex_pattern,
    replace_in_txt,
    replace_in_docx,
    replace_in_xlsx,
    replace_in_doc
)
from src.utils.backup import create_backup

class ReplaceWorker(QThread):
    progress = pyqtSignal(int, int, str)
    file_replaced = pyqtSignal(str, str, int)
    file_skipped = pyqtSignal(str, str)
    finished_replace = pyqtSignal(int, int)
    error = pyqtSignal(str, str)

    def __init__(self, files: list, search: str, replace: str,
                 case_sensitive: bool, create_backup: bool, backup_dir: str):
        super().__init__()
        self.files = files
        self.search = search
        self.replace = replace
        self.case_sensitive = case_sensitive
        self.create_backup = create_backup
        self.backup_dir = backup_dir
        self.is_running = True

    def run(self):
        total_replacements = 0
        files_processed = 0

        replacers = {
            '.docx': self._replace_in_docx,
            '.doc': self._replace_in_doc,
            '.xlsx': self._replace_in_xlsx,
            '.csv': self._replace_in_txt,
            '.txt': self._replace_in_txt,
        }

        total = len(self.files)

        for i, filepath in enumerate(self.files, 1):
            if not self.is_running:
                break

            filename = Path(filepath).name
            ext = Path(filepath).suffix.lower()
            self.progress.emit(i, total, filename)

            if ext == '.pdf':
                self.file_skipped.emit(filename, "PDF не поддерживает редактирование")
                continue

            replacer = replacers.get(ext)
            if not replacer:
                self.file_skipped.emit(filename, f"Формат {ext} не поддерживается")
                continue

            try:
                if self.create_backup:
                    create_backup(filepath, self.backup_dir)

                count = replacer(filepath)

                if count > 0:
                    self.file_replaced.emit(filename, filepath, count)
                    total_replacements += count
                    files_processed += 1
                else:
                    self.file_skipped.emit(filename, "Совпадений не найдено")

            except Exception as e:
                self.error.emit(filename, str(e))

        self.finished_replace.emit(total_replacements, files_processed)

    def _get_pattern(self):
        return get_regex_pattern(self.search, self.case_sensitive)

    def _replace_in_txt(self, filepath: str) -> int:
        pattern = self._get_pattern()
        return replace_in_txt(filepath, pattern, self.replace)

    def _replace_in_docx(self, filepath: str) -> int:
        pattern = self._get_pattern()
        return replace_in_docx(filepath, pattern, self.replace)

    def _replace_in_xlsx(self, filepath: str) -> int:
        pattern = self._get_pattern()
        return replace_in_xlsx(filepath, pattern, self.replace)

    def _replace_in_doc(self, filepath: str) -> int:
        return replace_in_doc(filepath, self.search, self.replace, self.case_sensitive)

    def stop(self):
        self.is_running = False