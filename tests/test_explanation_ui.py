from pathlib import Path
import streamlit as st
from streamlit.testing.v1 import AppTest
from src.citations import verify_synthesis


def test_paraphrased_multi_book_answer_and_numbered_sources(monkeypatch):
    """Synthetic model output tests presentation and provenance, not LLM quality."""
    st.cache_resource.clear()
    monkeypatch.setattr("src.library.sync_library", lambda *args, **kwargs: False)
    monkeypatch.setattr("src.library.semantic_ready", lambda *args, **kwargs: False)
    monkeypatch.setattr("src.library.ensure_semantic_index", lambda *args, **kwargs: "")
    passages = [
        dict(book_id="AUTH", work_id="WORK_A", page=3, chunk_id="AUTH_P3", title="Identity fixture",
             author="Fixture author A", edition="1", source_file="identity-fixture.pdf",
             text="Authentication verifies the identity of a user before access is granted.", score=1.0),
        dict(book_id="ACCESS", work_id="WORK_B", page=9, chunk_id="ACCESS_P9", title="Access fixture",
             author="Fixture author B", edition="1", source_file="access-fixture.pdf",
             text="Authorization determines which resources an authenticated user is allowed to access.", score=1.0)]

    class FixtureRetriever:
        def __init__(self, cfg):
            self.cfg = cfg
            self.passages = passages
            self.metadata = {"books": [{"book_id": "AUTH", "work_id": "WORK_A"}, {"book_id": "ACCESS", "work_id": "WORK_B"}], "partial": False}

        def retrieve(self, question, top_k):
            return passages

    class FixtureGenerator:
        def __init__(self, settings):
            pass

        def answer(self, question, selected, stored):
            notes = [dict(p, label=f"S{i}") for i, p in enumerate(selected, 1)]
            draft = {"claims": [
                {"text": "Authentication checks who you are.", "citations": [{"id": "S1", "quote": "Authentication verifies the identity of a user"}]},
                {"text": "Authorization decides what you can access.", "citations": [{"id": "S2", "quote": "Authorization determines which resources an authenticated user is allowed to access."}]}]}
            return verify_synthesis(draft, notes, stored)

    monkeypatch.setattr("src.offline.OfflineRetriever", FixtureRetriever)
    monkeypatch.setattr("src.synthesis.SynthesisGenerator", FixtureGenerator)
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "src/app.py")).run(timeout=30)
    assert not app.exception and not app.error
    app.chat_input[0].set_value("How do authentication and authorization differ?").run(timeout=30)
    assert not app.exception
    answer = app.chat_message[1]
    assert "Authentication checks who you are. [1]" in answer.markdown[0].value
    assert "Authorization decides what you can access. [2]" in answer.markdown[0].value
    assert any("2 distinct books" in caption.value for caption in answer.caption)
    panel = answer.expander[0]
    assert any("[1] Identity fixture" in text.value for text in panel.markdown)
    assert any("[2] Access fixture" in text.value for text in panel.markdown)
    assert any("Physical PDF page 9" in caption.value for caption in panel.caption)
    st.cache_resource.clear()
