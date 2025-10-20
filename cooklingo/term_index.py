"""
In-memory term index for CookLingo.
Provides fast lookups to prevent duplicate processing.
"""

from typing import Set, Dict, Any, List, Optional
from .database import get_database
from .utils import normalize_term


class TermIndex:
    """
    In-memory index of all terms for fast duplicate detection.

    Loads all term keys into memory as a set for O(1) lookups.
    """

    def __init__(self, db=None):
        """
        Initialize term index.

        Args:
            db: Database instance (uses global if None)
        """
        self.db = db or get_database()
        self.memory_index: Set[str] = set()
        self._loaded = False

    def load_from_database(self) -> int:
        """
        Load all terms from database into memory.

        Returns:
            Number of terms loaded
        """
        sql = "SELECT term_key FROM term_index"
        results = self.db.execute_query(sql)

        self.memory_index.clear()
        for row in results:
            self.memory_index.add(row['term_key'])

        self._loaded = True
        return len(self.memory_index)

    def exists(self, term: str) -> bool:
        """
        Check if term exists (memory first, then DB).

        Args:
            term: Term to check (will be normalized)

        Returns:
            True if term exists, False otherwise
        """
        normalized = normalize_term(term)

        if not normalized:
            return False

        # Fast memory check
        if normalized in self.memory_index:
            return True

        # Not in memory - check database (might be new since load)
        sql = "SELECT COUNT(*) as count FROM term_index WHERE term_key = ?"
        results = self.db.execute_query(sql, (normalized,))

        exists_in_db = results[0]['count'] > 0 if results else False

        # If found in DB, add to memory for future lookups
        if exists_in_db:
            self.memory_index.add(normalized)

        return exists_in_db

    def add(self, term: str, term_id: int) -> bool:
        """
        Add term to index (both memory and database).

        Args:
            term: Term to add (will be normalized)
            term_id: ID of the term

        Returns:
            True if added successfully
        """
        normalized = normalize_term(term)

        if not normalized:
            return False

        try:
            # Add to database
            sql = """
                INSERT OR IGNORE INTO term_index 
                (term_key, term_id, has_russian, has_hebrew, is_complete)
                VALUES (?, ?, 0, 0, 0)
            """
            self.db.execute_insert(sql, (normalized, term_id))

            # Add to memory
            self.memory_index.add(normalized)

            return True

        except Exception as e:
            print(f"Error adding to index: {e}")
            return False

    def update_translation_status(
        self,
        term_id: int,
        language: str,
        has_translation: bool = True
    ) -> bool:
        """
        Update translation status flags.

        Args:
            term_id: Term ID
            language: Language code (ru, he)
            has_translation: Whether translation exists

        Returns:
            True if updated successfully
        """
        if language not in ['ru', 'he']:
            return False

        field = 'has_russian' if language == 'ru' else 'has_hebrew'
        value = 1 if has_translation else 0

        try:
            # Update flag
            sql = f"""
                UPDATE term_index 
                SET {field} = ?, last_updated = CURRENT_TIMESTAMP
                WHERE term_id = ?
            """
            self.db.execute_update(sql, (value, term_id))

            # Check if both languages are complete
            check_sql = """
                SELECT has_russian, has_hebrew 
                FROM term_index 
                WHERE term_id = ?
            """
            results = self.db.execute_query(check_sql, (term_id,))

            if results:
                has_both = results[0]['has_russian'] and results[0]['has_hebrew']

                if has_both:
                    # Mark as complete
                    complete_sql = """
                        UPDATE term_index 
                        SET is_complete = 1 
                        WHERE term_id = ?
                    """
                    self.db.execute_update(complete_sql, (term_id,))

            return True

        except Exception as e:
            print(f"Error updating translation status: {e}")
            return False

    def get_incomplete_terms(
        self,
        limit: int = 50,
        language: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get terms needing translation.

        Args:
            limit: Maximum number to return
            language: Specific language needed (ru, he, or None for any incomplete)

        Returns:
            List of incomplete terms with details
        """
        if language == 'ru':
            where_clause = "has_russian = 0"
        elif language == 'he':
            where_clause = "has_hebrew = 0"
        else:
            where_clause = "is_complete = 0"

        sql = f"""
            SELECT t.*, ti.has_russian, ti.has_hebrew, ti.is_complete
            FROM terms t
            JOIN term_index ti ON t.id = ti.term_id
            WHERE {where_clause}
            ORDER BY t.usage_frequency DESC, t.created_at ASC
            LIMIT ?
        """

        return self.db.execute_query(sql, (limit,))

    def get_stats(self) -> Dict[str, Any]:
        """
        Get term index statistics.

        Returns:
            Dictionary with statistics
        """
        # Total terms
        total_sql = "SELECT COUNT(*) as count FROM term_index"
        total = self.db.execute_query(total_sql)[0]['count']

        # Complete terms
        complete_sql = "SELECT COUNT(*) as count FROM term_index WHERE is_complete = 1"
        complete = self.db.execute_query(complete_sql)[0]['count']

        # Has Russian
        russian_sql = "SELECT COUNT(*) as count FROM term_index WHERE has_russian = 1"
        has_russian = self.db.execute_query(russian_sql)[0]['count']

        # Has Hebrew
        hebrew_sql = "SELECT COUNT(*) as count FROM term_index WHERE has_hebrew = 1"
        has_hebrew = self.db.execute_query(hebrew_sql)[0]['count']

        # Needs work
        needs_russian = total - has_russian
        needs_hebrew = total - has_hebrew

        # Calculate percentages
        complete_pct = (complete / total * 100) if total > 0 else 0
        russian_pct = (has_russian / total * 100) if total > 0 else 0
        hebrew_pct = (has_hebrew / total * 100) if total > 0 else 0

        # Memory index size
        memory_count = len(self.memory_index)
        memory_synced = memory_count == total

        return {
            'total_terms': total,
            'complete_terms': complete,
            'complete_percentage': round(complete_pct, 1),
            'has_russian': has_russian,
            'has_hebrew': has_hebrew,
            'russian_percentage': round(russian_pct, 1),
            'hebrew_percentage': round(hebrew_pct, 1),
            'needs_russian': needs_russian,
            'needs_hebrew': needs_hebrew,
            'memory_index_size': memory_count,
            'memory_synced': memory_synced
        }

    def refresh(self) -> int:
        """
        Reload memory index from database.

        Returns:
            Number of terms loaded
        """
        return self.load_from_database()

    def rebuild_from_terms(self) -> int:
        """
        Rebuild entire term_index table from terms and translations.

        Returns:
            Number of entries rebuilt
        """
        try:
            # Clear existing index
            self.db.execute_update("DELETE FROM term_index")

            # Get all terms
            terms_sql = "SELECT id, term_english_normalized FROM terms"
            terms = self.db.execute_query(terms_sql)

            # For each term, check translations and insert into index
            for term in terms:
                term_id = term['id']
                term_key = term['term_english_normalized']

                # Check for Russian translation
                russian_sql = "SELECT COUNT(*) as count FROM translations WHERE term_id = ? AND language_code = 'ru'"
                has_russian = self.db.execute_query(
                    russian_sql, (term_id,))[0]['count'] > 0

                # Check for Hebrew translation
                hebrew_sql = "SELECT COUNT(*) as count FROM translations WHERE term_id = ? AND language_code = 'he'"
                has_hebrew = self.db.execute_query(
                    hebrew_sql, (term_id,))[0]['count'] > 0

                # Determine if complete
                is_complete = has_russian and has_hebrew

                # Insert into index
                insert_sql = """
                    INSERT INTO term_index 
                    (term_key, term_id, has_russian, has_hebrew, is_complete)
                    VALUES (?, ?, ?, ?, ?)
                """
                self.db.execute_insert(
                    insert_sql,
                    (term_key, term_id,
                     1 if has_russian else 0,
                     1 if has_hebrew else 0,
                     1 if is_complete else 0)
                )

            # Reload memory index
            count = self.load_from_database()

            return count

        except Exception as e:
            print(f"Error rebuilding index: {e}")
            return 0

    def get_terms_by_status(
        self,
        status: str = 'incomplete',
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Get terms by completion status.

        Args:
            status: 'complete', 'incomplete', 'needs_russian', 'needs_hebrew'
            limit: Maximum number to return

        Returns:
            List of terms
        """
        if status == 'complete':
            where = "ti.is_complete = 1"
        elif status == 'incomplete':
            where = "ti.is_complete = 0"
        elif status == 'needs_russian':
            where = "ti.has_russian = 0"
        elif status == 'needs_hebrew':
            where = "ti.has_hebrew = 0"
        else:
            where = "1=1"

        sql = f"""
            SELECT t.*, ti.has_russian, ti.has_hebrew, ti.is_complete
            FROM terms t
            JOIN term_index ti ON t.id = ti.term_id
            WHERE {where}
            ORDER BY t.created_at DESC
            LIMIT ?
        """

        return self.db.execute_query(sql, (limit,))

    def clear_memory(self):
        """Clear in-memory index (keeps database intact)."""
        self.memory_index.clear()
        self._loaded = False

    def is_loaded(self) -> bool:
        """Check if index is loaded into memory."""
        return self._loaded

    def size(self) -> int:
        """Get size of memory index."""
        return len(self.memory_index)


# Global index instance
_index = None


def get_term_index() -> TermIndex:
    """Get global term index instance."""
    global _index
    if _index is None:
        _index = TermIndex()
    return _index
