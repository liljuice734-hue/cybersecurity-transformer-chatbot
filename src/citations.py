import re
import json


def normalize(text):
    return re.sub(r"\s+", " ", text).strip()


def refusal(reason=None):
    return {"answer": reason or "The indexed books do not provide sufficient verified evidence to answer this question.",
            "sources": [], "insufficient_evidence": True}


def verify_quote(answer, supplied, stored):
    """Only an exact span of an actually supplied, stored passage can be cited.

    This checks provenance, not whether the quote fully answers the question.
    """
    quote = normalize(answer).strip('"')
    if len(quote) < 15 or quote.lower() in {"insufficient evidence", "unanswerable"}:
        return refusal()
    for passage in supplied:
        original = stored.get(passage["chunk_id"])
        if (original and all(original[k] == passage[k] for k in ("book_id", "page", "text"))
                and quote in normalize(passage["text"])):
            return {"answer": quote, "sources": [{k: original[k] for k in ("book_id", "page", "chunk_id")}],
                    "insufficient_evidence": False}
    return refusal()


def valid_response(response, stored):
    if set(response) != {"answer", "sources", "insufficient_evidence"}:
        return False
    if not isinstance(response["answer"], str) or not response["answer"].strip():
        return False
    if type(response["insufficient_evidence"]) is not bool or not isinstance(response["sources"], list):
        return False
    if response["insufficient_evidence"]:
        return response["sources"] == []
    if not response["sources"]:
        return False
    for s in response["sources"]:
        if not isinstance(s, dict) or set(s) != {"book_id", "page", "chunk_id"}:
            return False
        if not isinstance(s["chunk_id"], str) or not isinstance(s["book_id"], str) or type(s["page"]) is not int:
            return False
        p = stored.get(s["chunk_id"])
        if not p or any(s[k] != p[k] for k in s):
            return False
    return True


def verify_synthesis(draft, supplied, stored):
    """Accept paraphrases only with traceable, verbatim evidence per claim.

    Citation/quotation provenance is verified mechanically. Semantic entailment
    of a paraphrase is still a model judgement and requires human evaluation.
    """
    if isinstance(draft, str):
        text = draft.strip()
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text).strip()
        try:
            draft = json.loads(text)
        except (ValueError, TypeError):
            return refusal("I found related notes, but could not verify a reliable explanation. Try a more specific question or select Source excerpts to inspect the evidence.")
    if not isinstance(draft, dict) or not isinstance(draft.get("claims"), list) or not 1 <= len(draft["claims"]) <= 5:
        return refusal("I found related notes, but could not verify a reliable explanation. Try a more specific question or select Source excerpts to inspect the evidence.")
    notes = {p["label"]: p for p in supplied}
    sources, numbers, paragraphs = [], {}, []
    for claim in draft["claims"]:
        if not isinstance(claim, dict) or not isinstance(claim.get("text"), str):
            return refusal("I found related notes, but could not verify a reliable explanation. Try a more specific question or select Source excerpts to inspect the evidence.")
        text = claim["text"].strip()
        refs = claim.get("citations")
        if not text or not isinstance(refs, list) or not refs or re.search(r"\[(?:S)?\d+\]", text):
            return refusal("I found related notes, but could not verify a reliable explanation. Try a more specific question or select Source excerpts to inspect the evidence.")
        quoted, markers = [], []
        for ref in refs:
            if not isinstance(ref, dict) or not isinstance(ref.get("id"), str) or not isinstance(ref.get("quote"), str):
                return refusal("I found related notes, but could not verify a reliable explanation. Try a more specific question or select Source excerpts to inspect the evidence.")
            note = notes.get(ref["id"])
            if not note:
                return refusal("I found related notes, but could not verify a reliable explanation. Try a more specific question or select Source excerpts to inspect the evidence.")
            original = stored.get(note["chunk_id"])
            quote = normalize(ref["quote"])
            if (not original or any(original[k] != note[k] for k in ("book_id", "page", "chunk_id"))
                    or normalize(note["text"]) not in normalize(original["text"])
                    or len(quote) < 20 or len(quote.split()) < 4
                    or quote not in normalize(note["text"])):
                return refusal("I found related notes, but could not verify a reliable explanation. Try a more specific question or select Source excerpts to inspect the evidence.")
            quoted.append(quote)
            chunk = note["chunk_id"]
            if chunk not in numbers:
                numbers[chunk] = len(sources) + 1
                sources.append({k: original[k] for k in ("book_id", "page", "chunk_id")})
            if numbers[chunk] not in markers:
                markers.append(numbers[chunk])
        # Reject invented numerical details, dates and percentages.
        if not set(re.findall(r"\b\d+(?:\.\d+)?\b", text)) <= set(re.findall(r"\b\d+(?:\.\d+)?\b", " ".join(quoted))):
            return refusal("I found related notes, but could not verify a reliable explanation. Try a more specific question or select Source excerpts to inspect the evidence.")
        paragraphs.append(text + " " + " ".join(f"[{n}]" for n in markers))
    return {"answer": "\n\n".join(paragraphs), "sources": sources, "insufficient_evidence": False}


def verify_explanation(draft, supplied, stored):
    """Validate source-tagged explanations against the supplied original notes.

    The application supplies the original evidence; the model only writes prose
    and source labels. This proves source provenance, not semantic entailment.
    """
    failure = lambda: refusal("I could not verify a reliable explanation from these notes. Try a more specific question or select Source excerpts to inspect the evidence.")
    if not isinstance(draft, str) or not draft.strip():
        return failure()
    draft = draft.strip()
    if draft.startswith("```"):
        draft = re.sub(r"^```(?:json|markdown)?\s*|\s*```$", "", draft).strip()
    if draft.startswith("{"):
        return verify_synthesis(draft, supplied, stored)
    if draft == "INSUFFICIENT_EVIDENCE":
        return failure()
    notes = {p["label"]: p for p in supplied}
    markers = list(re.finditer(r"\[(S\d+)\]", draft))
    if not markers or any(match.group(1) not in notes for match in markers):
        return failure()
    if any(not re.fullmatch(r"\[S\d+\]", value) for value in re.findall(r"\[S[^\]]*\]", draft)):
        return failure()
    groups, cursor = [], 0
    for marker in markers:
        text = draft[cursor:marker.start()].strip()
        if groups and not text.strip(".,;:- \t\r\n"):
            groups[-1]["labels"].append(marker.group(1))
        else:
            text = text.lstrip(".,; \t\r\n")
            text = re.sub(r"^\d+[.)]\s+", "", text)
            if not text:
                return failure()
            groups.append({"text": text, "labels": [marker.group(1)]})
        cursor = marker.end()
    if draft[cursor:].strip(".,; \t\r\n"):
        return failure()  # Every factual segment must end with a known source.
    sources, numbers, paragraphs = [], {}, []
    for group in groups:
        evidence, citations = [], []
        if re.search(r"\[\d+\]", group["text"]):
            return failure()
        for label in group["labels"]:
            note = notes[label]
            original = stored.get(note["chunk_id"])
            if (not original or any(original[k] != note[k] for k in ("book_id", "page", "chunk_id"))
                    or not normalize(note["text"])
                    or normalize(note["text"]) not in normalize(original["text"])):
                return failure()
            evidence.append(note["text"])
            chunk = note["chunk_id"]
            if chunk not in numbers:
                numbers[chunk] = len(sources) + 1
                sources.append({k: original[k] for k in ("book_id", "page", "chunk_id")})
            if numbers[chunk] not in citations:
                citations.append(numbers[chunk])
        if not set(re.findall(r"\b\d+(?:\.\d+)?\b", group["text"])) <= set(re.findall(r"\b\d+(?:\.\d+)?\b", " ".join(evidence))):
            return failure()
        paragraphs.append(group["text"] + " " + " ".join(f"[{number}]" for number in citations))
    return {"answer": "\n\n".join(paragraphs), "sources": sources, "insufficient_evidence": False}
