"""
SHADON — Memory Manager v2 (Optimized)

Features:
- Smart importance scoring
- Noise filtering
- Deduplication
- Semantic + long-term fusion
- Clean context injection
"""
import hashlib
from typing import Dict, List, Optional, Any
from datetime import timedelta
from django.utils import timezone

from core.models import (
    UserSession, ShortTermMemory, LongTermMemory,
    SemanticMemory, QueryCache
)

try:
    from sentence_transformers import SentenceTransformer
    EMBEDDING_MODEL = SentenceTransformer("all-MiniLM-L6-v2")
    EMBEDDING_AVAILABLE = True
except:
    EMBEDDING_AVAILABLE = False


class MemoryManager:

    def __init__(self):
        self.short_term_limit = 20

    # =========================
    # SESSION
    # =========================
    def _get_or_create_session(self, session_id: str):
        session, created = UserSession.objects.get_or_create(
            session_id=session_id,
            defaults={'metadata': {}}
        )
        if not created:
            session.last_active = timezone.now()
            session.save()
        return session

    # =========================
    # EMBEDDING
    # =========================
    def _compute_embedding(self, text: str):
        if not EMBEDDING_AVAILABLE:
            return None
        try:
            return EMBEDDING_MODEL.encode(text).tolist()
        except:
            return None

    # =========================
    # IMPORTANCE SCORING
    # =========================
    def classify_importance(self, text: str) -> float:

        text = text.lower()

        high = [
            "my name is", "i am", "i work as",
            "i am building", "my project", "remember this"
        ]

        medium = [
            "i like", "i prefer", "i use", "experience"
        ]

        if any(x in text for x in high):
            return 0.9

        if any(x in text for x in medium):
            return 0.7

        return 0.4

    # =========================
    # SHORT TERM MEMORY
    # =========================
    def add_short_term_memory(self, session_id, role, content):

        session = self._get_or_create_session(session_id)
        embedding = self._compute_embedding(content)

        ShortTermMemory.objects.create(
            session=session,
            role=role,
            content=content,
            embedding=embedding
        )

        self._prune_short_term_memory(session)

    def _prune_short_term_memory(self, session):
        qs = ShortTermMemory.objects.filter(session=session).order_by('-timestamp')

        if qs.count() > self.short_term_limit:
            qs[self.short_term_limit:].delete()

    def get_short_term_memory(self, session_id, limit=10):

        session = self._get_or_create_session(session_id)

        memories = ShortTermMemory.objects.filter(
            session=session
        ).order_by('-timestamp')[:limit]

        return list(reversed([
            {"role": m.role, "content": m.content}
            for m in memories
        ]))

    # =========================
    # FACT EXTRACTION
    # =========================
    def extract_facts(self, text: str):

        triggers = [
            "i am", "i work as", "i am building",
            "my project", "i want to", "i like"
        ]

        if not any(t in text.lower() for t in triggers):
            return []

        importance = self.classify_importance(text)

        return [{
            "type": "user_info",
            "key": f"fact_{hashlib.md5(text.encode()).hexdigest()[:8]}",
            "value": text.strip(),
            "confidence": importance
        }]

    # =========================
    # DUPLICATE CHECK
    # =========================
    def is_duplicate(self, session_id, text):

        existing = LongTermMemory.objects.filter(
            session=self._get_or_create_session(session_id)
        )

        for mem in existing:
            if text.lower() in mem.value.lower():
                return True

        return False

    # =========================
    # LONG TERM MEMORY
    # =========================
    def add_long_term_memory(self, session_id, fact):

        if fact["confidence"] < 0.7:
            return

        if self.is_duplicate(session_id, fact["value"]):
            return

        session = self._get_or_create_session(session_id)

        embedding = self._compute_embedding(fact["value"])

        LongTermMemory.objects.update_or_create(
            session=session,
            key=fact["key"],
            defaults={
                "memory_type": fact["type"],
                "value": fact["value"],
                "confidence": fact["confidence"],
                "embedding": embedding
            }
        )

    def get_long_term_memory(self, session_id):

        session = self._get_or_create_session(session_id)

        memories = LongTermMemory.objects.filter(
            session=session,
            confidence__gte=0.7
        )[:5]

        return [
            {"value": m.value}
            for m in memories
        ]

    # =========================
    # SEMANTIC MEMORY
    # =========================
    def search_semantic_memory(self, session_id, query, top_k=2):

        if not EMBEDDING_AVAILABLE:
            return []

        session = self._get_or_create_session(session_id)
        query_emb = self._compute_embedding(query)

        memories = SemanticMemory.objects.filter(session=session)

        results = []

        for m in memories:
            if m.embedding:
                sim = self._cosine(query_emb, m.embedding)

                if sim > 0.65:
                    results.append((sim, m.content))

        results.sort(reverse=True)

        return [r[1] for r in results[:top_k]]

    def _cosine(self, a, b):
        import numpy as np
        return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))

    # =========================
    # MEMORY CONTEXT
    # =========================
    def get_memory_context(self, session_id, query):
        return self.get_long_term_memory(session_id)

    # =========================
    # CLEAR MEMORY
    # =========================
    def clear_memory(self, session_id):
        """Clear all memory for a session"""
        try:
            session = self._get_or_create_session(session_id)
            
            # Clear short-term memory
            ShortTermMemory.objects.filter(session=session).delete()
            
            # Clear long-term memory
            LongTermMemory.objects.filter(session=session).delete()
            
            # Clear semantic memory
            SemanticMemory.objects.filter(session=session).delete()
            
            # QueryCache doesn't have session field, so we don't clear it by session
            # It's a global cache, so we leave it as is
            
            return {"success": True, "message": "Memory cleared successfully"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # =========================
    # CACHE
    # =========================
    def get_cached_response(self, query):

        query_hash = hashlib.sha256(query.encode()).hexdigest()

        try:
            cached = QueryCache.objects.get(query_hash=query_hash)

            if timezone.now() - cached.created_at > timedelta(seconds=cached.ttl_seconds):
                cached.delete()
                return None

            cached.hit_count += 1
            cached.save()

            return cached.response

        except:
            return None

    def cache_response(self, query, response):

        query_hash = hashlib.sha256(query.encode()).hexdigest()

        QueryCache.objects.update_or_create(
            query_hash=query_hash,
            defaults={
                "query": query,
                "response": response,
                "ttl_seconds": 3600
            }
        )


# Singleton
memory_manager = MemoryManager()
