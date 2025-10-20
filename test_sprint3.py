"""
Test script for Sprint 3 - Cache System.
"""

import sys
import time
import json

# Fix Windows console encoding for Unicode characters
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass

from cooklingo.cache import get_cache
from cooklingo.database import get_database


def test_cache_basic():
    """Test basic cache operations."""
    print("\n=== Testing Basic Cache Operations ===\n")

    cache = get_cache()
    cache.reset_session_stats()

    # Test cache miss
    result = cache.get_cached_search("cooking techniques 101")
    assert result is None, "Should be cache miss"
    print("✓ Cache miss works correctly")

    # Test cache insert
    test_results = {
        'results': [
            {'title': 'Cooking Basics', 'url': 'http://example.com'},
            {'title': 'Advanced Techniques', 'url': 'http://example2.com'}
        ]
    }

    success = cache.cache_search(
        "cooking techniques 101",
        test_results,
        search_type='term_research',
        ttl_hours=4,
        was_useful=True
    )
    assert success, "Cache insert should succeed"
    print("✓ Cache insert works")

    # Test cache hit
    cached = cache.get_cached_search("cooking techniques 101")
    assert cached is not None, "Should be cache hit"
    assert 'results' in cached, "Should have results"
    assert len(cached['results']) == 2, "Should have 2 results"
    print("✓ Cache hit works correctly")

    # Test different query (miss)
    result2 = cache.get_cached_search("different query")
    assert result2 is None, "Different query should miss"
    print("✓ Different query correctly misses cache")

    print("\n✅ All basic cache tests passed!\n")


def test_cache_stats():
    """Test cache statistics."""
    print("\n=== Testing Cache Statistics ===\n")

    cache = get_cache()
    cache.reset_session_stats()

    # Add some test data
    for i in range(5):
        cache.cache_search(
            f"test query {i}",
            {'results': [f'result{i}']},
            search_type='term_research'
        )

    # Get some hits and misses
    cache.get_cached_search("test query 0")  # Hit
    cache.get_cached_search("test query 1")  # Hit
    cache.get_cached_search("nonexistent")   # Miss

    stats = cache.get_cache_stats()

    assert stats['total_entries'] >= 5, "Should have at least 5 entries"
    assert stats['session_stats']['hits'] == 2, "Should have 2 hits"
    assert stats['session_stats']['misses'] == 1, "Should have 1 miss"

    print(f"✓ Total entries: {stats['total_entries']}")
    print(f"✓ Valid entries: {stats['valid_entries']}")
    print(f"✓ Cache hits: {stats['session_stats']['hits']}")
    print(f"✓ Cache misses: {stats['session_stats']['misses']}")
    print(f"✓ Hit rate: {stats['session_stats']['hit_rate']}%")

    efficiency = cache.get_cache_efficiency()
    print(f"✓ Efficiency score: {efficiency['efficiency_score']}%")

    print("\n✅ All statistics tests passed!\n")


def test_cache_cleanup():
    """Test cache cleanup operations."""
    print("\n=== Testing Cache Cleanup ===\n")

    cache = get_cache()

    # Add some test entries
    for i in range(3):
        cache.cache_search(
            f"cleanup test {i}",
            {'results': []},
            search_type='term_research'
        )

    initial_count = cache.get_cache_stats()['total_entries']
    print(f"✓ Initial cache entries: {initial_count}")

    # Clear all cache
    deleted = cache.clear_cache()
    print(f"✓ Cleared {deleted} entries")

    remaining = cache.get_cache_stats()['total_entries']
    assert remaining == 0, "Cache should be empty"
    print("✓ Cache successfully cleared")

    print("\n✅ All cleanup tests passed!\n")


def test_cache_expiration():
    """Test cache expiration (simplified - checks structure)."""
    print("\n=== Testing Cache Expiration Structure ===\n")

    cache = get_cache()

    # Insert with very short TTL
    cache.cache_search(
        "short ttl test",
        {'results': ['test']},
        ttl_hours=0.001  # Very short (about 3.6 seconds)
    )

    # Immediately should be cached
    result = cache.get_cached_search("short ttl test")
    assert result is not None, "Should be immediately cached"
    print("✓ Entry cached with short TTL")

    # Check database for expiration time
    db = get_database()
    query = "SELECT expires_at, datetime('now') as now FROM search_cache ORDER BY id DESC LIMIT 1"
    rows = db.execute_query(query)

    if rows:
        print(f"✓ Expiration time set: {rows[0]['expires_at']}")
        print(f"✓ Current time: {rows[0]['now']}")

    # Cleanup expired (won't be expired yet, but tests the mechanism)
    deleted = cache.cleanup_expired()
    print(f"✓ Cleanup expired mechanism works (deleted: {deleted})")

    print("\n✅ Expiration structure tests passed!\n")


def test_cache_types():
    """Test different search types."""
    print("\n=== Testing Cache Search Types ===\n")

    cache = get_cache()

    types = ['term_research', 'translation_validation', 'context_search']

    for search_type in types:
        cache.cache_search(
            f"query for {search_type}",
            {'results': []},
            search_type=search_type
        )

    stats = cache.get_cache_stats()
    by_type = stats.get('by_type', {})

    print("✓ Cache entries by type:")
    for stype, count in by_type.items():
        print(f"  - {stype}: {count}")

    print("\n✅ Search type tests passed!\n")


def main():
    """Run all cache tests."""
    print("\n" + "="*50)
    print("  SPRINT 3 - Cache System Testing")
    print("="*50)

    try:
        test_cache_basic()
        test_cache_stats()
        test_cache_types()
        test_cache_expiration()
        test_cache_cleanup()

        print("\n" + "="*50)
        print("  ✅ ALL SPRINT 3 TESTS PASSED!")
        print("="*50 + "\n")

    except AssertionError as e:
        print(f"\n❌ Test failed: {e}\n")
    except Exception as e:
        print(f"\n❌ Error: {e}\n")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
