"""
test_modules.py
Checks for the project. Run in this order:
    python create_samples.py
    python train_model.py
    python test_modules.py

File handling and matching tests must PASS exactly.
AI tests print CHECK if the model misses something. A trained model is
never perfect, so those are quality checks, not strict failures.
"""

from experience import find_experience
from job_matcher import match_skills
from resume_parser import ResumeError, read_resume
from scoring import calculate_resume_score
from skill_extractor import build_alias_map, extract_skills, load_model, load_skills_database

model = load_model()
alias_map = build_alias_map(load_skills_database())


def read_sample(filename):
    with open(f"sample_files/{filename}", "rb") as file:
        return read_resume(filename, file.read())


def expect_error(name, filename, data):
    try:
        read_resume(filename, data)
    except ResumeError:
        print(f"PASS: {name}")
    else:
        raise AssertionError(f"FAIL: {name} should have been rejected")


def ai_check(name, condition):
    print(f"{'PASS' if condition else 'CHECK (model quality)'}: {name}")


print("--- File handling and matching (must all PASS) ---")
expect_error("empty resume", "empty_resume.docx",
             open("sample_files/empty_resume.docx", "rb").read())
expect_error("fake PDF", "fake_resume.pdf",
             open("sample_files/fake_resume.pdf", "rb").read())
expect_error("wrong file type", "notes.txt", b"hello")
expect_error("file over 5 MB", "big.pdf", b"%PDF" + b"0" * (5 * 1024 * 1024 + 1))

result = match_skills(["Python", "SQL"], ["Python", "SQL", "Java", "Leadership"])
assert result["percentage"] == 50.0
assert result["missing"] == ["Java", "Leadership"]
print("PASS: job matching formula")

assert calculate_resume_score([], [], None)["score"] == 0
assert calculate_resume_score(["a"] * 8, ["b"] * 5, 100)["score"] == 100
assert calculate_resume_score(["a"] * 4, [], None)["score"] == 30
print("PASS: resume score")

def fake_mention(text, word, name):
    start = text.index(word)
    return {"name": name, "kind": "TECH", "start": start, "end": start + len(word)}


print("\n--- Experience rules (must all PASS) ---")
sample = "4 years of sales experience. Python (2 years). Worked 3 months in inventory. 5+ years of experience."
found = find_experience(sample, [fake_mention(sample, "sales", "Sales"),
                                 fake_mention(sample, "Python", "Python"),
                                 fake_mention(sample, "inventory", "Inventory Management")])
assert found["per_skill"] == {"Sales": 48, "Python": 24, "Inventory Management": 3}, found
assert found["overall"] == 60, found
print("PASS: years and months linked to skills, overall experience found")

sample = "Python 3 years, React 1.5 years of hands-on use"
found = find_experience(sample, [fake_mention(sample, "Python", "Python"), fake_mention(sample, "React", "React")])
assert found["per_skill"] == {"Python": 36, "React": 18}, found
print("PASS: durations after a skill")

print("\n--- AI model quality ---")
skills = extract_skills(read_sample("resume_technical.pdf"), model, alias_map)
ai_check("PDF: finds Python and SQL",
         "Python" in skills["technical"] and "SQL" in skills["technical"])

skills = extract_skills(read_sample("resume_technical.docx"), model, alias_map)
ai_check("DOCX: finds Java and Networking",
         "Java" in skills["technical"] and "Networking" in skills["technical"])

skills = extract_skills(read_sample("resume_soft_skills.docx"), model, alias_map)
ai_check("soft skills: finds Communication and Leadership",
         "Communication" in skills["soft"] and "Leadership" in skills["soft"])

skills = extract_skills(read_sample("resume_no_skills.pdf"), model, alias_map)
ai_check("no-skills resume: finds nothing", skills == {"technical": [], "soft": []})

job = open("sample_files/job_A_matches_and_misses.txt").read()
required = extract_skills(job, model, alias_map)
ai_check("job description: finds Python, SQL, Machine Learning, Java, Leadership",
         {"Python", "SQL", "Machine Learning", "Java"} <= set(required["technical"])
         and "Leadership" in required["soft"])

new = extract_skills("I am proficient in Docker and Kubernetes with good negotiation.",
                     model, alias_map)
print("Skills found (Kubernetes was never in training):", new)

for title, text, expected in [
    ("shopkeeper", "Shop keeper with 4 years of experience. Cash handling, inventory management, billing.", "Cash Handling"),
    ("dentist", "Dentist. Skills: root canal treatment, teeth cleaning, orthodontics, patient care.", "Dental Procedures"),
    ("civil engineer", "Civil engineer. Proficient in AutoCAD, Revit, STAAD Pro and site supervision.", "AutoCAD"),
    ("mechanical engineer", "Mechanical engineer. SolidWorks, CNC machining, welding, thermodynamics.", "Welding"),
    ("accountant", "Accountant. QuickBooks, payroll, taxation, financial analysis.", "Payroll"),
]:
    found = extract_skills(text, model, alias_map)
    ai_check(f"{title}: finds {expected}", expected in found["technical"])

print("\nDone.")
