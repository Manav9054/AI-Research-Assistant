import os
import re
import pymupdf


def load_pdf(file_path):
    if not file_path or not isinstance(file_path, str) or not os.path.isfile(file_path):
        return []

    extracted_pages = []

    try:
        with pymupdf.open(file_path) as pdf_document:
            for page_number, page in enumerate(pdf_document, start=1):
                page_text = page.get_text("text")

                page_text = page_text.replace("\xa0", " ")
                page_text = re.sub(r"[ \t]+", " ", page_text)
                page_text = re.sub(r"\n{3,}", "\n\n", page_text)
                page_text = page_text.strip()

                if page_text:
                    extracted_pages.append({
                        "text": page_text,
                        "page_number": page_number,
                        "source": os.path.basename(file_path),
                    })

        return extracted_pages

    except Exception as error:
        print(f"Error reading PDF: {error}")
        return []