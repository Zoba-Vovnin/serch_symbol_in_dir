import csv
import re
from pathlib import Path

from docx import Document
from pypdf import PdfReader
import openpyxl


# ---------- Извлечение текста для поиска ----------

def extract_text_docx(filepath: str) -> str:
    """Извлекает весь текст из .docx"""
    try:
        doc = Document(filepath)
        text_parts = []
        for para in doc.paragraphs:
            text_parts.append(para.text)
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    text_parts.append(cell.text)
        for section in doc.sections:
            for hf in (section.header, section.footer):
                if not hf.is_linked_to_previous:
                    for para in hf.paragraphs:
                        text_parts.append(para.text)
        return "\n".join(text_parts)
    except Exception:
        return ""

def extract_text_pdf(filepath: str) -> str:
    """Извлекает текст из .pdf"""
    try:
        reader = PdfReader(filepath)
        text_parts = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                text_parts.append(text)
        return "\n".join(text_parts)
    except Exception:
        return ""

def extract_text_xlsx(filepath: str) -> str:
    """Извлекает текст из .xlsx"""
    try:
        wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
        text_parts = []
        for sheet in wb.sheetnames:
            for row in wb[sheet].iter_rows(values_only=True):
                for cell in row:
                    if cell is not None:
                        text_parts.append(str(cell))
        wb.close()
        return "\n".join(text_parts)
    except Exception:
        return ""

def extract_text_csv(filepath: str) -> str:
    """Извлекает текст из .csv"""
    for encoding in ('utf-8', 'cp1251', 'latin-1'):
        try:
            with open(filepath, 'r', encoding=encoding, errors='ignore') as f:
                reader = csv.reader(f)
                rows = ["\t".join(row) for row in reader]
                return "\n".join(rows)
        except Exception:
            continue
    return ""

def extract_text_txt(filepath: str) -> str:
    """Извлекает текст из .txt"""
    for encoding in ('utf-8', 'cp1251', 'latin-1'):
        try:
            with open(filepath, 'r', encoding=encoding, errors='ignore') as f:
                return f.read()
        except Exception:
            continue
    return ""

def extract_text_doc(filepath: str) -> str:
    """Извлекает текст из старого .doc (бинарное чтение)"""
    try:
        with open(filepath, 'rb') as f:
            content = f.read()
        for encoding in ('utf-8', 'cp1251', 'latin-1'):
            try:
                return content.decode(encoding, errors='ignore')
            except Exception:
                continue
    except Exception:
        pass
    return ""


# ---------- Замена текста ----------

def get_regex_pattern(search: str, case_sensitive: bool) -> re.Pattern:
    flags = 0 if case_sensitive else re.IGNORECASE
    return re.compile(re.escape(search), flags)

def replace_in_txt(filepath: str, pattern: re.Pattern, replace: str) -> int:
    """Замена в текстовых файлах (CSV/TXT). Возвращает количество замен."""
    encodings = ['utf-8', 'cp1251', 'latin-1']
    for encoding in encodings:
        try:
            with open(filepath, 'r', encoding=encoding) as f:
                content = f.read()
            count = len(pattern.findall(content))
            if count > 0:
                new_content = pattern.sub(replace, content)
                with open(filepath, 'w', encoding=encoding) as f:
                    f.write(new_content)
            return count
        except UnicodeDecodeError:
            continue
    return 0

def replace_in_docx(filepath: str, pattern: re.Pattern, replace: str) -> int:
    """Замена в .docx файлах."""
    count = 0
    doc = Document(filepath)

    for para in doc.paragraphs:
        matches = len(pattern.findall(para.text))
        if matches > 0:
            count += matches
            for run in para.runs:
                run.text = pattern.sub(replace, run.text)

    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    matches = len(pattern.findall(para.text))
                    if matches > 0:
                        count += matches
                        for run in para.runs:
                            run.text = pattern.sub(replace, run.text)

    for section in doc.sections:
        for hf in (section.header, section.footer):
            if not hf.is_linked_to_previous:
                for para in hf.paragraphs:
                    matches = len(pattern.findall(para.text))
                    if matches > 0:
                        count += matches
                        for run in para.runs:
                            run.text = pattern.sub(replace, run.text)

    if count > 0:
        doc.save(filepath)
    return count

def replace_in_xlsx(filepath: str, pattern: re.Pattern, replace: str) -> int:
    """Замена в .xlsx файлах."""
    count = 0
    wb = openpyxl.load_workbook(filepath)
    for sheet in wb.worksheets:
        for row in sheet.iter_rows():
            for cell in row:
                if cell.value is not None and isinstance(cell.value, str):
                    matches = len(pattern.findall(cell.value))
                    if matches > 0:
                        count += matches
                        cell.value = pattern.sub(replace, cell.value)
    if count > 0:
        wb.save(filepath)
    wb.close()
    return count

def replace_in_doc(filepath: str, search: str, replace: str, case_sensitive: bool) -> int:
    """Замена в .doc с использованием win32com (только Windows)."""
    import sys
    if sys.platform != 'win32':
        raise Exception("DOC редактирование доступно только на Windows")
    try:
        import win32com.client
        import pythoncom
    except ImportError:
        raise Exception("Требуется pywin32: pip install pywin32")

    count = 0
    try:
        pythoncom.CoInitialize()
        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False
        doc = word.Documents.Open(str(Path(filepath).resolve()))
        find = doc.Content.Find
        find.ClearFormatting()
        find.Replacement.ClearFormatting()
        find.Text = search
        find.Replacement.Text = replace
        find.Forward = True
        find.Wrap = 1
        find.MatchCase = case_sensitive

        temp_range = doc.Content
        while temp_range.Find.Execute(FindText=search, MatchCase=case_sensitive):
            count += 1
            temp_range.Start = temp_range.End

        if count > 0:
            find.Execute(Replace=2)
            doc.Save()

        doc.Close(False)
        word.Quit()
    finally:
        try:
            pythoncom.CoUninitialize()
        except:
            pass
    return count