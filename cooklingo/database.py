"""
Database management for CookLingo.
Handles SQLite database initialization, connection, and operations.
"""

import sqlite3
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
from contextlib import contextmanager
from datetime import datetime
import json
from .models import Term, Translation, TermIndexEntry
from .utils import normalize_term

from .config import get_config


class Database:
    """SQLite database manager for CookLingo."""

    def __init__(self, db_path: Optional[Path] = None):
        """
        Initialize database manager.

        Args:
            db_path: Path to SQLite database file
        """
        config = get_config()
        self.db_path = db_path or config.database_path
        self._connection = None

    @contextmanager
    def get_connection(self):
        """
        Get database connection context manager.

        Yields:
            sqlite3.Connection: Database connection
        """
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row  # Return rows as dictionaries
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def execute_query(self, query: str, params: Tuple = ()) -> List[Dict[str, Any]]:
        """
        Execute a SELECT query and return results.

        Args:
            query: SQL query
            params: Query parameters

        Returns:
            List of result rows as dictionaries
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def execute_insert(self, query: str, params: Tuple = ()) -> int:
        """
        Execute an INSERT query and return last row id.

        Args:
            query: SQL INSERT statement
            params: Query parameters

        Returns:
            Last inserted row ID
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return cursor.lastrowid

    def execute_update(self, query: str, params: Tuple = ()) -> int:
        """
        Execute an UPDATE/DELETE query and return affected rows.

        Args:
            query: SQL UPDATE/DELETE statement
            params: Query parameters

        Returns:
            Number of affected rows
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return cursor.rowcount

    def execute_many(self, query: str, params_list: List[Tuple]) -> int:
        """
        Execute bulk INSERT/UPDATE operations.

        Args:
            query: SQL statement
            params_list: List of parameter tuples

        Returns:
            Number of affected rows
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.executemany(query, params_list)
            return cursor.rowcount

    def init_database(self) -> bool:
        """
        Initialize database with all tables and triggers.

        Returns:
            True if successful
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()

                # Create terms table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS terms (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        term_english TEXT NOT NULL,
                        term_english_normalized TEXT NOT NULL UNIQUE,
                        term_type TEXT CHECK(term_type IN ('verb', 'phrase', 'equipment', 'measurement', 'state', 'technique')),
                        category TEXT,
                        definition TEXT,
                        usage_frequency TEXT CHECK(usage_frequency IN ('high', 'medium', 'low')) DEFAULT 'medium',
                        difficulty_level TEXT CHECK(difficulty_level IN ('basic', 'intermediate', 'advanced')) DEFAULT 'basic',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        verified BOOLEAN DEFAULT 0,
                        confidence_score INTEGER DEFAULT 50 CHECK(confidence_score >= 0 AND confidence_score <= 100)
                    )
                """)

                # Create indexes for terms
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_term_normalized ON terms(term_english_normalized)")
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_frequency ON terms(usage_frequency)")
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_verified ON terms(verified)")

                # Create trigger for updated_at on terms
                cursor.execute("""
                    CREATE TRIGGER IF NOT EXISTS update_terms_timestamp 
                    AFTER UPDATE ON terms
                    FOR EACH ROW
                    BEGIN
                        UPDATE terms SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
                    END
                """)

                # Create translations table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS translations (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        term_id INTEGER NOT NULL,
                        language_code TEXT NOT NULL CHECK(language_code IN ('ru', 'he')),
                        translation TEXT NOT NULL,
                        verification_status TEXT CHECK(verification_status IN ('ai_generated', 'search_validated', 'human_verified')) DEFAULT 'ai_generated',
                        alternative_translations TEXT,
                        cultural_notes TEXT,
                        source TEXT,
                        confidence_score INTEGER DEFAULT 50,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (term_id) REFERENCES terms(id) ON DELETE CASCADE
                    )
                """)

                # Create indexes for translations
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_term_lang ON translations(term_id, language_code)")
                cursor.execute(
                    "CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_translation ON translations(term_id, language_code, translation)")

                # Create trigger for updated_at on translations
                cursor.execute("""
                    CREATE TRIGGER IF NOT EXISTS update_translations_timestamp 
                    AFTER UPDATE ON translations
                    FOR EACH ROW
                    BEGIN
                        UPDATE translations SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
                    END
                """)

                # Create search_cache table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS search_cache (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        query_hash TEXT NOT NULL UNIQUE,
                        search_query TEXT NOT NULL,
                        search_type TEXT CHECK(search_type IN ('term_research', 'translation_validation', 'context_search')),
                        results_json TEXT,
                        searched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        expires_at TIMESTAMP NOT NULL,
                        result_count INTEGER DEFAULT 0,
                        was_useful BOOLEAN DEFAULT 0
                    )
                """)

                # Create indexes for search_cache
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_query_hash ON search_cache(query_hash)")
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_expires ON search_cache(expires_at)")

                # Create term_index table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS term_index (
                        term_key TEXT PRIMARY KEY,
                        term_id INTEGER NOT NULL,
                        has_russian BOOLEAN DEFAULT 0,
                        has_hebrew BOOLEAN DEFAULT 0,
                        is_complete BOOLEAN DEFAULT 0,
                        needs_validation BOOLEAN DEFAULT 0,
                        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (term_id) REFERENCES terms(id) ON DELETE CASCADE
                    )
                """)

                # Create indexes for term_index
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_incomplete ON term_index(is_complete)")
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_needs_work ON term_index(has_russian, has_hebrew)")

                # Create agent_stats table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS agent_stats (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        run_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        run_duration_seconds INTEGER,
                        terms_discovered INTEGER DEFAULT 0,
                        terms_skipped_memory INTEGER DEFAULT 0,
                        terms_skipped_db INTEGER DEFAULT 0,
                        terms_processed INTEGER DEFAULT 0,
                        searches_made INTEGER DEFAULT 0,
                        searches_cached INTEGER DEFAULT 0,
                        cache_hit_rate REAL DEFAULT 0.0,
                        translations_created INTEGER DEFAULT 0,
                        groq_tokens_used INTEGER DEFAULT 0
                    )
                """)

                # Create sync_log table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS sync_log (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        sync_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        terms_synced_count INTEGER DEFAULT 0,
                        sync_direction TEXT CHECK(sync_direction IN ('to_main', 'from_main')),
                        status TEXT CHECK(status IN ('success', 'partial', 'failed')),
                        changes_summary TEXT,
                        export_file_path TEXT
                    )
                """)

                conn.commit()
                return True

        except Exception as e:
            print(f"❌ Error initializing database: {e}")
            return False

    def database_exists(self) -> bool:
        """Check if database file exists and has tables."""
        if not self.db_path.exists():
            return False

        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='terms'")
                return cursor.fetchone() is not None
        except:
            return False

    def get_database_info(self) -> Dict[str, Any]:
        """
        Get database statistics.

        Returns:
            Dictionary with database info
        """
        if not self.database_exists():
            return {
                'exists': False,
                'path': str(self.db_path)
            }

        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()

                # Count terms
                cursor.execute("SELECT COUNT(*) as count FROM terms")
                terms_count = cursor.fetchone()[0]

                # Count translations
                cursor.execute("SELECT COUNT(*) as count FROM translations")
                translations_count = cursor.fetchone()[0]

                # Count complete terms
                cursor.execute(
                    "SELECT COUNT(*) as count FROM term_index WHERE is_complete=1")
                complete_count = cursor.fetchone()[0]

                # Count cache entries
                cursor.execute("SELECT COUNT(*) as count FROM search_cache")
                cache_count = cursor.fetchone()[0]

                # Database file size
                size_bytes = self.db_path.stat().st_size
                size_mb = size_bytes / (1024 * 1024)

                return {
                    'exists': True,
                    'path': str(self.db_path),
                    'size_mb': round(size_mb, 2),
                    'terms_count': terms_count,
                    'translations_count': translations_count,
                    'complete_terms_count': complete_count,
                    'cache_entries': cache_count
                }
        except Exception as e:
            return {
                'exists': True,
                'path': str(self.db_path),
                'error': str(e)
            }

    def insert_term(
        self,
        term_english: str,
        term_type: Optional[str] = None,
        category: Optional[str] = None,
        definition: Optional[str] = None,
        usage_frequency: str = "medium",
        difficulty_level: str = "basic",
        confidence_score: int = 50
    ) -> int:
        """
        Insert a new term into the database.

        Args:
            term_english: English term
            term_type: Type of term
            category: Category
            definition: Definition
            usage_frequency: Usage frequency
            difficulty_level: Difficulty level
            confidence_score: Confidence score

        Returns:
            ID of inserted term
        """
        term_normalized = normalize_term(term_english)

        query = """
            INSERT INTO terms 
            (term_english, term_english_normalized, term_type, category, 
             definition, usage_frequency, difficulty_level, confidence_score)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """

        term_id = self.execute_insert(
            query,
            (term_english, term_normalized, term_type, category,
             definition, usage_frequency, difficulty_level, confidence_score)
        )

        # Also insert into term_index
        self._insert_term_index(term_normalized, term_id)

        return term_id

    def _insert_term_index(self, term_key: str, term_id: int):
        """Insert entry into term_index."""
        query = """
            INSERT INTO term_index (term_key, term_id, has_russian, has_hebrew, is_complete)
            VALUES (?, ?, 0, 0, 0)
        """
        self.execute_insert(query, (term_key, term_id))

    def get_term_by_id(self, term_id: int) -> Optional[Term]:
        """
        Get term by ID.

        Args:
            term_id: Term ID

        Returns:
            Term object or None
        """
        query = "SELECT * FROM terms WHERE id = ?"
        results = self.execute_query(query, (term_id,))

        if results:
            return Term.from_dict(results[0])
        return None

    def get_term_by_normalized(self, normalized_term: str) -> Optional[Term]:
        """
        Get term by normalized text.

        Args:
            normalized_term: Normalized term text

        Returns:
            Term object or None
        """
        query = "SELECT * FROM terms WHERE term_english_normalized = ?"
        results = self.execute_query(query, (normalized_term,))

        if results:
            return Term.from_dict(results[0])
        return None

    def term_exists(self, term: str) -> bool:
        """
        Check if term exists in database.

        Args:
            term: Term to check (will be normalized)

        Returns:
            True if exists, False otherwise
        """
        normalized = normalize_term(term)
        query = "SELECT COUNT(*) as count FROM terms WHERE term_english_normalized = ?"
        results = self.execute_query(query, (normalized,))

        return results[0]['count'] > 0 if results else False

    def get_all_terms(self, limit: Optional[int] = None) -> List[Term]:
        """
        Get all terms from database.

        Args:
            limit: Optional limit

        Returns:
            List of Term objects
        """
        query = "SELECT * FROM terms ORDER BY created_at DESC"
        if limit:
            query += f" LIMIT {limit}"

        results = self.execute_query(query)
        return [Term.from_dict(row) for row in results]

    def insert_translation(
        self,
        term_id: int,
        language_code: str,
        translation: str,
        verification_status: str = "ai_generated",
        alternative_translations: Optional[List[str]] = None,
        cultural_notes: Optional[str] = None,
        source: Optional[str] = None,
        confidence_score: int = 50
    ) -> int:
        """
        Insert a translation.

        Args:
            term_id: Term ID
            language_code: Language code (ru, he)
            translation: Translation text
            verification_status: Verification status
            alternative_translations: List of alternatives
            cultural_notes: Cultural notes
            source: Source of translation
            confidence_score: Confidence score

        Returns:
            ID of inserted translation
        """
        # Convert alternatives list to JSON
        alternatives_json = json.dumps(
            alternative_translations) if alternative_translations else None

        query = """
            INSERT INTO translations 
            (term_id, language_code, translation, verification_status,
             alternative_translations, cultural_notes, source, confidence_score)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """

        translation_id = self.execute_insert(
            query,
            (term_id, language_code, translation, verification_status,
             alternatives_json, cultural_notes, source, confidence_score)
        )

        # Update term_index
        self._update_term_index_translation(term_id, language_code)

        return translation_id

    def _update_term_index_translation(self, term_id: int, language_code: str):
        """Update term_index when translation is added."""
        # Update has_russian or has_hebrew flag
        if language_code == 'ru':
            field = 'has_russian'
        elif language_code == 'he':
            field = 'has_hebrew'
        else:
            return

        query = f"UPDATE term_index SET {field} = 1, last_updated = CURRENT_TIMESTAMP WHERE term_id = ?"
        self.execute_update(query, (term_id,))

        # Check if both languages are complete
        check_query = """
            SELECT has_russian, has_hebrew FROM term_index WHERE term_id = ?
        """
        results = self.execute_query(check_query, (term_id,))

        if results and results[0]['has_russian'] and results[0]['has_hebrew']:
            # Mark as complete
            complete_query = "UPDATE term_index SET is_complete = 1 WHERE term_id = ?"
            self.execute_update(complete_query, (term_id,))

    def get_translations_for_term(self, term_id: int) -> List[Translation]:
        """
        Get all translations for a term.

        Args:
            term_id: Term ID

        Returns:
            List of Translation objects
        """
        query = "SELECT * FROM translations WHERE term_id = ?"
        results = self.execute_query(query, (term_id,))

        translations = []
        for row in results:
            # Parse alternatives JSON
            if row.get('alternative_translations'):
                try:
                    row['alternative_translations'] = json.loads(
                        row['alternative_translations'])
                except:
                    row['alternative_translations'] = None

            translations.append(Translation.from_dict(row))

        return translations

    def update_term_verified(self, term_id: int, verified: bool = True):
        """Mark term as verified."""
        query = "UPDATE terms SET verified = ? WHERE id = ?"
        self.execute_update(query, (1 if verified else 0, term_id))

    def get_term_count(self) -> int:
        """Get total number of terms."""
        query = "SELECT COUNT(*) as count FROM terms"
        results = self.execute_query(query)
        return results[0]['count'] if results else 0

    def get_translation_count(self) -> int:
        """Get total number of translations."""
        query = "SELECT COUNT(*) as count FROM translations"
        results = self.execute_query(query)
        return results[0]['count'] if results else 0

    def get_complete_term_count(self) -> int:
        """Get number of complete terms (both languages)."""
        query = "SELECT COUNT(*) as count FROM term_index WHERE is_complete = 1"
        results = self.execute_query(query)
        return results[0]['count'] if results else 0


# Global database instance
_database = None


def get_database() -> Database:
    """Get global database instance."""
    global _database
    if _database is None:
        _database = Database()
    return _database
