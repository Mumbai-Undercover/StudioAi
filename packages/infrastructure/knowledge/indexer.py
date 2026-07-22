"""
Markdown and Code Document Knowledge Indexer with TF-IDF / BM25 Search.
"""

import math
import re
from pathlib import Path

from loguru import logger


class DocumentChunk:
    def __init__(self, filepath: str, chunk_index: int, content: str, score: float = 0.0) -> None:
        self.filepath = filepath
        self.chunk_index = chunk_index
        self.content = content
        self.score = score


class KnowledgeIndexer:
    """Scans repository documentation and code files, creating indexed and search-ranked document chunks."""

    def __init__(self, chunk_size: int = 1000) -> None:
        self.chunk_size = chunk_size
        self._indexed_chunks: list[DocumentChunk] = []

    def chunk_text(self, text: str, max_chars: int = 1000) -> list[str]:
        """Split text into manageable chunks based on double newlines."""
        paragraphs = text.split("\n\n")
        chunks: list[str] = []
        current_chunk: list[str] = []
        current_len = 0

        for p in paragraphs:
            if current_len + len(p) > max_chars and current_chunk:
                chunks.append("\n\n".join(current_chunk))
                current_chunk = [p]
                current_len = len(p)
            else:
                current_chunk.append(p)
                current_len += len(p)

        if current_chunk:
            chunks.append("\n\n".join(current_chunk))

        return chunks

    def index_directory(
        self,
        target_dir: Path | str,
        extensions: tuple[str, ...] = (".md", ".txt", ".py", ".yaml"),
    ) -> int:
        """Scan target directory and chunk files."""
        dir_path = Path(target_dir).resolve()
        if not dir_path.exists():
            logger.warning(f"KnowledgeIndexer target path does not exist: {dir_path}")
            return 0

        indexed_count = 0
        self._indexed_chunks.clear()

        for file_p in dir_path.rglob("*"):
            if (
                file_p.is_file()
                and file_p.suffix in extensions
                and not any(p.startswith(".") for p in file_p.parts)
            ):
                try:
                    text = file_p.read_text(encoding="utf-8", errors="ignore")
                    chunks = self.chunk_text(text, max_chars=self.chunk_size)
                    for idx, chunk_text in enumerate(chunks):
                        chunk = DocumentChunk(
                            filepath=str(file_p.relative_to(dir_path)),
                            chunk_index=idx,
                            content=chunk_text,
                        )
                        self._indexed_chunks.append(chunk)
                    indexed_count += 1
                except Exception as e:
                    logger.warning(f"Failed indexing file {file_p}: {e}")

        logger.info(
            f"KnowledgeIndexer indexed {indexed_count} files into {len(self._indexed_chunks)} chunks."
        )
        return indexed_count

    def _tokenize(self, text: str) -> list[str]:
        return re.findall(r"\w+", text.lower())

    def search_chunks_ranked(self, query: str, top_k: int = 5) -> list[DocumentChunk]:
        """Rank chunks using TF-IDF term frequency relevance scoring."""
        query_terms = set(self._tokenize(query))
        if not query_terms or not self._indexed_chunks:
            return []

        num_docs = len(self._indexed_chunks)

        # Compute document frequencies
        doc_freqs: dict[str, int] = {}
        for term in query_terms:
            doc_freqs[term] = sum(
                1 for c in self._indexed_chunks if term in self._tokenize(c.content)
            )

        scored_chunks: list[DocumentChunk] = []
        for chunk in self._indexed_chunks:
            chunk_tokens = self._tokenize(chunk.content)
            if not chunk_tokens:
                continue

            score = 0.0
            for term in query_terms:
                tf = chunk_tokens.count(term) / len(chunk_tokens)
                df = doc_freqs.get(term, 0)
                idf = math.log((num_docs + 1) / (df + 1)) + 1
                score += tf * idf

            if score > 0:
                scored_chunk = DocumentChunk(
                    filepath=chunk.filepath,
                    chunk_index=chunk.chunk_index,
                    content=chunk.content,
                    score=score,
                )
                scored_chunks.append(scored_chunk)

        scored_chunks.sort(key=lambda x: x.score, reverse=True)
        return scored_chunks[:top_k]
