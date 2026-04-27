from django.db import models
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
import json


class UserSession(models.Model):
    """User session for tracking conversations"""
    session_id = models.CharField(max_length=255, unique=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_active = models.DateTimeField(auto_now=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = 'user_sessions'


class ShortTermMemory(models.Model):
    """Short-term memory: Last 10-20 chat messages per session"""
    session = models.ForeignKey(UserSession, on_delete=models.CASCADE, related_name='short_term_memories')
    role = models.CharField(max_length=20)  # 'user' or 'assistant'
    content = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    embedding = models.JSONField(null=True, blank=True)  # Store embedding for semantic search

    class Meta:
        db_table = 'short_term_memory'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['session', '-timestamp']),
        ]


class LongTermMemory(models.Model):
    """Long-term memory: Important facts about user"""
    MEMORY_TYPES = [
        ('preference', 'Preference'),
        ('skill', 'Skill'),
        ('goal', 'Goal'),
        ('project', 'Project'),
        ('fact', 'General Fact'),
    ]
    
    session = models.ForeignKey(UserSession, on_delete=models.CASCADE, related_name='long_term_memories')
    memory_type = models.CharField(max_length=20, choices=MEMORY_TYPES)
    key = models.CharField(max_length=255)  # e.g., "programming_language", "favorite_color"
    value = models.TextField()
    confidence = models.FloatField(default=1.0)  # 0.0 to 1.0
    source = models.CharField(max_length=100, default='extracted')  # 'extracted', 'manual'
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    embedding = models.JSONField(null=True, blank=True)

    class Meta:
        db_table = 'long_term_memory'
        indexes = [
            models.Index(fields=['session', 'memory_type']),
            models.Index(fields=['key']),
        ]


class SemanticMemory(models.Model):
    """Semantic memory: Embeddings of important messages for similarity search"""
    session = models.ForeignKey(UserSession, on_delete=models.CASCADE, related_name='semantic_memories')
    content = models.TextField()
    embedding = models.JSONField()  # Embedding vector
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'semantic_memory'
        indexes = [
            models.Index(fields=['session', '-created_at']),
        ]


class DocumentChunk(models.Model):
    """Document chunks for RAG with precomputed embeddings"""
    DOCUMENT_TYPES = [
        ('pdf', 'PDF'),
        ('txt', 'Text'),
        ('docx', 'DOCX'),
    ]
    
    source_file = models.CharField(max_length=255)
    document_type = models.CharField(max_length=10, choices=DOCUMENT_TYPES)
    chunk_index = models.IntegerField()
    content = models.TextField()
    embedding = models.JSONField()  # Precomputed embedding
    metadata = models.JSONField(default=dict, blank=True)  # page, section, etc.
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'document_chunks'
        unique_together = [['source_file', 'chunk_index']]
        indexes = [
            models.Index(fields=['source_file']),
        ]


class QueryCache(models.Model):
    """Cache for repeated queries using Redis-like structure in DB"""
    query_hash = models.CharField(max_length=64, unique=True, db_index=True)
    query = models.TextField()
    response = models.TextField()
    context_used = models.JSONField(default=dict, blank=True)
    hit_count = models.IntegerField(default=0)
    last_accessed = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    ttl_seconds = models.IntegerField(default=3600)  # 1 hour default

    class Meta:
        db_table = 'query_cache'
        indexes = [
            models.Index(fields=['query_hash']),
            models.Index(fields=['-last_accessed']),
        ]
