import os
import fitz


# ==========================================
# PDF CONFIGURATION
# ==========================================

MAX_PDF_SIZE = 10 * 1024 * 1024  # 10 MB

MAX_PDF_PAGES = 50

MAX_EXTRACTED_CHARACTERS = 200000


# ==========================================
# RESUME TEXT EXTRACTION
# ==========================================

def extract_resume_text(pdf_path: str) -> str:
    """
    Securely extracts text from a PDF resume.

    Security checks:
    1. Checks whether the file exists.
    2. Checks PDF file size.
    3. Validates PDF signature.
    4. Rejects encrypted PDFs.
    5. Limits the number of pages.
    6. Limits extracted text length.
    7. Closes the PDF document safely.
    """

    if not pdf_path:
        raise ValueError("PDF file path is required.")

    if not os.path.isfile(pdf_path):
        raise FileNotFoundError("Resume PDF file not found.")

    file_size = os.path.getsize(pdf_path)

    if file_size == 0:
        raise ValueError("Uploaded PDF file is empty.")

    if file_size > MAX_PDF_SIZE:
        raise ValueError("PDF file exceeds the 10 MB limit.")

    # Validate actual PDF signature.

    with open(pdf_path, "rb") as file:
        signature = file.read(5)

    if signature != b"%PDF-":
        raise ValueError("Invalid PDF file format.")

    document = None

    try:

        document = fitz.open(pdf_path)

        if not document.is_pdf:
            raise ValueError("Uploaded document is not a valid PDF.")

        if document.needs_pass:
            raise ValueError("Password-protected PDFs are not supported.")

        if document.page_count == 0:
            raise ValueError("PDF contains no pages.")

        if document.page_count > MAX_PDF_PAGES:
            raise ValueError(
                f"PDF exceeds the maximum limit of {MAX_PDF_PAGES} pages."
            )

        extracted_text = []

        total_characters = 0

        for page in document:

            page_text = page.get_text("text")

            remaining_characters = (
                MAX_EXTRACTED_CHARACTERS - total_characters
            )

            if remaining_characters <= 0:
                break

            page_text = page_text[:remaining_characters]

            extracted_text.append(page_text)

            total_characters += len(page_text)

        result = "\n".join(extracted_text).strip()

        if not result:
            raise ValueError(
                "No readable text found in the PDF. "
                "Scanned resumes may require OCR."
            )

        return result

    except (ValueError, FileNotFoundError):
        raise

    except Exception as error:
        raise ValueError(
            "Unable to read the PDF. Please upload a valid, readable resume."
        ) from error

    finally:

        if document is not None:
            document.close()