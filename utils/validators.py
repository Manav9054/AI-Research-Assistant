from pathlib import Path


def is_valid_question(question):
    return isinstance(question, str) and bool(question.strip())


def validate_pdf_paths(pdf_files):
    if not pdf_files:
        return False, "Please upload at least one research paper (PDF)."

    file_list = pdf_files if isinstance(pdf_files, (list, tuple)) else [pdf_files]
    valid_paths = []

    for item in file_list:
        if not item:
            continue
        path = Path(str(item))
        if not path.exists() or not path.is_file():
            return False, f"Uploaded file was not found: {path.name}"
        if path.suffix.lower() != ".pdf":
            return False, f"Unsupported file type '{path.suffix}' for '{path.name}'. Expected a .pdf file."
        valid_paths.append(str(path))

    if not valid_paths:
        return False, "No valid PDF files were provided."

    return True, valid_paths


def is_non_empty_text(value):
    return isinstance(value, str) and bool(value.strip())