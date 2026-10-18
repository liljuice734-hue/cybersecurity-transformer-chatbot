"""Small, deterministic decomposition for questions with complementary parts."""
import re


def question_facets(question):
    pieces = [p.strip(" ,;?.") for p in re.split(r"\b(?:and|versus|vs\.?|whereas)\b|;", question, flags=re.I)]
    pieces = [p for p in pieces if re.search(r"[A-Za-z]{3}", p)]
    return pieces[:3] if len(pieces) > 1 else []
