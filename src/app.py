"""Run from project root: python -m streamlit run src/app.py"""
import sys
import json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import streamlit as st
from src.config import load_settings, cached_model_path, resolve, ROOT
from src.retrieve import Retriever
from src.generate import Assistant

st.set_page_config(page_title="Cybersecurity Knowledge Assistant", page_icon="\U0001F4DA", layout="centered")
st.title("Cybersecurity Knowledge Assistant")
st.caption("A Transformer-Based RAG Chatbot | Answers traced to your indexed books")


@st.cache_resource(max_entries=4)
def get_assistant(config_path, generation, engine, model_signature):
    cfg = load_settings(config_path)
    if engine != "Semantic search + explanations":
        from src.offline import OfflineRetriever, OfflineAssistant
        from src.library import semantic_ready
        if engine == "Explain & combine notes" and semantic_ready(cfg):
            retriever = Retriever(cfg)
            retriever.backend = "semantic"
        else:
            retriever = OfflineRetriever(cfg)
            retriever.backend = "keyword"
        if engine == "Source excerpts":
            return OfflineAssistant(retriever)
    else:
        from src.ingest import load_manifest
        from src.launch import needs_rebuild
        books = load_manifest(resolve(cfg["manifest"]), cfg["minimum_books"], require_approval=cfg.get("mode") != "development")
        if needs_rebuild(cfg, books):
            raise ValueError("The semantic index is missing or out of date. Run Download Transformer Models.cmd, or use Explain & combine notes with the automatically synced local index.")
        retriever = Retriever(cfg)
        retriever.backend = "semantic"
    class SharedGenerator:
        def answer(self, question, passages, stored):
            return get_generator(model_signature).answer(question, passages, stored)
    return Assistant(retriever, SharedGenerator())


@st.cache_resource(max_entries=1)
def get_generator(model_signature):
    from src.synthesis import SynthesisGenerator
    return SynthesisGenerator(json.loads(model_signature))


def show_message(message, preview):
    with st.chat_message(message["role"]):
        st.write(message["text"])
        if message.get("sources"):
            if message.get("style") in {"Explain & combine notes", "Semantic search + explanations"}:
                works = {message["evidence"][source["chunk_id"]].get("work_id", source["book_id"]) for source in message["sources"]}
                if len(works) > 1:
                    st.caption(f"Uses notes from {len(works)} distinct books.")
            with st.expander("Source citations"):
                for number, source in enumerate(message["sources"], 1):
                    p = message["evidence"][source["chunk_id"]]
                    st.write(f'[{number}] {p["title"]} | {p["author"]} | {p["edition"]}')
                    st.caption(f'Physical PDF page {p["page"]} | {p["chunk_id"]}')
                    if p.get("source_file"):
                        st.caption(f'File: {p["source_file"]} (page numbers are local to this PDF)')
                    st.write(p["text"])
        if preview and message.get("retrieved"):
            with st.expander("Retrieved passage preview"):
                for p in message["retrieved"]:
                    st.caption(f'{p["book_id"]} · PDF page {p["page"]} · {p.get("score_kind", "cosine")} {p["score"]:.3f}')
                    st.write(p["text"])


with st.sidebar:
    st.header("Library & models")
    config_path = st.text_input("Settings file", "config/settings.yaml")
    engine = st.radio("Answer style", ["Explain & combine notes", "Source excerpts", "Semantic search + explanations"])
    preview = st.checkbox("Show retrieved passages")
    if st.button("Reset conversation"):
        st.session_state.messages = []


def sync_current_library(cfg, force=False):
    if cfg.get("library", {}).get("auto_sync", False):
        from src.library import sync_library
        return sync_library(cfg, force)
    return False


@st.fragment(run_every="20s")
def library_watch(config_path):
    cfg = load_settings(config_path)
    if not cfg.get("library", {}).get("auto_sync", False):
        return
    try:
        if sync_current_library(cfg):
            st.rerun(scope="app")
        from src.library import ensure_semantic_index
        semantic_status = ensure_semantic_index(cfg)
        if semantic_status:
            st.caption(semantic_status)
        pointer = resolve(cfg["index_dir"]) / "CURRENT"
        version = pointer.read_text() if pointer.exists() else "missing"
        previous = st.session_state.get("semantic_version", version)
        st.session_state.semantic_version = version
        if version != previous:
            st.rerun(scope="app")
        st.caption("Watching data/books for new or changed PDFs - checks every 20 seconds")
        model = cfg["generation"]
        ready = bool(cached_model_path(model))
        if ready and not st.session_state.get("explanation_ready", False):
            st.session_state.explanation_ready = True
            st.rerun(scope="app")
        if not ready:
            st.session_state.explanation_ready = False
            parts = ROOT / ".model-cache/resumable" / model["model"].replace("/", "--") / model["revision"]
            amount = sum(p.stat().st_size for p in parts.glob("*.part")) if parts.exists() else 0
            if amount:
                st.caption(f"Explanation model download: {amount / 1_000_000:.1f} MB cached so far")
    except Exception as exc:
        st.warning(f"Library refresh pending: {exc}. Existing indexed notes remain available.")

try:
    from src.config import resolve
    cfg = load_settings(config_path)
    try:
        with st.spinner("Checking the book folder…"):
            sync_current_library(cfg)
    except Exception as sync_error:
        st.warning(f"Could not refresh the library: {sync_error}. Showing the last successful index.")
    pointer = resolve(cfg["index_dir"]) / "CURRENT"
    generation = pointer.read_text() if pointer.exists() else "missing"
    if engine != "Semantic search + explanations":
        from src.offline import offline_path
        database = offline_path(cfg)
        generation = str(generation) + ":" + (str(database.stat().st_mtime_ns) if database.exists() else "missing")
    from src.offline import offline_path
    live_database = offline_path(cfg)
    live_stamp = live_database.stat().st_mtime_ns if live_database.exists() else 0
    generation = str(generation) + ":" + str(live_stamp) + ":" + str(resolve(config_path).stat().st_mtime_ns)
    assistant = get_assistant(config_path, generation, engine, json.dumps(cfg["generation"], sort_keys=True))
    if engine == "Source excerpts":
        st.caption("Showing original textbook passages. Select Explain & combine notes for rewritten answers.")
    elif not cached_model_path(cfg["generation"]):
        st.info("The explanation model is being prepared. Run Enable Explanations.cmd to download/resume it. You can use Source excerpts in the meantime.")
    with st.sidebar:
        from src.library import distinct_books
        reports = assistant.retriever.metadata['books']
        st.write(f"Distinct books: {distinct_books(reports)}")
        st.caption(f"Indexed PDF files: {len(reports)} · chapters count as part of their parent book")
        st.write("Index: ready")
        if getattr(assistant.retriever, "backend", "keyword") == "semantic":
            st.caption(f'Retrieval: semantic | {cfg["embedding"]["model"]}')
        else:
            st.caption("Retrieval: local keyword search")
        if engine != "Source excerpts":
            st.caption(f'Answer model: {cfg["generation"]["model"]}')
            st.caption("Model cached: ready for inference" if cached_model_path(cfg["generation"]) else "Model download required")
        if assistant.retriever.metadata["partial"]:
            st.warning("Some files need review and were not indexed")
            for issue in assistant.retriever.metadata.get("errors", []):
                st.caption(f'{issue["file"]}: {issue["error"]}')
        if cfg.get("mode") == "development":
            st.warning("Local testing mode. Book approval is pending; the assignment requires 15 approved books.")
        elif cfg["minimum_books"] < 15:
            st.warning("Small test corpus: this does not meet the 15-book requirement")
        if st.button("Refresh library now"):
            sync_current_library(cfg, force=True)
            st.rerun()
        library_watch(config_path)
except Exception as exc:
    st.error(f"Library unavailable: {exc}")
    if engine == "Semantic search + explanations":
        st.info("Run Download Transformer Models.cmd to prepare the models and FAISS index. Explain & combine notes can use the automatically synced keyword index with the same answer model.")
    else:
        st.info("Close this window and double-click Start Chatbot.cmd in the project folder. It prepares your local books and builds the index before opening the chat.")
    st.stop()

if "messages" not in st.session_state:
    st.session_state.messages = []
identity = (config_path, engine)
if st.session_state.get("library_identity") != identity:
    st.session_state.messages = []
    st.session_state.library_identity = identity
for message in st.session_state.messages:
    show_message(message, preview)
question = st.chat_input("Ask a question about cybersecurity", max_chars=cfg["retrieval"]["max_question_chars"])
if question:
    user = {"role": "user", "text": question}
    st.session_state.messages.append(user)
    show_message(user, preview)
    try:
        with st.spinner("Retrieving and verifying evidence…"):
            response, passages = assistant.ask(question)
        message = {"role": "assistant", "text": response["answer"], "sources": response["sources"], "style": engine,
                   "retrieved": passages, "evidence": {s["chunk_id"]: assistant.stored[s["chunk_id"]] for s in response["sources"]}}
        st.session_state.messages.append(message)
        show_message(message, preview)
    except Exception as exc:
        st.error(f"Could not answer: {exc}. Check model downloads, memory and configuration.")
