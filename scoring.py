"""
scoring.py
Calculates the Resume Score (0-100) from the skills the AI found.

The score only measures SKILLS found in the text. It does not judge
layout, grammar or experience, and the screen says so.

With a job description:     technical 35 + soft 20 + job match 45 = 100
Without a job description:  technical 60 + soft 40               = 100
"""

TECH_TARGET = 8   # this many technical skills earns the full technical points
SOFT_TARGET = 5   # this many soft skills earns the full soft points


def get_grade(score):
    """Return (label, color) for a score."""
    if score >= 80:
        return "Excellent", "#12B886"
    if score >= 60:
        return "Good", "#4C6EF5"
    if score >= 40:
        return "Fair", "#F59F00"
    return "Needs work", "#F03E3E"


def calculate_resume_score(technical, soft, match_percentage=None):
    """
    technical, soft: lists of skills found in the resume.
    match_percentage: 0-100 from job matching, or None if no job was given.
    """
    if match_percentage is None:
        tech_max, soft_max, match_max = 60, 40, 0
    else:
        tech_max, soft_max, match_max = 35, 20, 45

    tech_points = min(len(technical), TECH_TARGET) / TECH_TARGET * tech_max
    soft_points = min(len(soft), SOFT_TARGET) / SOFT_TARGET * soft_max
    match_points = 0.0
    if match_percentage is not None:
        match_points = max(0.0, min(match_percentage, 100.0)) / 100 * match_max

    score = int(round(tech_points + soft_points + match_points))
    label, color = get_grade(score)

    breakdown = [
        ("Technical skills", round(tech_points, 1), tech_max),
        ("Soft skills", round(soft_points, 1), soft_max),
    ]
    if match_percentage is not None:
        breakdown.append(("Job match", round(match_points, 1), match_max))

    return {"score": score, "label": label, "color": color, "breakdown": breakdown}
