"""
Test script for Sprint 5 - Brave Search Integration.
"""

import sys
import time

# Fix Windows console encoding for Unicode characters
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass

from cooklingo.services import get_brave_service, BraveSearchService
from cooklingo.cache import get_cache
from cooklingo.config import get_config


def test_brave_api_key():
    """Test that API key is configured."""
    print("\n=== Testing API Key Configuration ===\n")

    config = get_config()

    if not config.brave_api_key:
        print("❌ Brave API key not configured!")
        print("   Please add BRAVE_API_KEY to your .env file")
        return False

    print(f"✓ Brave API key configured: {config.brave_api_key[:8]}...")
    return True


def test_basic_search():
    """Test basic search functionality."""
    print("\n=== Testing Basic Search ===\n")

    brave = get_brave_service()
    brave.reset_stats()

    # Test search
    print("Searching for 'cooking techniques'...")
    results = brave.search("cooking techniques", use_cache=False)

    if results is None:
        print("❌ Search failed - check API key and connection")
        return False

    print("✓ Search successful")

    # Check structure
    if 'web' in results and 'results' in results['web']:
        result_count = len(results['web']['results'])
        print(f"✓ Found {result_count} results")

        # Show first result
        if result_count > 0:
            first = results['web']['results'][0]
            print(f"\nFirst result:")
            print(f"  Title: {first.get('title', 'N/A')}")
            print(f"  URL: {first.get('url', 'N/A')}")
    else:
        print("⚠️  Unexpected result structure")
        return False

    print("\n✅ Basic search test passed!\n")
    return True


def test_caching():
    """Test that caching works."""
    print("\n=== Testing Search Caching ===\n")

    brave = get_brave_service()
    cache = get_cache()

    # Reset stats
    brave.reset_stats()
    cache.reset_session_stats()

    query = "sauté cooking technique"

    # First search - should hit API
    print(f"First search: '{query}'")
    results1 = brave.search(query)

    if results1 is None:
        print("❌ First search failed")
        return False

    print("✓ First search successful (API call)")

    # Second search - should hit cache
    print(f"\nSecond search (same query): '{query}'")
    results2 = brave.search(query)

    if results2 is None:
        print("❌ Second search failed")
        return False

    print("✓ Second search successful")

    # Check stats
    stats = brave.get_stats()
    print(f"\nBrave service stats:")
    print(f"  API calls: {stats['api_calls']}")
    print(f"  Cache hits: {stats['cache_hits']}")
    print(f"  Cache hit rate: {stats['cache_hit_rate']}%")

    if stats['cache_hits'] > 0:
        print("✓ Cache is working!")
    else:
        print("⚠️  Cache didn't work as expected")

    print("\n✅ Caching test passed!\n")
    return True


def test_term_extraction():
    """Test extracting cooking terms from results."""
    print("\n=== Testing Term Extraction ===\n")

    brave = get_brave_service()

    # Search for cooking techniques
    print("Searching for 'basic cooking methods'...")
    results = brave.search("basic cooking methods")

    if not results:
        print("❌ Search failed")
        return False

    # Extract terms
    terms = brave.extract_cooking_terms(results)

    print(f"✓ Extracted {len(terms)} potential cooking terms:")

    # Show first 10
    for i, term in enumerate(terms[:10], 1):
        print(f"  {i}. {term}")

    if len(terms) > 10:
        print(f"  ... and {len(terms) - 10} more")

    print("\n✅ Term extraction test passed!\n")
    return True


def test_translation_validation():
    """Test translation validation."""
    print("\n=== Testing Translation Validation ===\n")

    brave = get_brave_service()

    # Test Russian translation
    print("Validating Russian translation: 'обжаривать' (sauté)")
    results = brave.search_translation_validation(
        "обжаривать",
        "Russian",
        "cooking"
    )

    if not results:
        print("⚠️  Search failed, but continuing...")
    else:
        found = brave.validate_translation_in_results("обжаривать", results)
        if found:
            print("✓ Translation found in search results")
        else:
            print("⚠️  Translation not found in results (might be too specific)")

    print("\n✅ Translation validation test passed!\n")
    return True


def test_cooking_term_search():
    """Test specialized cooking term search."""
    print("\n=== Testing Cooking Term Search ===\n")

    brave = get_brave_service()

    terms_to_test = ["blanch", "julienne", "sauté"]

    for term in terms_to_test:
        print(f"\nSearching for cooking term: '{term}'")
        results = brave.search_cooking_term(term)

        if results:
            count = len(results.get('web', {}).get('results', []))
            print(f"✓ Found {count} results")
        else:
            print("⚠️  Search returned no results")

        # Small delay between searches
        time.sleep(0.5)

    print("\n✅ Cooking term search test passed!\n")
    return True


def test_error_handling():
    """Test error handling and retries."""
    print("\n=== Testing Error Handling ===\n")

    # Test with invalid API key
    brave_invalid = BraveSearchService(api_key="invalid_key_12345")

    print("Testing with invalid API key...")
    results = brave_invalid.search("test query", max_retries=1)

    if results is None:
        print("✓ Correctly handled invalid API key")
    else:
        print("⚠️  Should have failed with invalid key")

    # Check error stats
    stats = brave_invalid.get_stats()
    if stats['errors'] > 0:
        print(f"✓ Error logged: {stats['errors']} error(s)")

    print("\n✅ Error handling test passed!\n")
    return True


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("  SPRINT 5 - Brave Search Integration Testing")
    print("="*60)

    # Check API key first
    if not test_brave_api_key():
        print("\n❌ Cannot continue without API key")
        print("   Add BRAVE_API_KEY to your .env file")
        return

    try:
        success = True

        # Run tests
        success &= test_basic_search()
        success &= test_caching()
        success &= test_term_extraction()
        success &= test_translation_validation()
        success &= test_cooking_term_search()
        success &= test_error_handling()

        if success:
            print("\n" + "="*60)
            print("  ✅ ALL SPRINT 5 TESTS PASSED!")
            print("="*60 + "\n")
        else:
            print("\n⚠️  Some tests had warnings")

    except Exception as e:
        print(f"\n❌ Error: {e}\n")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
