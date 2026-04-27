"""
SHADON — RAG Engine v3 (Production Optimized)

Upgrades:
- Query optimization
- Hybrid search (semantic + keyword)
- FAISS + cosine fallback
- Result reranking
- Smart scoring
- Context compression
- Query caching
"""

import numpy as np
import re
from typing import List, Dict, Any, Optional
from functools import lru_cache

from core.models import DocumentChunk

try:
    from sentence_transformers import SentenceTransformer
    EMBEDDING_MODEL = SentenceTransformer("all-MiniLM-L6-v2")
    EMBEDDING_AVAILABLE = True
except:
    EMBEDDING_AVAILABLE = False

try:
    import faiss
    FAISS_AVAILABLE = True
except:
    FAISS_AVAILABLE = False


TOP_K = 3


# =========================
# QUERY OPTIMIZER
# =========================
def optimize_query(query: str) -> str:
    query = query.lower()
    query = re.sub(r'[^a-z0-9\s]', '', query)
    return query.strip()


# =========================
# CONTEXT COMPRESSOR
# =========================
class ContextCompressor:

    @staticmethod
    def compress(chunks: List[Dict], max_chars=1200):

        result = []
        total = 0

        for c in chunks:
            text = c["content"]

            sentences = re.split(r'[.!?]', text)
            short = ". ".join(sentences[:2]).strip()

            if total + len(short) > max_chars:
                break

            result.append(short)
            total += len(short)

        return "\n\n".join(result)


# =========================
# RAG ENGINE
# =========================
class RAGEngineV3:

    def __init__(self):
        self.chunks = []
        self.embeddings = None
        self.metadata = []
        self.index = None

        self._load()

    # =========================
    # LOAD DATA
    # =========================
    def _load(self):

        qs = DocumentChunk.objects.all()

        if not qs.exists():
            self._load_profile_json()
            return

        self.chunks = []
        self.metadata = []
        emb = []

        for c in qs:
            self.chunks.append(c.content)
            self.metadata.append({
                "source": c.source_file
            })

            if c.embedding:
                emb.append(c.embedding)

        if emb:
            self.embeddings = np.array(emb, dtype=np.float32)

        if FAISS_AVAILABLE and self.embeddings is not None:
            self.index = faiss.IndexFlatL2(self.embeddings.shape[1])
            self.index.add(self.embeddings)

        print(f"[RAGv3] Loaded {len(self.chunks)} chunks from database")

    def _load_profile_json(self):
        """Load from optimized rohit_profile.json with knowledge_chunks"""
        import json
        from pathlib import Path

        profile_path = Path("data/knowledge_base/rohit_profile.json")

        if not profile_path.exists():
            print("[RAGv3] Profile not found")
            return

        with open(profile_path, 'r', encoding='utf-8') as f:
            profile = json.load(f)

        # Use knowledge_chunks for better RAG
        chunks = profile.get("knowledge_chunks", [])

        # Add quick facts
        quick_facts = profile.get("quick_facts", {})
        if quick_facts:
            chunks.append(f"Name: {quick_facts.get('name')}, Role: {quick_facts.get('role')}, Company: {quick_facts.get('current_company')}")
            chunks.append(f"Experience: {quick_facts.get('experience_years')} years, Location: {quick_facts.get('location')}")
            chunks.append(f"Skills: {', '.join(quick_facts.get('primary_skills', []))}")

        # Add project summaries
        projects = profile.get("key_projects", [])
        for proj in projects:
            chunks.append(f"Project: {proj['name']}. Description: {proj['description']}. Tech: {', '.join(proj['tech'])}. Impact: {proj['impact']}")

        # Add skills
        skills = profile.get("skills_flat", [])
        if skills:
            chunks.append(f"Technical Skills: {', '.join(skills)}")

        # Add experience summary
        exp = profile.get("experience_summary", [])
        for e in exp:
            chunks.append(e)

        # Add education
        edu = profile.get("education", [])
        for e in edu:
            chunks.append(f"Education: {e}")

        # Add certifications
        certs = profile.get("certifications", [])
        if certs:
            chunks.append(f"Certifications: {', '.join(certs)}")

        self.chunks = chunks

        # Compute embeddings if available
        if EMBEDDING_AVAILABLE:
            embeddings = EMBEDDING_MODEL.encode(chunks, show_progress_bar=False)
            self.embeddings = np.array(embeddings, dtype=np.float32)

            # Build FAISS index
            if FAISS_AVAILABLE:
                self.index = faiss.IndexFlatL2(self.embeddings.shape[1])
                self.index.add(self.embeddings)

        print(f"[RAGv3] Loaded {len(chunks)} chunks from profile JSON")

    # =========================
    # KEYWORD MATCH (HYBRID)
    # =========================
    def keyword_score(self, query, text):

        words = query.split()
        score = 0

        for w in words:
            if w in text.lower():
                score += 1

        return score / (len(words) + 1)

    # =========================
    # COSINE SIM
    # =========================
    def cosine(self, q, emb):

        q = q / np.linalg.norm(q)
        emb = emb / np.linalg.norm(emb, axis=1, keepdims=True)

        return np.dot(emb, q)

    # =========================
    # RETRIEVE
    # =========================
    def retrieve(self, query: str, top_k=TOP_K):

        if not self.chunks:
            return []

        query = optimize_query(query)

        # Embedding
        if EMBEDDING_AVAILABLE:
            q_emb = EMBEDDING_MODEL.encode([query])[0]
        else:
            q_emb = None

        # Semantic search
        if self.index is not None and q_emb is not None:
            D, I = self.index.search(np.array([q_emb]).astype("float32"), top_k * 2)
            candidates = I[0]
        else:
            candidates = list(range(min(len(self.chunks), top_k * 2)))

        results = []

        for idx in candidates:

            text = self.chunks[idx]

            # Semantic score
            if q_emb is not None and self.embeddings is not None:
                sim = float(np.dot(q_emb, self.embeddings[idx]))
            else:
                sim = 0.0

            # Keyword score
            kw = self.keyword_score(query, text)

            # Hybrid score
            score = (0.7 * sim) + (0.3 * kw)

            results.append({
                "content": text,
                "score": score,
                "meta": self.metadata[idx]
            })

        # Rerank
        results.sort(key=lambda x: x["score"], reverse=True)

        return results[:top_k]

    # =========================
    # CONTEXT
    # =========================
    @lru_cache(maxsize=100)
    def get_context(self, query: str):

        results = self.retrieve(query)

        if not results:
            return ""

        return ContextCompressor.compress(results)

    # =========================
    # STATUS
    # =========================
    def get_status(self):

        return {
            "chunks": len(self.chunks),
            "faiss": self.index is not None,
            "embedding": EMBEDDING_AVAILABLE
        }

    # =========================
    # INGEST DOCUMENT (LEGACY SUPPORT)
    # =========================
    def ingest_document(self, file_path: str, doc_type: str = 'pdf') -> int:
        """Legacy method for document ingestion - reloads from database"""
        self._load()
        return len(self.chunks)


# =========================
# SINGLETON
# =========================
rag_engine_v3 = RAGEngineV3()
