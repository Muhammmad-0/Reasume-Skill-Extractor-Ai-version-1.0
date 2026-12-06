"""
experience.py
Finds experience like "4 years" or "3 months" and links it to the nearest skill.
This part uses simple rules (regular expressions), not the neural network,
because numbers and units follow very regular patterns.

Examples it understands:
    "4 years of sales experience"       -> Sales: 48 months
    "Python (2 years)"                  -> Python: 24 months
    "worked 3 months in inventory"      -> Inventory Management: 3 months
    "5+ years of experience"            -> overall experience: 60 months
    "two years of welding"              -> Welding: 24 months
"""

import bisect
import re

WORD_NUMBERS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "a": 1, "an": 1,
}
NUMBER = r"\d+(?:\.\d+)?|" + "|".join(WORD_NUMBERS)
# number + optional "+" + unit, e.g. "4 years", "3+ yrs", "six months"
DURATION_PATTERN = re.compile(
    rf"(?<![\w.])({NUMBER})\s*\+?\s*(years?|yrs?|months?|mos?)\b", re.IGNORECASE
)
# "5 years of experience" with no skill named
OVERALL_PATTERN = re.compile(r"\bexperience\b", re.IGNORECASE)

# Words allowed between a duration and its skill: "4 years OF sales", "2 years OF EXPERIENCE IN welding"
AFTER_GAP = re.compile(
    r"^\s*(?:of|in|with|using|on)?\s*(?:(?:hands-on|practical|professional|work)\s+)?"
    r"(?:experience\s*(?:in|with|of|using|as)?\s*)?$", re.IGNORECASE)
# Characters allowed between a skill and its duration: "Python (2 years)", "Welding: 3 years"
BEFORE_GAP = re.compile(r"^\s*[\(\[\-:,]?\s*(?:for|since)?\s*$", re.IGNORECASE)

MAX_MONTHS = 50 * 12      # ignore silly values such as "300 years"
SEGMENT_BREAK = re.compile(r"\n|[.!?;](?=\s)")  # sentence / line boundaries


def to_months(number_text, unit_text):
    """Convert ('4', 'years') to 48."""
    word = number_text.lower()
    value = float(WORD_NUMBERS[word]) if word in WORD_NUMBERS else float(word)
    months = value * 12 if unit_text.lower().startswith("y") else value
    return int(round(months))


def format_months(months):
    """48 -> '4 years', 18 -> '1 yr 6 mos', 3 -> '3 months'."""
    if months is None:
        return "-"
    years, rest = divmod(int(months), 12)
    if years == 0:
        return f"{rest} month" + ("" if rest == 1 else "s")
    if rest == 0:
        return f"{years} year" + ("" if years == 1 else "s")
    return f"{years} yr {rest} mos"


def find_experience(text, mentions):
    """
    mentions: skill mentions from find_skill_mentions (with start/end positions).
    Returns:
      {"per_skill": {"Sales": 48, ...},   longest duration linked to each skill
       "overall": 60 or None}              longest "N years of experience" with no skill
    """
    boundaries = [m.start() for m in SEGMENT_BREAK.finditer(text)]

    def segment_of(position):
        return bisect.bisect_right(boundaries, position)

    per_skill, overall = {}, None
    for match in DURATION_PATTERN.finditer(text):
        months = to_months(match.group(1), match.group(2))
        if months <= 0 or months > MAX_MONTHS:
            continue

        # Look only at skills in the same sentence/line as the duration
        segment = segment_of(match.start())
        candidates = [m for m in mentions if segment_of(m["start"]) == segment]
        if candidates:
            # 1) Skill right AFTER the duration: "4 years of sales", "3 years Python"
            # 2) Skill right BEFORE it:           "Python (2 years)", "Welding - 3 years"
            # 3) Otherwise the nearest skill in the sentence
            bound = None
            for m in sorted(candidates, key=lambda m: m["start"]):
                if m["start"] >= match.end() and AFTER_GAP.match(text[match.end():m["start"]]):
                    bound = m
                    break
            if bound is None:
                for m in sorted(candidates, key=lambda m: -m["end"]):
                    if m["end"] <= match.start() and BEFORE_GAP.match(text[m["end"]:match.start()]):
                        bound = m
                        break

            def distance(m):
                if m["end"] <= match.start():
                    return match.start() - m["end"]
                if m["start"] >= match.end():
                    return m["start"] - match.end()
                return 0
            nearest = bound or min(candidates, key=distance)
            name = nearest["name"]
            per_skill[name] = max(per_skill.get(name, 0), months)
        else:
            # No skill in this sentence: count it only if it talks about experience
            window = text[max(0, match.start() - 40): match.end() + 40]
            if OVERALL_PATTERN.search(window):
                overall = max(overall or 0, months)

    return {"per_skill": per_skill, "overall": overall}


def career_level(overall_months, per_skill):
    """A simple label from the longest experience found."""
    longest = max([overall_months or 0] + list(per_skill.values()))
    if longest == 0:
        return None
    years = longest / 12
    if years < 1:
        return "Entry level"
    if years < 3:
        return "Junior"
    if years < 6:
        return "Mid level"
    return "Senior"


def compare_experience(candidate_skills, candidate_exp, required_exp):
    """
    Compare what the job asks with what the resume shows.
    Returns rows: {"skill", "required", "have", "status"} where status is
      "meets"   resume shows enough experience
      "short"   resume shows less experience than required
      "unknown" resume has the skill but states no duration
      "missing" resume does not have the skill at all
    """
    rows = []
    for skill, needed in sorted(required_exp["per_skill"].items()):
        have = candidate_exp["per_skill"].get(skill)
        if skill not in candidate_skills:
            status = "missing"
        elif have is None:
            status = "unknown"
        elif have >= needed:
            status = "meets"
        else:
            status = "short"
        rows.append({"skill": skill, "required": needed, "have": have, "status": status})

    # A general requirement such as "3 years of experience"
    needed_overall = required_exp["overall"]
    if needed_overall:
        have_all = max([candidate_exp["overall"] or 0] + list(candidate_exp["per_skill"].values())) or None
        if have_all is None:
            status = "unknown"
        else:
            status = "meets" if have_all >= needed_overall else "short"
        rows.append({"skill": "Overall experience", "required": needed_overall,
                     "have": have_all, "status": status})
    return rows
