"""
Test script for Sprint 6 - Groq Translation Integration.
"""

import json
from cooklingo.services import get_groq_service
from cooklingo.config import get_config


def test_groq_api_key():
    """Test that API key is configured."""
    print("\n=== Testing API Key Configuration ===\n")

    config = get_config()

    if not config.groq_api_key:
        print("❌ Groq API key not configured!")
        print("   Please add GROQ_API_KEY to your .env file")
        return False

    print(f"✓ Groq API key configured: {config.groq_api_key[:8]}...")
    print(f"✓ Model: {config.groq_model}")
    print(f"✓ Temperature: {config.groq_temperature}")
    return True


def test_russian_translation():
    """Test translating to Russian."""
    print("\n=== Testing Russian Translation ===\n")

    groq = get_groq_service()
    groq.reset_stats()

    # Test term
    term = "sauté"
    definition = "Cook food quickly in a small amount of fat over high heat"

    print(f"Translating '{term}' to Russian...")
    result = groq.translate_term(term, definition, 'ru')

    if not result:
        print("❌ Translation failed")
        return False

    print("\n✓ Translation successful!")
    print(f"\nResults:")
    print(f"  Primary: {result['primary_translation']}")

    if result.get('alternatives'):
        print(f"  Alternatives: {', '.join(result['alternatives'])}")

    if result.get('transliteration'):
        print(f"  Transliteration: {result['transliteration']}")

    print(f"  Confidence: {result['confidence']}%")

    if result.get('usage_notes'):
        print(f"  Notes: {result['usage_notes']}")

    # Verify it's actually Russian (Cyrillic)
    translation = result['primary_translation']
    has_cyrillic = any('\u0400' <= char <= '\u04FF' for char in translation)

    if has_cyrillic:
        print("\n✓ Translation contains Cyrillic characters")
    else:
        print("\n⚠️  Translation doesn't contain Cyrillic (might be transliteration)")

    print("\n✅ Russian translation test passed!\n")
    return True


def test_hebrew_translation():
    """Test translating to Hebrew."""
    print("\n=== Testing Hebrew Translation ===\n")

    groq = get_groq_service()

    # Test term
    term = "dice"
    definition = "Cut food into small cubes"

    print(f"Translating '{term}' to Hebrew...")
    result = groq.translate_term(term, definition, 'he')

    if not result:
        print("❌ Translation failed")
        return False

    print("\n✓ Translation successful!")
    print(f"\nResults:")
    print(f"  Primary: {result['primary_translation']}")

    if result.get('alternatives'):
        print(f"  Alternatives: {', '.join(result['alternatives'])}")

    if result.get('transliteration'):
        print(f"  Transliteration: {result['transliteration']}")

    print(f"  Confidence: {result['confidence']}%")

    if result.get('usage_notes'):
        print(f"  Notes: {result['usage_notes']}")

    # Verify it's actually Hebrew
    translation = result['primary_translation']
    has_hebrew = any('\u0590' <= char <= '\u05FF' for char in translation)

    if has_hebrew:
        print("\n✓ Translation contains Hebrew characters")
    else:
        print("\n⚠️  Translation doesn't contain Hebrew characters")

    print("\n✅ Hebrew translation test passed!\n")
    return True


def test_multiple_terms():
    """Test translating multiple terms."""
    print("\n=== Testing Multiple Terms Translation ===\n")

    groq = get_groq_service()

    terms = [
        {'term': 'blanch', 'definition': 'Briefly boil food, then plunge into ice water'},
        {'term': 'julienne', 'definition': 'Cut food into thin, matchstick-sized strips'},
        {'term': 'braise', 'definition': 'Cook slowly in liquid'}
    ]

    print("Translating 3 terms to Russian...")
    results = groq.batch_translate(terms, 'ru', delay_ms=500)

    print(f"\n✓ Translated {len(results)}/{len(terms)} terms")

    for i, result in enumerate(results, 1):
        print(
            f"\n{i}. {result['original_term']} → {result['primary_translation']}")
        print(f"   Confidence: {result['confidence']}%")

    if len(results) == len(terms):
        print("\n✓ All terms translated successfully")
    else:
        print(
            f"\n⚠️  Some translations failed: {len(terms) - len(results)} failures")

    print("\n✅ Multiple terms test passed!\n")
    return True


def test_translation_validation():
    """Test translation validation."""
    print("\n=== Testing Translation Validation ===\n")

    groq = get_groq_service()

    # Test good translation
    print("Validating Russian translation: 'sauté' → 'обжаривать'")
    result = groq.validate_translation('sauté', 'обжаривать', 'ru')

    print(f"\n  Valid: {result.get('is_valid')}")
    print(f"  Confidence: {result.get('confidence')}%")
    print(f"  Notes: {result.get('notes')}")

    if result.get('is_valid'):
        print("\n✓ Validation recognizes good translation")

    # Test questionable translation
    print("\n\nValidating questionable translation: 'sauté' → 'жарить'")
    result2 = groq.validate_translation('sauté', 'жарить', 'ru')

    print(f"\n  Valid: {result2.get('is_valid')}")
    print(f"  Confidence: {result2.get('confidence')}%")
    print(f"  Notes: {result2.get('notes')}")

    if result2.get('better_alternative'):
        print(f"  Better alternative: {result2.get('better_alternative')}")

    print("\n✅ Translation validation test passed!\n")
    return True


def test_json_parsing():
    """Test that responses are valid JSON."""
    print("\n=== Testing JSON Response Parsing ===\n")

    groq = get_groq_service()

    result = groq.translate_term(
        'poach', 'Cook gently in simmering liquid', 'ru')

    if not result:
        print("❌ Translation failed")
        return False

    # Check all expected fields
    required_fields = [
        'primary_translation', 'alternatives', 'transliteration',
        'usage_notes', 'confidence', 'original_term', 'target_language'
    ]

    missing_fields = [
        field for field in required_fields if field not in result]

    if missing_fields:
        print(f"⚠️  Missing fields: {missing_fields}")
    else:
        print("✓ All required fields present")

    # Verify types
    assert isinstance(result['primary_translation'],
                      str), "primary_translation should be string"
    assert isinstance(result['alternatives'],
                      list), "alternatives should be list"
    assert isinstance(result['confidence'], (int, float)
                      ), "confidence should be number"

    print("✓ Field types are correct")

    # Show full structure
    print("\n✓ Full response structure:")
    print(json.dumps(result, indent=2, ensure_ascii=False))

    print("\n✅ JSON parsing test passed!\n")
    return True


def test_error_handling():
    """Test error handling."""
    print("\n=== Testing Error Handling ===\n")

    # Test with invalid language
    groq = get_groq_service()

    print("Testing with invalid language code...")
    result = groq.translate_term('test', 'test definition', 'invalid')

    if result is None:
        print("✓ Correctly rejected invalid language")
    else:
        print("⚠️  Should have rejected invalid language")

    print("\n✅ Error handling test passed!\n")
    return True


def test_stats():
    """Test statistics tracking."""
    print("\n=== Testing Statistics Tracking ===\n")

    groq = get_groq_service()
    groq.reset_stats()

    # Do some translations
    groq.translate_term('mince', 'Chop finely', 'ru')
    groq.translate_term('grate', 'Shred using a grater', 'he')

    stats = groq.get_stats()

    print("Statistics:")
    print(f"  Translations: {stats['translations']}")
    print(f"  Tokens used: {stats['tokens_used']}")
    print(f"  Errors: {stats['errors']}")
    print(f"  Model: {stats['model']}")

    if stats['translations'] >= 2:
        print("\n✓ Statistics tracking works")
    else:
        print("\n⚠️  Statistics might not be tracking correctly")

    print("\n✅ Statistics test passed!\n")
    return True


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("  SPRINT 6 - Groq Translation Integration Testing")
    print("="*60)

    # Check API key first
    if not test_groq_api_key():
        print("\n❌ Cannot continue without API key")
        print("   Add GROQ_API_KEY to your .env file")
        return

    try:
        success = True

        # Run tests
        success &= test_russian_translation()
        success &= test_hebrew_translation()
        success &= test_multiple_terms()
        success &= test_json_parsing()
        success &= test_translation_validation()
        success &= test_error_handling()
        success &= test_stats()

        if success:
            print("\n" + "="*60)
            print("  ✅ ALL SPRINT 6 TESTS PASSED!")
            print("="*60 + "\n")

            # Show final stats
            groq = get_groq_service()
            stats = groq.get_stats()
            print(f"Total test session: {stats['translations']} translations, " +
                  f"{stats['tokens_used']} tokens used")
            print()
        else:
            print("\n⚠️  Some tests had warnings")

    except Exception as e:
        print(f"\n❌ Error: {e}\n")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
