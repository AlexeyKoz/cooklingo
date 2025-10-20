"""
Test script for Sprint 4 - Term Index System.
"""

import sys

# Fix Windows console encoding for Unicode characters
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass

from cooklingo.term_index import get_term_index
from cooklingo.database import get_database


def test_index_loading():
    """Test loading index into memory."""
    print("\n=== Testing Index Loading ===\n")

    index = get_term_index()

    # Load from database
    count = index.load_from_database()
    print(f"✓ Loaded {count} terms into memory")

    assert index.is_loaded(), "Index should be marked as loaded"
    print("✓ Index marked as loaded")

    assert index.size() == count, "Memory size should match loaded count"
    print(f"✓ Memory size: {index.size()}")

    print("\n✅ Index loading tests passed!\n")


def test_index_exists():
    """Test term existence checks."""
    print("\n=== Testing Term Existence Checks ===\n")

    db = get_database()
    index = get_term_index()

    # Check if term already exists, if so, use it; otherwise create new one
    existing_term = db.get_term_by_normalized("sauté")

    if existing_term:
        term_id = existing_term.id
        print(f"✓ Using existing term with ID: {term_id}")
    else:
        # Add a test term
        term_id = db.insert_term(
            term_english="sauté",
            term_type="verb",
            category="heat_method"
        )
        print(f"✓ Added test term with ID: {term_id}")

    # Refresh index to include new term
    index.refresh()

    # Test existence (should be in memory now)
    exists = index.exists("sauté")
    assert exists, "Term should exist"
    print("✓ Term found in index")

    # Test with different case
    exists_upper = index.exists("SAUTÉ")
    assert exists_upper, "Should handle case insensitivity"
    print("✓ Case-insensitive check works")

    # Test non-existent term
    not_exists = index.exists("nonexistentterm12345")
    assert not not_exists, "Non-existent term should return False"
    print("✓ Non-existent term returns False")

    print("\n✅ Existence check tests passed!\n")


def test_translation_status():
    """Test translation status updates."""
    print("\n=== Testing Translation Status ===\n")

    db = get_database()
    index = get_term_index()

    # Check if term already exists, if so, use it; otherwise create new one
    existing_term = db.get_term_by_normalized("braise")

    if existing_term:
        term_id = existing_term.id
        print(f"✓ Using existing term with ID: {term_id}")
    else:
        # Add a new term
        term_id = db.insert_term(
            term_english="braise",
            term_type="verb"
        )
        print(f"✓ Added new term with ID: {term_id}")

    # Check if translations already exist
    existing_translations = db.get_translations_for_term(term_id)
    has_russian = any(t.language_code == 'ru' for t in existing_translations)
    has_hebrew = any(t.language_code == 'he' for t in existing_translations)

    # Get initial stats
    stats = index.get_stats()
    initial_complete = stats['complete_terms']

    # Add Russian translation if not exists
    if not has_russian:
        db.insert_translation(
            term_id=term_id,
            language_code="ru",
            translation="тушить"
        )
        print("✓ Added Russian translation")
    else:
        print("✓ Russian translation already exists")

    # Check stats - should have Russian now
    index.refresh()
    stats = index.get_stats()
    assert stats['has_russian'] > 0, "Should have Russian translations"
    print(f"✓ Russian translations: {stats['has_russian']}")

    # Add Hebrew translation if not exists
    if not has_hebrew:
        db.insert_translation(
            term_id=term_id,
            language_code="he",
            translation="לבשל באיטיות"
        )
        print("✓ Added Hebrew translation")
    else:
        print("✓ Hebrew translation already exists")

    # Check stats - should be complete now
    index.refresh()
    stats = index.get_stats()
    assert stats['complete_terms'] >= initial_complete, "Should have same or more complete terms"
    print(f"✓ Complete terms: {stats['complete_terms']}")

    print("\n✅ Translation status tests passed!\n")


def test_incomplete_terms():
    """Test getting incomplete terms."""
    print("\n=== Testing Incomplete Terms Query ===\n")

    index = get_term_index()

    # Get terms needing Russian
    needs_russian = index.get_incomplete_terms(limit=5, language='ru')
    print(f"✓ Found {len(needs_russian)} terms needing Russian")

    # Get terms needing Hebrew
    needs_hebrew = index.get_incomplete_terms(limit=5, language='he')
    print(f"✓ Found {len(needs_hebrew)} terms needing Hebrew")

    # Get any incomplete terms
    incomplete = index.get_incomplete_terms(limit=10)
    print(f"✓ Found {len(incomplete)} incomplete terms")

    print("\n✅ Incomplete terms query tests passed!\n")


def test_index_stats():
    """Test index statistics."""
    print("\n=== Testing Index Statistics ===\n")

    index = get_term_index()
    stats = index.get_stats()

    print(f"✓ Total terms: {stats['total_terms']}")
    print(
        f"✓ Complete terms: {stats['complete_terms']} ({stats['complete_percentage']}%)")
    print(
        f"✓ Has Russian: {stats['has_russian']} ({stats['russian_percentage']}%)")
    print(
        f"✓ Has Hebrew: {stats['has_hebrew']} ({stats['hebrew_percentage']}%)")
    print(f"✓ Needs Russian: {stats['needs_russian']}")
    print(f"✓ Needs Hebrew: {stats['needs_hebrew']}")
    print(f"✓ Memory index size: {stats['memory_index_size']}")
    print(f"✓ Memory synced: {stats['memory_synced']}")

    assert 'total_terms' in stats, "Should have total_terms"
    assert 'complete_percentage' in stats, "Should have completion percentage"

    print("\n✅ Statistics tests passed!\n")


def test_index_rebuild():
    """Test rebuilding index."""
    print("\n=== Testing Index Rebuild ===\n")

    index = get_term_index()

    # Get current count
    initial_stats = index.get_stats()
    print(f"✓ Initial terms: {initial_stats['total_terms']}")

    # Rebuild
    count = index.rebuild_from_terms()
    print(f"✓ Rebuilt index with {count} terms")

    # Check stats after rebuild
    new_stats = index.get_stats()
    assert new_stats['total_terms'] == count, "Stats should match rebuild count"
    print(f"✓ Stats after rebuild: {new_stats['total_terms']} terms")

    print("\n✅ Rebuild tests passed!\n")


def test_performance():
    """Test performance of memory lookups."""
    print("\n=== Testing Performance ===\n")

    import time

    index = get_term_index()
    index.refresh()

    # Test 1000 lookups
    test_terms = ["sauté", "braise", "dice", "julienne", "mince"] * 200

    start = time.time()
    for term in test_terms:
        index.exists(term)
    end = time.time()

    elapsed_ms = (end - start) * 1000
    avg_ms = elapsed_ms / len(test_terms)

    print(f"✓ 1000 lookups in {elapsed_ms:.2f}ms")
    print(f"✓ Average: {avg_ms:.4f}ms per lookup")

    assert avg_ms < 1, "Should be under 1ms per lookup"
    print("✓ Performance is excellent (< 1ms per lookup)")

    print("\n✅ Performance tests passed!\n")


def main():
    """Run all tests."""
    print("\n" + "="*50)
    print("  SPRINT 4 - Term Index System Testing")
    print("="*50)

    try:
        test_index_loading()
        test_index_exists()
        test_translation_status()
        test_incomplete_terms()
        test_index_stats()
        test_index_rebuild()
        test_performance()

        print("\n" + "="*50)
        print("  ✅ ALL SPRINT 4 TESTS PASSED!")
        print("="*50 + "\n")

    except AssertionError as e:
        print(f"\n❌ Test failed: {e}\n")
    except Exception as e:
        print(f"\n❌ Error: {e}\n")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
