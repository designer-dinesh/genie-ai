"""
Advanced document ingestion service.
Parses uploaded files, including documents, tables, source code, images (OCR/Vision),
and audio files, chunks them, embeds chunks, and upserts into Qdrant.
"""
from __future__ import annotations

import io
import json
import uuid
from pathlib import Path

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from app.core.config import get_settings
from app.core.exceptions import KnowledgeIngestionError
from app.core.logging import get_logger
from app.services.knowledge.embedding_service import EmbeddingService
from app.services.retrieval.hybrid_retriever import register_documents

logger = get_logger(__name__)
settings = get_settings()


def _get_qdrant(qdrant_config: dict | None = None) -> AsyncQdrantClient:
    cfg = qdrant_config or {}
    kwargs: dict = {
        "host": cfg.get("qdrant_host") or settings.qdrant_host,
        "port": int(cfg.get("qdrant_port") or settings.qdrant_port),
    }
    api_key = cfg.get("qdrant_api_key") or settings.qdrant_api_key
    if api_key:
        kwargs["api_key"] = api_key
    return AsyncQdrantClient(**kwargs)


class IngestionService:
    def __init__(self, qdrant_config: dict | None = None) -> None:
        self._qdrant = _get_qdrant(qdrant_config)
        self._embed = EmbeddingService()

    # ── Public API ────────────────────────────────────────────────────

    async def ingest_file(
        self,
        file_bytes: bytes,
        filename: str,
        collection: str,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        metadata: dict | None = None,
    ) -> int:
        """Parse file → chunk → embed → upsert. Returns number of chunks stored."""
        ext = Path(filename).suffix.lower().lstrip(".")
        text = self._parse(file_bytes, ext, filename)
        chunks = self._chunk(text, chunk_size, chunk_overlap)

        await self._ensure_collection(collection)

        docs_for_bm25: list[dict] = []
        points: list[PointStruct] = []

        vectors = await self._embed.embed_batch(chunks)
        for i, (chunk, vector) in enumerate(zip(chunks, vectors)):
            doc = {
                "content": chunk,
                "source": filename,
                "source_type": "document",
                "page": i,
                **(metadata or {}),
            }
            docs_for_bm25.append(doc)
            points.append(
                PointStruct(
                    id=str(uuid.uuid4()),
                    vector=vector,
                    payload=doc,
                )
            )

        await self._qdrant.upsert(collection_name=collection, points=points)
        register_documents(collection, docs_for_bm25)
        logger.info("Ingestion complete", filename=filename, chunks=len(chunks))
        return len(chunks)

    # ── Master Ingress Parser Router ──────────────────────────────────

    def _parse(self, data: bytes, ext: str, filename: str) -> str:
        try:
            # 1. Standard Documents
            if ext == "pdf":
                return self._parse_pdf(data)
            if ext in ("doc", "docx"):
                return self._parse_docx(data)
            if ext == "pptx":
                return self._parse_pptx(data)

            # 2. Spreadsheets & Tables
            if ext in ("xlsx", "xls", "csv", "tsv"):
                return self._parse_tabular(data, ext)

            # 3. Source Code & Git Configs
            code_extensions = (
                "py", "java", "c", "cpp", "h", "hpp", "js", "ts", "tsx", "jsx",
                "go", "rs", "rb", "kt", "swift", "dart", "sh", "bat", "ps1",
                "yaml", "yml", "toml", "dockerfile", "ini", "sql"
            )
            if ext in code_extensions or filename.lower() == "dockerfile":
                return self._parse_source_code(data, filename)

            # 4. Images (OCR / Vision RAG fallback)
            image_extensions = ("png", "jpg", "jpeg", "bmp", "tiff", "gif", "webp", "svg")
            if ext in image_extensions:
                return self._parse_image(data, filename)

            # 5. Audio (Transcription RAG fallback)
            audio_extensions = ("mp3", "wav", "aac", "flac", "ogg", "m4a")
            if ext in audio_extensions:
                return self._parse_audio(data, filename)

            # 6. JSON, XML, Markdown, HTML, RTF, TXT
            if ext == "json":
                return json.dumps(json.loads(data.decode("utf-8")), indent=2)
            if ext == "xml":
                return self._parse_xml(data)

            # Fallback text decoder
            return data.decode("utf-8", errors="replace")
        except Exception as exc:
            raise KnowledgeIngestionError(
                f"Failed to parse '{filename}': {exc}"
            ) from exc

    # ── Category Parsers ──────────────────────────────────────────────

    @staticmethod
    def _parse_pdf(data: bytes) -> str:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data))
        return "\n\n".join(page.extract_text() or "" for page in reader.pages)

    @staticmethod
    def _parse_docx(data: bytes) -> str:
        from docx import Document
        doc = Document(io.BytesIO(data))
        return "\n".join(p.text for p in doc.paragraphs)

    @staticmethod
    def _parse_tabular(data: bytes, ext: str) -> str:
        import pandas as pd
        if ext == "csv":
            df = pd.read_csv(io.BytesIO(data))
        elif ext == "tsv":
            df = pd.read_csv(io.BytesIO(data), sep="\t")
        else:
            df = pd.read_excel(io.BytesIO(data))
        return df.to_string(index=False)

    @staticmethod
    def _parse_pptx(data: bytes) -> str:
        from pptx import Presentation
        prs = Presentation(io.BytesIO(data))
        texts: list[str] = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    texts.append(shape.text)
        return "\n".join(texts)

    @staticmethod
    def _parse_source_code(data: bytes, filename: str) -> str:
        """Parse source code with line number indicators for code RAG."""
        code_text = data.decode("utf-8", errors="replace")
        lines = code_text.splitlines()
        formatted_lines = [
            f"[{filename} Line {i+1}]: {line}"
            for i, line in enumerate(lines)
        ]
        return "\n".join(formatted_lines)

    @staticmethod
    def _parse_image(data: bytes, filename: str) -> str:
        """OCR and dimension metadata extraction for image/scanned files."""
        from PIL import Image
        from app.services.knowledge.multimedia_parser import MultimediaParser
        
        img = Image.open(io.BytesIO(data))
        metadata = f"Image File: {filename} | Format: {img.format} | Size: {img.width}x{img.height}\n"
        
        # Try running OCR and vision description
        parsed_content = MultimediaParser.parse_image_with_vision(data)
        return metadata + parsed_content

    @staticmethod
    def _parse_audio(data: bytes, filename: str) -> str:
        """Audio metadata & transcribed content extraction."""
        from app.services.knowledge.multimedia_parser import MultimediaParser
        
        metadata = f"Audio File: {filename} | Size: {len(data)} bytes\n"
        
        # Transcribe audio using SpeechRecognition / Whisper
        transcribed = MultimediaParser.transcribe_audio(data)
        return metadata + f"Transcribed Audio Text:\n{transcribed}"

    @staticmethod
    def _parse_xml(data: bytes) -> str:
        import xml.etree.ElementTree as ET
        root = ET.fromstring(data)
        return ET.tostring(root, encoding="utf-8").decode("utf-8")

    # ── Chunker ───────────────────────────────────────────────────────

    @staticmethod
    def _chunk(text: str, size: int, overlap: int) -> list[str]:
        words = text.split()
        chunks: list[str] = []
        start = 0
        while start < len(words):
            end = min(start + size, len(words))
            chunks.append(" ".join(words[start:end]))
            start += size - overlap
        return [c for c in chunks if c.strip()]

    # ── Qdrant helpers ────────────────────────────────────────────────

    async def _ensure_collection(self, name: str) -> None:
        existing = await self._qdrant.get_collections()
        names = [c.name for c in existing.collections]
        if name not in names:
            await self._qdrant.create_collection(
                collection_name=name,
                vectors_config=VectorParams(
                    size=settings.embedding_dimension,
                    distance=Distance.COSINE,
                ),
            )
            logger.info("Created Qdrant collection", name=name)
