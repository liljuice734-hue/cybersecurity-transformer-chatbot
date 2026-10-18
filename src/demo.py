"""Generate an original, reusable fixture PDF. It is not an approved textbook."""
import fitz
from .config import ROOT, write_json, load_settings
import yaml

TEXTS = [
    "Multi-factor authentication combines evidence from different factor categories, such as a password and a hardware security key. Two passwords alone do not constitute multi-factor authentication.",
    "A cryptographic hash maps an input to a fixed-length digest. Encryption transforms plaintext into ciphertext using a key and is designed to be reversible with the appropriate key. Hashing is not encryption.",
    "The principle of least privilege gives each user or process only the permissions needed for its task. Reducing unnecessary privileges limits the damage from a compromised account.",
    "A tested backup supports recovery after data loss. Keeping an offline backup can reduce exposure to ransomware. A backup is useful only when the organisation can restore the required data.",
    "Phishing uses deceptive messages to persuade a person to reveal information or perform an unsafe action. Verify unexpected requests through a trusted independent channel before sharing sensitive information."
]


def main():
    folder = ROOT / "data/demo"
    folder.mkdir(parents=True, exist_ok=True)
    with fitz.open() as doc:
        for i, text in enumerate(TEXTS, 1):
            page = doc.new_page()
            page.insert_textbox(fitz.Rect(50, 50, 545, 700),
                                f"Cybersecurity Demo Notes - page {i}\n\n{text}", fontsize=12)
        doc.set_metadata({"title": "Cybersecurity Demo Notes", "author": "Project sample generator"})
        doc.save(folder / "sample.pdf")
    write_json(folder / "manifest.json", [{"book_id": "DEMO_001", "title": "Cybersecurity Demo Notes",
        "author": "Project sample generator", "edition": "Original demo, 2026", "path": "sample.pdf",
        "approved": False, "permission_basis": "Original generated fixture; CC0 dedication. Local demo only; not coordinator approval."}])
    cfg = load_settings()
    cfg.update(manifest="data/demo/manifest.json", index_dir="data/processed/demo-index", minimum_books=1,
               group_id="DEMO_ONLY", library={"auto_sync": False})
    (ROOT / "config/demo.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
    questions = [
        {"id": "DEMO_Q1", "category": "factual", "question": "What does multi-factor authentication combine?", "page": 1},
        {"id": "DEMO_Q2", "category": "comparison", "question": "What is the difference between hashing and encryption?", "page": 2},
        {"id": "DEMO_Q3", "category": "reasoning", "question": "Why should unnecessary privileges be reduced?", "page": 3},
        {"id": "DEMO_Q4", "category": "technical", "question": "What kind of backup reduces exposure to ransomware?", "page": 4},
        {"id": "DEMO_Q5", "category": "unanswerable", "question": "What is the boiling point of liquid nitrogen?", "page": None}
    ]
    for q in questions:
        page = q.pop("page")
        q.update(reviewed=True, answerable=page is not None,
                 relevant_sources=[{"book_id": "DEMO_001", "page": page}] if page else [],
                 reference_answer=None, human_correct=None, reviewer_notes="Demo fixture only; review generated answers manually")
    write_json(folder / "questions.json", questions)
    from .ingest import load_manifest
    from .offline import build_offline
    build_offline(cfg, load_manifest(folder / "manifest.json", 1, require_approval=False))
    print("Created original CC0 demo PDF, isolated offline index and demo questions. This is not an approved textbook.")


if __name__ == "__main__":
    main()
