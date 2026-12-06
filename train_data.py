"""
train_data.py
Creates the LABELED TRAINING DATA for the AI.

Each example is a sentence plus where the skills are:
    ("Skills: Python, SQL.", [(8, 14, "TECH"), (16, 19, "TECH")])
                               start end  label
The AI studies thousands of these to learn what skills and the words around
them look like. Sentences are made from templates so nobody has to label
thousands of lines by hand.
"""

import json
import random
import re
from functools import lru_cache
from pathlib import Path

DATABASE_PATH = Path(__file__).parent / "skills_database.json"

# Skills used for training in addition to skills_database.json
EXTRA_TECH = ["React", "Docker", "Git", "Excel", "TensorFlow", "Linux",
              "Django", "PHP", "MongoDB", "Cybersecurity", "Power BI", "C#"]
EXTRA_SOFT = ["Creativity", "Negotiation", "Decision Making", "Public Speaking",
              "Conflict Resolution", "Empathy"]

# Skills the AI NEVER sees in training. They are used only for the final
# exam, to measure whether the AI can spot brand-new skills from context.
UNSEEN_TECH = ["Kubernetes", "Flask", "Photoshop", "Scala", "Tableau",
               "Kotlin", "Selenium", "Figma"]
UNSEEN_SOFT = ["Mentoring", "Patience", "Self Motivation", "Initiative"]

# "{}" is where a skill goes. kind says which skill type fits the sentence.
TRAIN_TEMPLATES = [
    ("Skills: {}, {}, {}, {}.", "tech"),
    ("Technical skills include {}, {} and {}.", "tech"),
    ("Experienced in {} and {}.", "tech"),
    ("Built a project using {} and {}.", "tech"),
    ("Completed a university course in {}.", "tech"),
    ("Knowledge of {} is required.", "tech"),
    ("We are looking for a developer with {}, {} and {}.", "tech"),
    ("Hands-on experience with {} and {}.", "tech"),
    ("Familiar with {}, {}, {} and {}.", "tech"),
    ("Internship: used {} to analyse customer data.", "tech"),
    ("Programming languages\n- {}\n- {}\n- {}", "tech"),
    ("Built a {} project using {} and {}.", "tech"),
    ("Worked on a {} project for my university.", "tech"),
    ("Completed a {} course online.", "tech"),
    ("Created a {} dashboard with {}.", "tech"),
    ("My {} skills improved during the internship.", "tech"),
    ("{} | {} | {} | {}", "tech"),
    ("{} (2 years), {} (1 year)", "tech"),
    ("Technologies: {}; {}; {}", "tech"),
    ("Strong {} and {} skills.", "soft"),
    ("Soft skills: {}, {}, {}.", "soft"),
    ("Demonstrated {} and {} during a group project.", "soft"),
    ("The ideal candidate has excellent {} and {}.", "soft"),
    ("Known for {} and {} in a fast-paced environment.", "soft"),
    ("Applied {} while managing a college society.", "soft"),
    ("Skills: {}, {}, {}, {} and {}.", "mixed"),
    ("Looking for someone with {}, {} and good {}.", "mixed"),
    ("Used {} and {} to deliver projects on time with {}.", "mixed"),
    ("Core skills\n{}\n{}\n{}\n{}", "mixed"),
]

# Sentences with experience durations. {D} becomes "3 years", "6 months", ...
DURATIONS = ["1 year", "2 years", "3 years", "4 years", "5 years", "6+ years", "10 years",
             "6 months", "3 months", "18 months", "one year", "two years", "1.5 years",
             "2+ years", "8 months"]
DURATION_TEMPLATES = [
    ("{D} of {} experience.", "tech"),
    ("{D} of experience in {} and {}.", "tech"),
    ("{} ({D})", "tech"),
    ("{} - {D}", "tech"),
    ("{} ({D}), {} ({D})", "tech"),
    ("Worked {D} in {}.", "tech"),
    ("{D} {}, {D} of {}, {} and {}.", "tech"),
    ("Experience: {D} of {}", "tech"),
    ("Over {D} of hands-on experience with {}.", "tech"),
    ("{} experience: {D}", "tech"),
    ("Accountant with {D} of experience in {}.", "tech"),
    ("Software developer: {D} {}, {D} of {}.", "tech"),
    ("Worked {D} in {} with good {}.", "mixed"),
    ("{D} of {} and {} experience in a team.", "mixed"),
]
DEV_DURATION_TEMPLATES = [
    ("I have {D} behind me in {}.", "tech"),
    ("{} for {D}.", "tech"),
    ("Spent {D} doing {} and {}.", "tech"),
]

# Held-out templates with DIFFERENT wording (never used for training).
DEV_TEMPLATES = [
    ("Languages I use daily: {}, {} and {}.", "tech"),
    ("Wrote scripts in {} for my final-year thesis.", "tech"),
    ("Strong background in {}.", "tech"),
    ("My mentors praised my {} and {}.", "soft"),
    ("Highly skilled in {}.", "soft"),
    ("Tools: {}, {}. Strengths: {}, {}.", "mixed"),
]

# Building blocks for MANY different sentences: prefix + skill list + suffix.
# Mixing them gives thousands of wordings, so the AI cannot just memorise phrases.
TECH_PREFIXES = ["Skills:", "Technical skills:", "Proficient in", "Experienced in",
                 "Experience with", "Worked with", "Familiar with", "Knowledge of",
                 "Strong knowledge of", "Hands-on experience with", "Requirements:",
                 "We need someone with", "Must know", "Built projects using",
                 "Developed applications in", "Completed courses in", "Used",
                 "Tech stack:", "Languages:", "Preferred:", "Looking for a developer skilled in",
                 "Taught myself", "Responsible for work in", "Comfortable with"]
SOFT_PREFIXES = ["Soft skills:", "Strengths:", "Strong", "Excellent", "Good",
                 "Demonstrated", "Known for", "Candidate should have", "Applied",
                 "Key strengths include", "Showed", "Valued for", "Great"]
TECH_SUFFIXES = ["", ".", " for university projects.", " during my internship.",
                 " at work.", " in my final project.", " is a plus."]
SOFT_SUFFIXES = ["", ".", " skills.", " abilities.", " in a team project.",
                 " during my internship.", " at university."]

DEV_TECH_PREFIXES = ["Languages I use daily:", "Wrote scripts in", "Strong background in",
                     "Certified in", "Currently learning", "Self-taught in", "Tools I like:"]
DEV_SOFT_PREFIXES = ["My mentors praised my", "Highly skilled in", "Recognised for",
                     "Brings", "People describe me as having"]
DEV_TECH_SUFFIXES = [".", " for my final-year thesis.", " every day.", " (intermediate)."]
DEV_SOFT_SUFFIXES = [".", " skills.", " in every group I join."]

# Things after the same prefixes that are NOT skills (the AI must say "no").
NOT_SKILLS = ["English", "Urdu", "Mathematics", "Physics", "Biology", "children",
              "customer service", "cooking", "farming", "painting", "Dr Ahmed",
              "Pakistan", "the library", "football"]

# Sentences that contain NO skills. The AI must learn to leave them alone,
# especially headings and capitalised names.
NEGATIVE_SENTENCES = [
    "I enjoy gardening, painting and long walks.",
    "Bachelor of Science in Computer Science, 2023 to 2027.",
    "Email: ali.khan@example.com | Phone: 0300-1234567",
    "Hobbies include cooking and bird watching.",
    "I visited the island of Java during my holidays.",
    "My pet python is two metres long.",
    "References are available on request.",
    "Awarded a scholarship for academic excellence.",
    "Volunteered at a local charity event.",
    "SKILLS", "EDUCATION", "EXPERIENCE", "PROJECTS", "SUMMARY", "CONTACT",
    "Technical Skills", "Soft Skills", "Work Experience", "Personal Details",
    "Date of birth: 12 March 2004.",
    "Languages spoken: English and Urdu.",
    "I like watching cricket on weekends.",
]
NEGATIVE_TEMPLATES = [
    "Name: {}", "{}", "{}, {}", "Intern at {} in {}.",
    "Studied at {} from 2023 to 2027.", "Worked at {} as a trainee.",
    "Final year student at {}.", "Address: {}, Pakistan",
]
NAME_WORDS = ["Ali Khan", "Sara Ahmed", "Bilal Raza", "Hina Malik", "Usman Tariq",
              "Lahore", "Peshawar", "Karachi", "Islamabad", "Google", "Microsoft",
              "Systems Limited", "ABC Pvt Ltd", "Daraz", "FAST University",
              "COMSATS University", "Peshawar University", "Zain Abbas"]


@lru_cache(maxsize=1)
def known_forms():
    """Every skill name and spelling in skills_database.json (lowercase)."""
    with open(DATABASE_PATH, "r", encoding="utf-8") as file:
        db = json.load(file)
    forms = set()
    for section in ("technical_skills", "soft_skills"):
        for name, aliases in db[section].items():
            forms.add(name.lower())
            forms.update(alias.lower() for alias in aliases)
    return forms


@lru_cache(maxsize=1)
def _skill_regex():
    ordered = sorted(known_forms(), key=len, reverse=True)
    return re.compile(r"(?<!\w)(?:" + "|".join(re.escape(f) for f in ordered) + r")(?!\w)")


def mentions_skill(text):
    """True if the text contains any skill from the database."""
    return _skill_regex().search(text.lower()) is not None


@lru_cache(maxsize=1)
def clean_not_skills():
    """NOT_SKILLS without anything that is a real skill in the database."""
    return [word for word in NOT_SKILLS if word.lower() not in known_forms()]


@lru_cache(maxsize=1)
def clean_negative_sentences():
    """Negative sentences that really contain no skill (so training never contradicts itself)."""
    return [text for text in NEGATIVE_SENTENCES if not mentions_skill(text)]


def load_entries(include_seen=True, include_unseen=False):
    """Return a list of (surface_forms, label) for the chosen skills."""
    entries = []
    if include_seen:
        with open(DATABASE_PATH, "r", encoding="utf-8") as file:
            db = json.load(file)
        for section, label in [("technical_skills", "TECH"), ("soft_skills", "SOFT")]:
            for name, aliases in db[section].items():
                entries.append(([name] + aliases, label))
        # Extra skills are added only if the database does not already have them
        entries += [([s], "TECH") for s in EXTRA_TECH if s.lower() not in known_forms()]
        entries += [([s], "SOFT") for s in EXTRA_SOFT if s.lower() not in known_forms()]
    if include_unseen:
        # Unseen skills must really be unseen: skip any that the database has
        entries += [([s], "TECH") for s in UNSEEN_TECH if s.lower() not in known_forms()]
        entries += [([s], "SOFT") for s in UNSEEN_SOFT if s.lower() not in known_forms()]
    return entries


def fill_template(template, chosen):
    """Put the chosen skills into the template and record their positions."""
    while "{D}" in template:  # each {D} gets its own random duration
        template = template.replace("{D}", random.choice(DURATIONS), 1)
    parts = template.split("{}")
    text, entities = "", []
    for index, part in enumerate(parts):
        text += part
        if index < len(parts) - 1:
            surface, label = chosen[index]
            start = len(text)
            text += surface
            entities.append((start, len(text), label))
    return text, entities


# Job titles, places and numbers appear in every resume but are NOT skills.
NEG_TITLES = ["Civil Engineer", "Mechanical Engineer", "Electrical Engineer",
              "Software Developer", "Dental Surgeon", "Staff Nurse", "Accountant",
              "Store Manager", "Site Engineer", "Lab Technician", "Doctor", "Teacher",
              "Cashier", "Pharmacist", "Technician", "Supervisor", "Manager"]
NEG_PLACES = ["a grocery store", "a hospital", "a clinic", "a factory",
              "a construction site", "a bank", "a pharmacy", "a workshop", "a restaurant"]
# Groups of people. They follow "supervised 12 ..." and are NOT skills.
NEG_PEOPLE = ["dental assistants", "nurses", "students", "colleagues", "staff members",
              "workers", "employees", "customers", "patients", "clients", "volunteers",
              "interns", "technicians", "teachers", "team members", "sales staff",
              "junior engineers", "cleaners", "cashiers", "apprentices"]
NEG_TEMPLATES = [
    "Trained {N} {R} at {P}.", "Taught {N} {R} every week.", "Responsible for {N} {R}.",
    "Worked closely with {R} and {R}.", "Supervised {N} {R}.", "Mentored {N} {R}.",
    "Handled complaints from {R}.", "Served {N} {R} daily at {P}.",
    "{T} with {N} years of experience.", "{T}, {N}+ years of experience",
    "Worked as a {T} at {P}.", "Currently working at {P} as {T}.",
    "Supervised {N} workers at {P}.", "Managed {N} employees at {P}.",
    "Skills:", "Skills", "Key Skills:", "Strengths:", "Experience: {N} years",
    "Responsible for supervising {N} staff members.", "{T}",
    "Worked at {P} for {N} years.", "Career objective", "Professional Summary",
]


def make_negative():
    """A sentence with no skills (or only the leadership phrase "Led a team")."""
    roll = random.random()
    if roll < 0.08:
        text = f"Led a team of {random.randint(2, 30)} {random.choice(NEG_PEOPLE)}."
        return text, [(0, len("Led a team"), "SOFT")]
    if roll < 0.35:
        return random.choice(clean_negative_sentences()), []
    if roll < 0.7:
        for _ in range(10):  # retry until the sentence really holds no skill
            text = random.choice(NEG_TEMPLATES).format(
                T=random.choice(NEG_TITLES), P=random.choice(NEG_PLACES),
                N=random.randint(2, 40), R=random.choice(NEG_PEOPLE))
            if not mentions_skill(text):
                return text, []
    template = random.choice(NEGATIVE_TEMPLATES)
    words = [random.choice(NAME_WORDS) for _ in range(template.count("{}"))]
    return template.format(*words), []


def join_skills(skills):
    """Write a list of skills in a random style: 'A, B and C' / 'A | B' / ..."""
    style = random.choice(["comma_and", "commas", "bar", "semicolon", "and"])
    if len(skills) == 1:
        return skills[0]
    if style == "comma_and":
        return ", ".join(skills[:-1]) + " and " + skills[-1]
    if style == "commas":
        return ", ".join(skills)
    if style == "bar":
        return " | ".join(skills)
    if style == "semicolon":
        return "; ".join(skills)
    return " and ".join(skills)


def make_phrase_example(prefixes, suffixes, pool):
    """prefix + 1-4 skills + suffix, with the skill positions recorded."""
    count = random.randint(1, min(4, len(pool)))
    picked = random.sample(pool, count)
    chosen = [(random.choice(forms), label) for forms, label in picked]
    prefix, suffix = random.choice(prefixes), random.choice(suffixes)
    # Build the sentence with "{}" slots, then fill like any template.
    slots = join_skills(["{}"] * count)
    return fill_template(f"{prefix} {slots}{suffix}", chosen)


def make_not_skill_example(prefixes, suffixes):
    """Same sentence shape, but the thing mentioned is NOT a skill."""
    count = random.randint(1, 2)
    things = random.sample(clean_not_skills(), count)
    prefix, suffix = random.choice(prefixes), random.choice(suffixes)
    return f"{prefix} {join_skills(things)}{suffix}", []


def make_examples(templates, entries, count, dev=False, negative_share=0.12):
    """Generate `count` labeled sentences from templates and phrase blocks."""
    tech = [e for e in entries if e[1] == "TECH"]
    soft = [e for e in entries if e[1] == "SOFT"]
    pools = {"tech": tech, "soft": soft, "mixed": entries}
    if dev:
        tech_pre, soft_pre = DEV_TECH_PREFIXES, DEV_SOFT_PREFIXES
        tech_suf, soft_suf = DEV_TECH_SUFFIXES, DEV_SOFT_SUFFIXES
    else:
        tech_pre, soft_pre = TECH_PREFIXES, SOFT_PREFIXES
        tech_suf, soft_suf = TECH_SUFFIXES, SOFT_SUFFIXES

    data = []
    for _ in range(count):
        roll = random.random()
        if roll < negative_share:
            data.append(make_negative())
        elif roll < negative_share + 0.10:
            if random.random() < 0.5:
                data.append(make_not_skill_example(tech_pre, tech_suf))
            else:
                data.append(make_not_skill_example(soft_pre, soft_suf))
        elif roll < 0.22:
            dur_templates = DEV_DURATION_TEMPLATES if dev else DURATION_TEMPLATES
            template, kind = random.choice(dur_templates)
            picked = random.sample(pools[kind], template.count("{}"))
            chosen = [(random.choice(forms), label) for forms, label in picked]
            data.append(fill_template(template, chosen))
        elif roll < 0.55:
            data.append(make_phrase_example(tech_pre, tech_suf, tech))
        elif roll < 0.75:
            data.append(make_phrase_example(soft_pre, soft_suf, soft))
        else:
            template, kind = random.choice(templates)
            picked = random.sample(pools[kind], template.count("{}"))
            chosen = [(random.choice(forms), label) for forms, label in picked]
            data.append(fill_template(template, chosen))
    return data


def make_documents(examples, count):
    """
    Join 2-5 examples with new lines, like a real resume. The AI then also
    learns from text that has other lines before and after a skill.
    """
    documents = []
    for _ in range(count):
        parts = random.sample(examples, random.randint(2, 5))
        text, entities = "", []
        for part_text, part_entities in parts:
            offset = len(text)
            text += part_text + "\n"
            entities += [(s + offset, e + offset, label) for s, e, label in part_entities]
        documents.append((text.strip("\n"), entities))
    return documents


def build_datasets(train_size=16000, dev_size=500, seed=42):
    """Return (train, dev_known_skills, dev_new_skills)."""
    random.seed(seed)
    train = make_examples(TRAIN_TEMPLATES, load_entries(), train_size)
    train += make_documents(train, train_size // 4)
    dev_known = make_examples(DEV_TEMPLATES, load_entries(), dev_size, dev=True)
    dev_new = make_examples(DEV_TEMPLATES,
                            load_entries(include_seen=False, include_unseen=True),
                            dev_size, dev=True)
    return train, dev_known, dev_new


if __name__ == "__main__":
    train, dev_known, dev_new = build_datasets()
    print(len(train), "training sentences. Examples:")
    for text, entities in train[:5]:
        print(repr(text), [(text[s:e], label) for s, e, label in entities])
