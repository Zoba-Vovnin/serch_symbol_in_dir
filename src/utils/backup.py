import shutil
from pathlib import Path

def create_backup(filepath: str, backup_dir: str) -> str:
    """
    Создаёт резервную копию файла в указанной папке.
    Если файл с таким именем уже существует, добавляет числовой суффикс.
    Возвращает путь к созданной резервной копии.
    """
    backup_path = Path(backup_dir) / Path(filepath).name
    original = backup_path
    counter = 1
    while backup_path.exists():
        backup_path = original.with_stem(f"{original.stem}_{counter}")
        counter += 1
    shutil.copy2(filepath, backup_path)
    return str(backup_path)