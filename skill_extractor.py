"""
skill_extractor.py
Finds skills in text using the neural network trained by train_model.py.
"""

import json
import re
from pathlib import Path

from neural_model import TAGS, SkillNet, make_windows, tags_to_spans
from tokenizer import tokenize

DATABASE_PATH = Path(__file__).parent / "skills_database.json"
MODEL_DIR = Path(__file__).parent / "model"


class ModelNotFoundError(Exception):
    """Raised when train_model.py has not been run yet."""


def model_exists():
    return (MODEL_DIR / "weights.npz").exists() and (MODEL_DIR / "vocab.json").exists()


def load_model():
    """Load the trained network and its vocabulary. Returns (net, vocab)."""
    if not model_exists():
        raise ModelNotFoundError("The AI model has not been trained yet.")
    return SkillNet.load(MODEL_DIR)


def load_skills_database(path=DATABASE_PATH):
    """Load the skill names and spellings from the JSON file."""
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)  # json.load only parses data, it runs nothing


def build_alias_map(skills_db):
    """Map every spelling to its main name: "js" -> "JavaScript", "cpp" -> "C++"."""
    alias_map = {}
    for section in ("technical_skills", "soft_skills"):
        for name, aliases in skills_db[section].items():
            alias_map[name.lower()] = name
            for alias in aliases:
                alias_map[alias.lower()] = name
    return alias_map


MIN_NEW_SKILL_CONFIDENCE = 0.90  # a skill NOT in skills_database.json must be this certain


def find_skill_mentions(text, model, alias_map):
    """
    Run the neural network and return every skill mention with its position:
    [{"name": "Python", "kind": "TECH", "start": 10, "end": 16}, ...]
    """
    net, vocab = model
    tokens = tokenize(text)  # the text is only analysed, never executed
    if not tokens:
        return []

    ids, feats = make_windows([t[0] for t in tokens], vocab)
    probs, _ = net.forward(ids, feats)
    tags = [TAGS[i] for i in probs.argmax(axis=1)]
    confidence = probs.max(axis=1)

    mentions = []
    for first, last, kind in tags_to_spans(tags):
        # If the AI marked only the start of a known spelling ("Shop" of "Shop keeper",
        # "Led" of "led a team"), extend to the full dictionary spelling.
        for extra in range(1, 4):
            if last + extra >= len(tokens):
                break
            longer = text[tokens[first][1]:tokens[last + extra][2]]
            if re.sub(r"\s+", " ", longer).lower() in alias_map:
                last += extra
                break

        start, end = tokens[first][1], tokens[last][2]
        raw = re.sub(r"\s+", " ", text[start:end]).strip()
        # Remove punctuation stuck to the skill, e.g. "Cash Handling." -> "Cash Handling"
        trimmed = raw.lstrip(",;:!?)(").rstrip(".,;:!?)(")
        start += len(raw) - len(raw.lstrip(",;:!?)("))
        raw = trimmed
        if not raw:
            continue

        known = raw.lower() in alias_map
        if not known:
            # A skill the AI found by itself must be very sure, and not start with a number
            if raw[0].isdigit() or confidence[first:last + 1].mean() < MIN_NEW_SKILL_CONFIDENCE:
                continue
        name = alias_map.get(raw.lower(), raw if any(c.isupper() for c in raw) else raw.title())
        mentions.append({"name": name, "kind": kind, "start": start, "end": start + len(raw)})
    return mentions


def skills_from_mentions(mentions):
    """Turn mentions into {"technical": [...], "soft": [...]} with duplicates removed."""
    technical, soft = set(), set()
    for mention in mentions:
        (technical if mention["kind"] == "TECH" else soft).add(mention["name"])
    return {"technical": sorted(technical), "soft": sorted(soft)}


def extract_skills(text, model, alias_map):
    """Returns {"technical": [...], "soft": [...]} found in the text."""
    return skills_from_mentions(find_skill_mentions(text, model, alias_map))


def build_domain_map(skills_db):
    """Map each skill name to its field, e.g. "Patient Care" -> "Medical & Healthcare"."""
    domain_of = {}
    for domain, names in skills_db.get("domains", {}).items():
        for name in names:
            domain_of[name] = domain
    return domain_of


def detect_fields(skills, domain_of):
    """Count the candidate's skills per field. Returns [(field, count)] biggest first."""
    counts = {}
    for skill in skills:
        field = domain_of.get(skill)
        if field:
            counts[field] = counts.get(field, 0) + 1
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))
