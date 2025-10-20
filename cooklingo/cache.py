
"""
Search cache management for CookLingo.
Implements intelligent caching with expiration to minimize API calls.
"""

import json
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from .database import get_database
from .utils import generate_hash


class SearchCache:
    """Manages search result caching with automatic expiration."""

    def __init__(self, db=None, default_ttl_hours: int = 4):
        """
        Initialize search cache.

        Args:
            db: Database instance (uses global if None)
            default_ttl_hours: Default time-to-live in hours
        """
        self.db = db or get_database()
        self.default_ttl_hours = default_ttl_hours

        # Statistics tracking
        self.stats = {
            'hits': 0,
            'misses': 0,
            'inserts': 0
        }

    def get_cached_search(self, query: str) -> Optional[Dict[str, Any]]:
        """
        Get cached search results if valid.

        Args:
            query: Search query

        Returns:
            Cached results dictionary or None if not found/expired
        """
        query_hash = generate_hash(query)

        # Query cache table
        sql = """
            SELECT * FROM search_cache 
            WHERE query_hash = ? AND expires_at > CURRENT_TIMESTAMP
        """

        results = self.db.execute_query(sql, (query_hash,))

        if results:
            # Cache hit!
            self.stats['hits'] += 1

            entry = results[0]

            # Parse JSON results
            if entry.get('results_json'):
                try:
                    return json.loads(entry['results_json'])
                except json.JSONDecodeError:
                    # Invalid JSON, treat as miss
                    self.stats['misses'] += 1
                    return None

            return None

        # Cache miss
        self.stats['misses'] += 1
        return None

    def cache_search(
        self,
        query: str,
        results: Dict[str, Any],
        search_type: str = 'term_research',
        ttl_hours: Optional[int] = None,
        was_useful: bool = False
    ) -> bool:
        """
        Store search results in cache.

        Args:
            query: Search query
            results: Search results to cache
            search_type: Type of search (term_research, translation_validation, context_search)
            ttl_hours: Time-to-live in hours (uses default if None)
            was_useful: Whether results were useful

        Returns:
            True if cached successfully
        """
        try:
            query_hash = generate_hash(query)
            ttl = ttl_hours or self.default_ttl_hours

            # Calculate expiration time
            expires_at = datetime.now() + timedelta(hours=ttl)

            # Convert results to JSON
            results_json = json.dumps(results)

            # Count results
            result_count = 0
            if isinstance(results, dict):
                if 'web' in results and 'results' in results['web']:
                    result_count = len(results['web']['results'])
                elif 'results' in results:
                    result_count = len(results['results'])

            # Insert or replace
            sql = """
                INSERT OR REPLACE INTO search_cache 
                (query_hash, search_query, search_type, results_json, 
                 expires_at, result_count, was_useful)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """

            self.db.execute_insert(
                sql,
                (query_hash, query, search_type, results_json,
                 expires_at.isoformat(), result_count, 1 if was_useful else 0)
            )

            self.stats['inserts'] += 1
            return True

        except Exception as e:
            print(f"Error caching search: {e}")
            return False

    def is_cache_valid(self, query: str) -> bool:
        """
        Check if cache entry exists and is valid.

        Args:
            query: Search query

        Returns:
            True if valid cache exists
        """
        return self.get_cached_search(query) is not None

    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.

        Returns:
            Dictionary with cache statistics
        """
        # Database statistics
        sql_total = "SELECT COUNT(*) as count FROM search_cache"
        sql_valid = "SELECT COUNT(*) as count FROM search_cache WHERE expires_at > CURRENT_TIMESTAMP"
        sql_expired = "SELECT COUNT(*) as count FROM search_cache WHERE expires_at <= CURRENT_TIMESTAMP"

        total_entries = self.db.execute_query(sql_total)[0]['count']
        valid_entries = self.db.execute_query(sql_valid)[0]['count']
        expired_entries = self.db.execute_query(sql_expired)[0]['count']

        # Calculate hit rate
        total_requests = self.stats['hits'] + self.stats['misses']
        hit_rate = (self.stats['hits'] / total_requests *
                    100) if total_requests > 0 else 0

        # Get cache size (approximate)
        sql_size = "SELECT SUM(LENGTH(results_json)) as size FROM search_cache"
        size_result = self.db.execute_query(sql_size)
        size_bytes = size_result[0]['size'] or 0
        size_mb = size_bytes / (1024 * 1024)

        # Get breakdown by search type
        sql_by_type = """
            SELECT search_type, COUNT(*) as count 
            FROM search_cache 
            WHERE expires_at > CURRENT_TIMESTAMP
            GROUP BY search_type
        """
        by_type = self.db.execute_query(sql_by_type)

        type_breakdown = {row['search_type']: row['count'] for row in by_type}

        return {
            'total_entries': total_entries,
            'valid_entries': valid_entries,
            'expired_entries': expired_entries,
            'size_mb': round(size_mb, 2),
            'session_stats': {
                'hits': self.stats['hits'],
                'misses': self.stats['misses'],
                'inserts': self.stats['inserts'],
                'hit_rate': round(hit_rate, 1)
            },
            'by_type': type_breakdown
        }

    def clear_cache(self, older_than_hours: Optional[int] = None, search_type: Optional[str] = None) -> int:
        """
        Clear cache entries.

        Args:
            older_than_hours: Clear entries older than N hours (None = all)
            search_type: Clear only specific search type (None = all types)

        Returns:
            Number of entries deleted
        """
        if older_than_hours is not None:
            # Clear entries older than specified hours
            cutoff_time = datetime.now() - timedelta(hours=older_than_hours)

            if search_type:
                sql = "DELETE FROM search_cache WHERE searched_at < ? AND search_type = ?"
                deleted = self.db.execute_update(
                    sql, (cutoff_time.isoformat(), search_type))
            else:
                sql = "DELETE FROM search_cache WHERE searched_at < ?"
                deleted = self.db.execute_update(
                    sql, (cutoff_time.isoformat(),))
        else:
            # Clear all or by type
            if search_type:
                sql = "DELETE FROM search_cache WHERE search_type = ?"
                deleted = self.db.execute_update(sql, (search_type,))
            else:
                sql = "DELETE FROM search_cache"
                deleted = self.db.execute_update(sql)

        return deleted

    def cleanup_expired(self) -> int:
        """
        Remove expired cache entries.

        Returns:
            Number of entries deleted
        """
        sql = "DELETE FROM search_cache WHERE expires_at <= CURRENT_TIMESTAMP"
        deleted = self.db.execute_update(sql)
        return deleted

    def extend_cache_ttl(self, query: str, additional_hours: int) -> bool:
        """
        Extend expiration time for a cached query.

        Args:
            query: Search query
            additional_hours: Hours to add to expiration

        Returns:
            True if extended successfully
        """
        query_hash = generate_hash(query)

        sql = """
            UPDATE search_cache 
            SET expires_at = datetime(expires_at, '+' || ? || ' hours')
            WHERE query_hash = ?
        """

        updated = self.db.execute_update(sql, (additional_hours, query_hash))
        return updated > 0

    def get_recent_searches(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get recent search queries.

        Args:
            limit: Maximum number to return

        Returns:
            List of recent searches
        """
        sql = """
            SELECT search_query, search_type, searched_at, result_count, was_useful
            FROM search_cache
            ORDER BY searched_at DESC
            LIMIT ?
        """

        return self.db.execute_query(sql, (limit,))

    def mark_useful(self, query: str, useful: bool = True) -> bool:
        """
        Mark a cached search as useful or not.

        Args:
            query: Search query
            useful: Whether it was useful

        Returns:
            True if updated
        """
        query_hash = generate_hash(query)

        sql = "UPDATE search_cache SET was_useful = ? WHERE query_hash = ?"
        updated = self.db.execute_update(sql, (1 if useful else 0, query_hash))

        return updated > 0

    def get_cache_efficiency(self) -> Dict[str, Any]:
        """
        Calculate cache efficiency metrics.

        Returns:
            Dictionary with efficiency metrics
        """
        stats = self.get_cache_stats()

        total_requests = stats['session_stats']['hits'] + \
            stats['session_stats']['misses']

        # Calculate valid cache ratio regardless of requests
        valid_ratio = (stats['valid_entries'] / stats['total_entries']
                       * 100) if stats['total_entries'] > 0 else 0

        if total_requests == 0:
            return {
                'hit_rate': 0,
                'api_calls_saved': 0,
                'efficiency_score': 0,
                'valid_cache_ratio': round(valid_ratio, 1)
            }

        hit_rate = stats['session_stats']['hit_rate']
        api_calls_saved = stats['session_stats']['hits']

        # Calculate efficiency score (higher is better)
        # Based on: hit rate, valid entries ratio, useful searches
        efficiency_score = (hit_rate * 0.7 + valid_ratio * 0.3)

        return {
            'hit_rate': round(hit_rate, 1),
            'api_calls_saved': api_calls_saved,
            'efficiency_score': round(efficiency_score, 1),
            'valid_cache_ratio': round(valid_ratio, 1)
        }

    def reset_session_stats(self):
        """Reset session statistics."""
        self.stats = {
            'hits': 0,
            'misses': 0,
            'inserts': 0
        }


# Global cache instance
_cache = None


def get_cache() -> SearchCache:
    """Get global cache instance."""
    global _cache
    if _cache is None:
        from .config import get_config
        config = get_config()
        _cache = SearchCache(default_ttl_hours=config.cache_ttl_hours)
    return _cache
