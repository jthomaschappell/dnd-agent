from __future__ import annotations

import argparse
import logging
from pathlib import Path

from dotenv import load_dotenv

from dnd_agent_rag.ingest import ingest_corpus
from dnd_agent_rag.paths import default_corpus_root, repo_root


def main(argv: list[str] | None = None) -> int:
    load_dotenv(repo_root() / ".env")

    parser = argparse.ArgumentParser(prog="dnd_agent_rag")
    sub = parser.add_subparsers(dest="command", required=True)

    p_rebuild = sub.add_parser("rebuild", help="Rebuild the Chroma index from corpus markdown.")
    p_rebuild.add_argument(
        "--corpus",
        type=Path,
        default=None,
        help="Corpus root directory (default: <repo>/corpus).",
    )
    p_rebuild.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
    )

    args = parser.parse_args(argv)
    logging.basicConfig(level=getattr(logging, str(args.log_level)))

    if args.command == "rebuild":
        corpus = args.corpus or default_corpus_root()
        ingest_corpus(corpus_root=corpus)
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
