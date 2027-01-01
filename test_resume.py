from backend.resume_parser import extract_resume_text

pdf_path = "uploads/test_resume.pdf"

text = extract_resume_text(pdf_path)

print("RESUME CONTENT:")
print(text)