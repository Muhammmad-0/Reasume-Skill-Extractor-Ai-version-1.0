"""
create_samples.py
Creates sample resumes and job descriptions in a 'sample_files' folder.
Run once:  python create_samples.py
"""

import os

from docx import Document

os.makedirs("sample_files", exist_ok=True)

TECHNICAL_TEXT = """Ali Khan - Computer Science Student

Skills: Python, Java, SQL, HTML, CSS, JavaScript, Machine Learning.
Built a data analysis project using Python and SQL.
Completed a course in computer networking."""

SOFT_TEXT = """Sara Ahmed - Student

Strong communication skills and great teamwork.
Led a team of five students in a college project.
Good time management, critical thinking and problem-solving.
Highly adaptable to new environments."""

NO_SKILLS_TEXT = """Bilal Raza

I enjoy gardening, painting and long walks.
Hobbies include cooking and bird watching."""


def make_pdf(path, text):
    import fitz  # PyMuPDF
    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_textbox(fitz.Rect(50, 50, 550, 790), text, fontsize=11)
    pdf.save(path)
    pdf.close()


def make_docx(path, text):
    document = Document()
    for line in text.split("\n"):
        document.add_paragraph(line)
    document.save(path)


make_pdf("sample_files/resume_technical.pdf", TECHNICAL_TEXT)      # valid PDF, technical
make_docx("sample_files/resume_technical.docx", TECHNICAL_TEXT)    # valid DOCX, technical
make_docx("sample_files/resume_soft_skills.docx", SOFT_TEXT)       # valid DOCX, soft
make_pdf("sample_files/resume_no_skills.pdf", NO_SKILLS_TEXT)      # no matching skills
Document().save("sample_files/empty_resume.docx")                  # empty resume

# Invalid files
with open("sample_files/fake_resume.pdf", "w") as f:
    f.write("I am just a text file pretending to be a PDF. Python SQL")
with open("sample_files/notes.txt", "w") as f:
    f.write("This is a text file.")

# Sample job descriptions
with open("sample_files/job_A_matches_and_misses.txt", "w") as f:
    f.write("We are hiring a developer with Python, SQL, Machine Learning and "
            "Leadership. Knowledge of Java is a plus.")
with open("sample_files/job_B_no_skills.txt", "w") as f:
    f.write("We need someone who is good with cooking and gardening.")

print("Sample files created in the 'sample_files' folder.")
