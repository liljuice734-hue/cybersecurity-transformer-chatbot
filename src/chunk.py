import re
import unicodedata


def clean_text(text):
    """Keep case, punctuation and technical symbols; normalize layout whitespace."""
    text = unicodedata.normalize("NFC", text).replace("\x00", "")
    return re.sub(r"\s+", " ", text).strip()


def chunk_page(page, tokenizer, size=180, overlap=30):
    """Token-aware, page-local windows. Never silently truncate embedding input."""
    if not 0 <= overlap < size:
        raise ValueError("Require 0 <= overlap < size")
    text = clean_text(page["text"])
    encoded = tokenizer(text, add_special_tokens=False, return_offsets_mapping=True, verbose=False)
    offsets = encoded["offset_mapping"]
    result = []
    for start in range(0, len(offsets), size - overlap):
        end = min(start + size, len(offsets))
        passage = dict(page)
        passage["text"] = text[offsets[start][0]:offsets[end - 1][1]]
        passage["chunk_id"] = f'{page["book_id"]}_P{page["page"]}_C{len(result)+1:02d}'
        result.append(passage)
        if end == len(offsets):
            break
    return result
