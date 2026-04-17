from __future__ import annotations

import hashlib
import re
from pathlib import Path

from langchain_core.documents import Document

from dnd_agent_rag.paths import repo_root as default_repo_root

_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.MULTILINE)


def corpus_markdown_files(corpus_root: Path) -> list[Path]:
    roots = [corpus_root / "srd", corpus_root / "house-rules", corpus_root / "architecture"]
    files: list[Path] = []
    for root in roots:
        if not root.is_dir():
            continue
        for p in sorted(root.rglob("*.md")):
            if p.is_file():
                files.append(p)
    return files


def _heading_spans(text: str) -> list[tuple[int, str]]:
    spans: list[tuple[int, str]] = []
    for m in _HEADING.finditer(text):
        spans.append((m.start(), m.group(2).strip()))
    spans.sort(key=lambda x: x[0])
    return spans


def section_for_start_index(start_index: int, spans: list[tuple[int, str]]) -> str:
    current = ""
    for offset, title in spans:
        if offset > start_index:
            break
        current = title
    return current or "(document)"


def _source_metadata(root: Path, file_path: Path) -> str:
    return str(file_path.resolve().relative_to(root.resolve()))


def load_markdown_documents(corpus_root: Path, *, project_root: Path | None = None) -> list[Document]:
    root = project_root or default_repo_root()
    docs: list[Document] = []
    for path in corpus_markdown_files(corpus_root):
        text = path.read_text(encoding="utf-8", errors="replace")
        spans = _heading_spans(text)
        source = _source_metadata(root, path)
        docs.append(
            Document(
                page_content=text,
                metadata={
                    "source": source,
                    "path": str(path),
                    "corpus_file_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                    "_heading_spans": spans,
                },
            )
        )
    return docs


def chunk_documents(
    documents: list[Document],
    chunk_size: int,
    chunk_overlap: int,
) -> list[Document]:
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        add_start_index=True,
    )
    out: list[Document] = []
    for doc in documents:
        spans: list[tuple[int, str]] = doc.metadata.get("_heading_spans", [])  # type: ignore[assignment]
        splits = splitter.split_documents([doc])
        for chunk_index, ch in enumerate(splits):
            meta = dict(ch.metadata)
            start = int(meta.get("start_index", 0))
            meta["section"] = section_for_start_index(start, spans)
            meta["chunk_index"] = chunk_index
            meta.pop("_heading_spans", None)
            out.append(Document(page_content=ch.page_content, metadata=meta))
    return out


def corpus_input_fingerprint(corpus_root: Path) -> str:
    """Deterministic hash over sorted corpus markdown paths + contents."""
    h = hashlib.sha256()
    for path in corpus_markdown_files(corpus_root):
        rel = path.as_posix().encode("utf-8")
        h.update(rel)
        h.update(b"\0")
        h.update(path.read_bytes())
        h.update(b"\n")
    return h.hexdigest()
