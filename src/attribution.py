"""Conservative note attribution when a small model omits source tags."""
import math
import re
import unicodedata
from .offline import keywords, word_forms, STOPWORDS
from .citations import verify_explanation, refusal

FILLER = set("involves involve through specific necessary process person entity entities whereas while ensures ensure each such using used provided notes textbook explanation answer".split())
ALIASES = {
    "check": "verify", "checks": "verify", "checking": "verify", "verify": "verify", "verifies": "verify",
    "verified": "verify", "verifying": "verify", "confirm": "verify", "confirms": "verify", "confirmed": "verify",
    "confirming": "verify", "permissions": "permission", "rights": "permission", "identities": "identity"
}


def concepts(text):
    words = re.findall(r"\b[a-z][a-z-]*\b", unicodedata.normalize("NFKC", text).lower())
    result = set()
    for word in words:
        if word in STOPWORDS or word in FILLER or len(word) < 3:
            continue
        word = ALIASES.get(word, word)
        forms = word_forms(word)
        word = forms[0]
        if len(forms) == 1 and word.endswith("s") and len(word) > 4:
            word = word[:-1]
        result.add(word)
    return result


def attribute_explanation(draft, notes, stored):
    """Source IDs must resolve to supplied notes; this is not entailment proof.

    A model-supplied tag is never replaced by a fabricated source. When tags
    are omitted entirely, matching is limited to the actual supplied notes.
    Numeric support and passage provenance are still checked by the validator.
    """
    if not isinstance(draft, str):
        return refusal()
    if "[S" in draft or draft.lstrip().startswith(("{", "```")) or draft.strip() == "INSUFFICIENT_EVIDENCE":
        return verify_explanation(draft, notes, stored)
    note_terms = [concepts(note["text"]) for note in notes]
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", draft) if p.strip()]
    tagged = []
    for paragraph in paragraphs:
        required = concepts(paragraph)
        if len(required) < 3:
            return refusal("I could not trace this explanation confidently to the retrieved notes. Try a more specific question or inspect Source excerpts.")
        weights = {term: 1 + math.log((len(notes) + 1) / (1 + sum(term in terms for terms in note_terms))) for term in required}
        total = sum(weights.values())
        covered, selected = set(), []
        for _ in range(min(3, len(notes))):
            gains = [sum(weights[t] for t in (required & terms) - covered) if i not in selected else 0
                     for i, terms in enumerate(note_terms)]
            best = max(range(len(gains)), key=lambda i: gains[i]) if gains else None
            if best is None or gains[best] <= 0 or (selected and gains[best] / total < 0.15):
                break
            selected.append(best)
            covered |= required & note_terms[best]
            if sum(weights[t] for t in covered) / total >= 0.80:
                break
        coverage = sum(weights[t] for t in covered) / total
        if len(covered) < 3 or coverage < 0.65:
            return refusal("I could not trace this explanation confidently to the retrieved notes. Try a more specific question or inspect Source excerpts.")
        tagged.append(paragraph + " " + "".join(f'[{notes[i]["label"]}]' for i in selected))
    return verify_explanation("\n\n".join(tagged), notes, stored)


def semantic_attribution(draft, notes, stored, embedder, min_similarity=0.50):
    """Attribute a short revised answer by semantic relatedness, not entailment.

    Only two-sentence grounded revisions are eligible. Original text, metadata
    and literal numeric support still pass the same provenance validator.
    """
    failure = lambda: refusal("I could not verify a sufficiently supported explanation. Try a more specific question or inspect Source excerpts.")
    if not isinstance(draft, str) or "[S" in draft or draft.lstrip().startswith(("{", "```")):
        return verify_explanation(draft, notes, stored)
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", draft.strip()) if s.strip()]
    if not 1 <= len(sentences) <= 2 or not notes:
        return failure()
    try:
        vectors = embedder.encode(sentences + [n["text"] for n in notes])
    except ValueError:
        return failure()  # No hidden embedding truncation.
    evidence = vectors[len(sentences):]
    tagged = []
    for i, sentence in enumerate(sentences):
        scores = evidence @ vectors[i]
        best = int(scores.argmax())
        if float(scores[best]) < min_similarity:
            return failure()
        tagged.append(sentence + f' [{notes[best]["label"]}]')
    return verify_explanation("\n\n".join(tagged), notes, stored)


def attach_checked_sources(draft, choice, notes, stored):
    """Validate a separate source-selection pass without trusting bibliography text."""
    failure = lambda: refusal("I could not verify a sufficiently supported explanation. Try a more specific question or inspect Source excerpts.")
    if not isinstance(choice, str) or "NONE" in choice.upper():
        return failure()
    labels = list(dict.fromkeys(re.findall(r"\bS\d+\b", choice.upper())))
    known = {n["label"] for n in notes}
    if not labels or any(label not in known for label in labels):
        return failure()
    extra = re.sub(r"\bS\d+\b|\bsources?\b|\bcitations?\b|\bnotes?\b|\band\b", "", choice, flags=re.I)
    if extra.strip(" \t\r\n,:;[].{}*`\"'"):
        return failure()
    return verify_explanation(draft.strip() + " " + "".join(f"[{label}]" for label in labels), notes, stored)
