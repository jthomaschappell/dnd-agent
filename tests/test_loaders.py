from __future__ import annotations

from pathlib import Path

from langchain_core.documents import Document

from dnd_agent_rag.loaders import corpus_input_fingerprint, load_markdown_documents, section_for_start_index


def test_corpus_fingerprint_is_stable(tmp_path: Path) -> None:
    corpus = tmp_path / "corpus"
    (corpus / "srd").mkdir(parents=True)
    (corpus / "srd" / "note.md").write_text("# Hello\n\nbody\n", encoding="utf-8")
    a = corpus_input_fingerprint(corpus)
    b = corpus_input_fingerprint(corpus)
    assert a == b
    (corpus / "srd" / "note.md").write_text("# Hello\n\nbody2\n", encoding="utf-8")
    c = corpus_input_fingerprint(corpus)
    assert c != a


def test_section_for_start_index() -> None:
    spans = [(0, "Intro"), (10, "Details")]
    assert section_for_start_index(0, spans) == "Intro"
    assert section_for_start_index(9, spans) == "Intro"
    assert section_for_start_index(10, spans) == "Details"


def test_load_markdown_documents_sets_source_relative_to_project(tmp_path: Path) -> None:
    corpus = tmp_path / "corpus"
    (corpus / "srd").mkdir(parents=True)
    (corpus / "srd" / "x.md").write_text("# Title\n\nHello world.\n", encoding="utf-8")
    docs = load_markdown_documents(corpus, project_root=tmp_path)
    assert len(docs) == 1
    assert isinstance(docs[0], Document)
    assert docs[0].metadata["source"].replace("\\", "/") == "corpus/srd/x.md"
