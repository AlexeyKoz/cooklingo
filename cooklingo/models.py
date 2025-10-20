"""
Data models for CookLingo.
Represents database entities as Python classes.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict, Any


@dataclass
class Term:
    """Represents a cooking term."""
    
    id: Optional[int] = None
    term_english: str = ""
    term_english_normalized: str = ""
    term_type: Optional[str] = None  # verb, phrase, equipment, measurement, state, technique
    category: Optional[str] = None
    definition: Optional[str] = None
    usage_frequency: str = "medium"  # high, medium, low
    difficulty_level: str = "basic"  # basic, intermediate, advanced
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    verified: bool = False
    confidence_score: int = 50
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'id': self.id,
            'term_english': self.term_english,
            'term_english_normalized': self.term_english_normalized,
            'term_type': self.term_type,
            'category': self.category,
            'definition': self.definition,
            'usage_frequency': self.usage_frequency,
            'difficulty_level': self.difficulty_level,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'verified': self.verified,
            'confidence_score': self.confidence_score
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Term':
        """Create Term from dictionary."""
        return cls(
            id=data.get('id'),
            term_english=data.get('term_english', ''),
            term_english_normalized=data.get('term_english_normalized', ''),
            term_type=data.get('term_type'),
            category=data.get('category'),
            definition=data.get('definition'),
            usage_frequency=data.get('usage_frequency', 'medium'),
            difficulty_level=data.get('difficulty_level', 'basic'),
            created_at=data.get('created_at'),
            updated_at=data.get('updated_at'),
            verified=bool(data.get('verified', False)),
            confidence_score=data.get('confidence_score', 50)
        )


@dataclass
class Translation:
    """Represents a translation of a term."""
    
    id: Optional[int] = None
    term_id: int = 0
    language_code: str = ""  # ru, he
    translation: str = ""
    verification_status: str = "ai_generated"  # ai_generated, search_validated, human_verified
    alternative_translations: Optional[List[str]] = None
    cultural_notes: Optional[str] = None
    source: Optional[str] = None
    confidence_score: int = 50
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'id': self.id,
            'term_id': self.term_id,
            'language_code': self.language_code,
            'translation': self.translation,
            'verification_status': self.verification_status,
            'alternative_translations': self.alternative_translations,
            'cultural_notes': self.cultural_notes,
            'source': self.source,
            'confidence_score': self.confidence_score,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Translation':
        """Create Translation from dictionary."""
        return cls(
            id=data.get('id'),
            term_id=data.get('term_id', 0),
            language_code=data.get('language_code', ''),
            translation=data.get('translation', ''),
            verification_status=data.get('verification_status', 'ai_generated'),
            alternative_translations=data.get('alternative_translations'),
            cultural_notes=data.get('cultural_notes'),
            source=data.get('source'),
            confidence_score=data.get('confidence_score', 50),
            created_at=data.get('created_at'),
            updated_at=data.get('updated_at')
        )


@dataclass
class SearchCacheEntry:
    """Represents a cached search result."""
    
    id: Optional[int] = None
    query_hash: str = ""
    search_query: str = ""
    search_type: str = "term_research"  # term_research, translation_validation, context_search
    results_json: Optional[str] = None
    searched_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    result_count: int = 0
    was_useful: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'id': self.id,
            'query_hash': self.query_hash,
            'search_query': self.search_query,
            'search_type': self.search_type,
            'results_json': self.results_json,
            'searched_at': self.searched_at,
            'expires_at': self.expires_at,
            'result_count': self.result_count,
            'was_useful': self.was_useful
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SearchCacheEntry':
        """Create SearchCacheEntry from dictionary."""
        return cls(
            id=data.get('id'),
            query_hash=data.get('query_hash', ''),
            search_query=data.get('search_query', ''),
            search_type=data.get('search_type', 'term_research'),
            results_json=data.get('results_json'),
            searched_at=data.get('searched_at'),
            expires_at=data.get('expires_at'),
            result_count=data.get('result_count', 0),
            was_useful=bool(data.get('was_useful', False))
        )


@dataclass
class TermIndexEntry:
    """Represents a term index entry for fast lookups."""
    
    term_key: str = ""
    term_id: int = 0
    has_russian: bool = False
    has_hebrew: bool = False
    is_complete: bool = False
    needs_validation: bool = False
    last_updated: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'term_key': self.term_key,
            'term_id': self.term_id,
            'has_russian': self.has_russian,
            'has_hebrew': self.has_hebrew,
            'is_complete': self.is_complete,
            'needs_validation': self.needs_validation,
            'last_updated': self.last_updated
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TermIndexEntry':
        """Create TermIndexEntry from dictionary."""
        return cls(
            term_key=data.get('term_key', ''),
            term_id=data.get('term_id', 0),
            has_russian=bool(data.get('has_russian', False)),
            has_hebrew=bool(data.get('has_hebrew', False)),
            is_complete=bool(data.get('is_complete', False)),
            needs_validation=bool(data.get('needs_validation', False)),
            last_updated=data.get('last_updated')
        )


@dataclass
class AgentStats:
    """Represents statistics from an agent run."""
    
    id: Optional[int] = None
    run_timestamp: Optional[datetime] = None
    run_duration_seconds: int = 0
    terms_discovered: int = 0
    terms_skipped_memory: int = 0
    terms_skipped_db: int = 0
    terms_processed: int = 0
    searches_made: int = 0
    searches_cached: int = 0
    cache_hit_rate: float = 0.0
    translations_created: int = 0
    groq_tokens_used: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'id': self.id,
            'run_timestamp': self.run_timestamp,
            'run_duration_seconds': self.run_duration_seconds,
            'terms_discovered': self.terms_discovered,
            'terms_skipped_memory': self.terms_skipped_memory,
            'terms_skipped_db': self.terms_skipped_db,
            'terms_processed': self.terms_processed,
            'searches_made': self.searches_made,
            'searches_cached': self.searches_cached,
            'cache_hit_rate': self.cache_hit_rate,
            'translations_created': self.translations_created,
            'groq_tokens_used': self.groq_tokens_used
        }