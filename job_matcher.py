"""
job_matcher.py
Compares the candidate's skills with the skills a job requires.
"""


def match_skills(candidate_skills, required_skills):
    """
    Both inputs are lists of skill names.
    Matching % = (matched required skills / total required skills) x 100
    """
    candidate = set(candidate_skills)
    required = set(required_skills)

    matched = sorted(candidate & required)   # in both
    missing = sorted(required - candidate)   # required but not on resume

    if len(required) == 0:
        percentage = 0.0  # avoid dividing by zero
    else:
        percentage = round(len(matched) / len(required) * 100, 1)

    return {"matched": matched, "missing": missing, "percentage": percentage}
