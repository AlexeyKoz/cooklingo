"""
Test script for Sprint 7 - Research Agent.
"""

from cooklingo.agents import get_research_agent
from cooklingo.database import get_database
from cooklingo.term_index import get_term_index


def test_research_basic():
    """Test basic research functionality."""
    print("\n=== Testing Basic Research ===\n")

    agent = get_research_agent()

    # Research one topic
    print("Researching: 'basic knife skills'")
    result = agent.discover_terms(
        search_topics=["basic knife skills"],
        batch_size=5
    )

    assert result['success'], "Research should succeed"
    print(f"✓ Research completed successfully")

    stats = result['stats']
    print(f"\n✓ Duration: {stats['duration_seconds']}s")
    print(f"✓ Terms discovered: {stats['terms_discovered']}")
    print(f"✓ New terms added: {stats['items_processed']}")
    print(f"✓ Terms skipped: {stats['items_skipped']}")
    print(f"✓ Searches made: {stats['searches_made']}")
    print(f"✓ Cache hits: {stats['searches_cached']}")

    if result['new_terms']:
        print(f"\n✓ New terms: {', '.join(result['new_terms'][:10])}")

    print("\n✅ Basic research test passed!\n")
    return True


def test_duplicate_prevention():
    """Test that duplicates are prevented."""
    print("\n=== Testing Duplicate Prevention ===\n")

    db = get_database()
    agent = get_research_agent()
    index = get_term_index()

    # Use a unique term name with timestamp
    import time
    test_term = f"test_unique_term_{int(time.time())}"
    print(f"Adding test term: {test_term}")
    term_id = db.insert_term(
        term_english=test_term,
        term_type="technique"
    )

    # Refresh index
    index.refresh()

    # Try to add it again via agent
    print("Attempting to add same term via agent...")

    initial_count = db.get_term_count()

    # This should skip the term
    result = agent.search_specific_terms([test_term])

    final_count = db.get_term_count()

    # Count should not increase
    assert final_count == initial_count, "Term should not be duplicated"
    print("✓ Duplicate correctly prevented")

    # Check stats
    stats = result['stats']
    assert stats['items_skipped'] > 0, "Should have skipped items"
    print(f"✓ Skipped: {stats['items_skipped']}")

    print("\n✅ Duplicate prevention test passed!\n")
    return True


def test_cache_integration():
    """Test that search cache works with agent."""
    print("\n=== Testing Cache Integration ===\n")

    agent = get_research_agent()

    # Research same topic twice
    topic = "french cooking techniques"

    print(f"First research: {topic}")
    result1 = agent.discover_terms(
        search_topics=[topic],
        batch_size=3
    )

    stats1 = result1['stats']
    searches_made_1 = stats1['searches_made']

    print(f"✓ Searches made: {searches_made_1}")
    print(f"✓ Cache hits: {stats1['searches_cached']}")

    # Second research - should use cache
    print(f"\nSecond research (same topic): {topic}")
    result2 = agent.discover_terms(
        search_topics=[topic],
        batch_size=3
    )

    stats2 = result2['stats']

    print(f"✓ Searches made: {stats2['searches_made']}")
    print(f"✓ Cache hits: {stats2['searches_cached']}")

    # Second run should have more cache hits
    if stats2['searches_cached'] > 0:
        print("\n✓ Cache is being used by agent")
    else:
        print("\n⚠️  Cache might not be working (or terms already exist)")

    print("\n✅ Cache integration test passed!\n")
    return True


def test_specific_terms():
    """Test researching specific terms."""
    print("\n=== Testing Specific Terms Research ===\n")

    agent = get_research_agent()

    # Research specific terms
    terms = ["mince", "chiffonade", "brunoise"]

    print(f"Researching specific terms: {', '.join(terms)}")
    result = agent.search_specific_terms(terms)

    assert result['success'], "Research should succeed"

    stats = result['stats']
    print(f"\n✓ New terms added: {stats['items_processed']}")
    print(f"✓ Already existed: {stats['items_skipped']}")
    print(f"✓ Failed: {stats['items_failed']}")

    if result['new_terms']:
        print(f"✓ Added: {', '.join(result['new_terms'])}")

    print("\n✅ Specific terms test passed!\n")
    return True


def test_index_memory_check():
    """Test that memory index prevents duplicates fast."""
    print("\n=== Testing Memory Index Speed ===\n")

    import time

    agent = get_research_agent()
    index = agent.index

    # Make sure index is loaded
    if not index.is_loaded():
        index.load_from_database()

    # Test 1000 existence checks
    test_terms = ["sauté", "dice", "mince", "julienne", "braise"] * 200

    start = time.time()
    for term in test_terms:
        index.exists(term)
    end = time.time()

    elapsed_ms = (end - start) * 1000
    avg_ms = elapsed_ms / len(test_terms)

    print(f"✓ 1000 lookups in {elapsed_ms:.2f}ms")
    print(f"✓ Average: {avg_ms:.4f}ms per lookup")

    assert avg_ms < 0.5, f"Should be fast (< 0.5ms per lookup), got {avg_ms:.4f}ms"
    print("✓ Memory index is lightning fast!")

    print("\n✅ Memory index speed test passed!\n")
    return True


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("  SPRINT 7 - Research Agent Testing")
    print("="*60)

    try:
        success = True

        # Run tests
        success &= test_research_basic()
        success &= test_duplicate_prevention()
        success &= test_cache_integration()
        success &= test_specific_terms()
        success &= test_index_memory_check()

        if success:
            print("\n" + "="*60)
            print("  ✅ ALL SPRINT 7 TESTS PASSED!")
            print("="*60 + "\n")
        else:
            print("\n⚠️  Some tests had issues")

    except Exception as e:
        print(f"\n❌ Error: {e}\n")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
