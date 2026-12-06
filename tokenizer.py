"""
tokenizer.py
Splits text into tokens (words and symbols) and describes how each token looks.
Written by hand with one regular expression: no NLP library is used.
"""

import re

# A token is either a word (letters/digits, optionally ending in + or #,
# so "C++" and "C#" stay whole) or a single symbol such as "," or "/".
TOKEN_PATTERN = re.compile(r"\w+(?:[+#]+)?|[^\s\w]")

# Number of shape features returned by token_features()
NUM_FEATURES = 6


def tokenize(text):
    """Return a list of (token_text, start_char, end_char)."""
    return [(m.group(), m.start(), m.end()) for m in TOKEN_PATTERN.finditer(text)]


def token_features(token):
    """
    Six simple 0/1 clues about how a token LOOKS.
    They help the AI guess new skill names it has never seen
    (skills are often capitalised words like "Kubernetes").
    """
    is_word = token[0].isalnum() or token[0] == "_"
    return [
        1.0 if token[0].isupper() and not token.isupper() else 0.0,  # Title case
        1.0 if len(token) > 1 and token.isupper() else 0.0,          # ALL CAPS
        1.0 if token.islower() else 0.0,                             # lowercase
        1.0 if any(ch.isdigit() for ch in token) else 0.0,           # has a digit
        1.0 if token.endswith(("+", "#")) and len(token) > 1 else 0.0,  # C++ / C#
        0.0 if is_word else 1.0,                                     # punctuation
    ]
