from pathlib import Path
from streamlit.testing.v1 import AppTest


def test_missing_library_has_clear_message(monkeypatch):
    monkeypatch.setattr("src.library.sync_library", lambda *args, **kwargs: False)
    monkeypatch.setattr("src.library.semantic_ready", lambda *args, **kwargs: False)
    monkeypatch.setattr("src.library.ensure_semantic_index", lambda *args, **kwargs: "")
    import streamlit as st
    st.cache_resource.clear()
    def missing(cfg):
        raise FileNotFoundError("No index. Complete the manifest and build an index")
    monkeypatch.setattr("src.offline.OfflineRetriever", missing)
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "src/app.py"))
    app.run(timeout=30)
    assert not app.exception
    assert app.error
    assert "Library unavailable" in app.error[0].value


def test_chat_refusal_and_reset_with_fixture_library(monkeypatch):
    monkeypatch.setattr("src.library.sync_library", lambda *args, **kwargs: False)
    monkeypatch.setattr("src.library.semantic_ready", lambda *args, **kwargs: False)
    monkeypatch.setattr("src.library.ensure_semantic_index", lambda *args, **kwargs: "")
    import streamlit as st
    st.cache_resource.clear()
    class FixtureRetriever:
        def __init__(self, cfg):
            self.cfg = cfg
            self.metadata = {"books": [{"book_id": "FIXTURE"}], "partial": False}
            self.passages = []
        def retrieve(self, question, top_k):
            return []
    monkeypatch.setattr("src.offline.OfflineRetriever", FixtureRetriever)
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "src/app.py"))
    app.run(timeout=30)
    assert not app.exception
    assert not app.error
    app.chat_input[0].set_value("A question absent from the fixture library").run(timeout=30)
    assert not app.exception
    assert len(app.chat_message) == 2
    assert "sufficient verified evidence" in app.chat_message[1].markdown[0].value
    app.button[0].click().run()
    assert len(app.chat_message) == 0
    st.cache_resource.clear()
