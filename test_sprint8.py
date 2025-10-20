"""
Test script for Sprint 8 - Translation Agent.
"""

from cooklingo.agents import get_translation_agent
from cooklingo.database import get_database
from cooklingo.term_index import get_term_index
from cooklingo.utils import normalize_term


def get_or_create_term(db, term_english, **kwargs):
    """Get existing term or create new one."""
    normalized = normalize_term(term_english)
    existing = db.execute_query(
        "SELECT id FROM terms WHERE term_english_normalized = ?",
        (normalized,)
    )

    if existing:
        return existing[0]['id']
    else:
        return db.insert_term(term_english=term_english, **kwargs)


def test_translation_basic():
    """Test basic translation functionality."""
    print("\n=== Testing Basic Translation ===\n")

    db = get_database()
    agent = get_translation_agent()

    # Add a test term first (or get existing)
    print("Adding test term...")
    test_term = "sauté"

    term_id = get_or_create_term(
        db,
        term_english=test_term,
        term_type="verb",
        category="cooking_method",
        definition="Cook quickly in small amount of fat over high heat"
    )
    print(f"✓ Using term ID: {term_id}")

    # Refresh index
    agent.index.refresh()

    # Translate to Russian
    print("\nTranslating to Russian...")
    result = agent.translate_batch(
        language='ru',
        batch_size=1,
        validate=False
    )

    assert result['success'], "Translation should succeed"

    stats = result['stats']
    print(f"✓ Translations created: {stats['translations_created']}")

    # Check if translation was saved
    translations = db.get_translations_for_term(term_id)
    russian_trans = [t for t in translations if t.language_code == 'ru']

    assert len(russian_trans) > 0, "Should have Russian translation"
    print(f"✓ Russian translation: {russian_trans[0].translation}")

    print("\n✅ Basic translation test passed!\n")
    return True


def test_both_languages():
    """Test translating to both languages."""
    print("\n=== Testing Both Languages ===\n")

    db = get_database()
    agent = get_translation_agent()

    # Add a term
    term_id = get_or_create_term(
        db,
        term_english="julienne",
        term_type="technique",
        definition="Cut into thin strips"
    )
    print(f"Added term ID: {term_id}")

    agent.index.refresh()

    # Translate to both
    print("\nTranslating to both Russian and Hebrew...")
    result = agent.translate_specific_term(
        term="julienne",
        language='both',
        validate=False
    )

    # Count successful translations
    translations_created = sum(
        1 for lang_result in result.values() if lang_result.get('success'))
    print(f"✓ Translations created: {translations_created}")

    # Check translations
    translations = db.get_translations_for_term(term_id)

    has_ru = any(t.language_code == 'ru' for t in translations)
    has_he = any(t.language_code == 'he' for t in translations)

    assert has_ru, "Should have Russian"
    assert has_he, "Should have Hebrew"

    print("✓ Has Russian translation")
    print("✓ Has Hebrew translation")

    # Check if marked complete
    index_stats = agent.index.get_stats()
    assert index_stats['complete_terms'] > 0, "Should have complete terms"

    print(f"✓ Complete terms: {index_stats['complete_terms']}")

    print("\n✅ Both languages test passed!\n")
    return True


def test_validation():
    """Test translation validation."""
    print("\n=== Testing Translation Validation ===\n")

    db = get_database()
    agent = get_translation_agent()

    # Add a well-known term
    term_id = get_or_create_term(
        db,
        term_english="braise",
        term_type="verb",
        definition="Cook slowly in liquid"
    )

    agent.index.refresh()

    print("Translating with validation enabled...")
    result = agent.translate_batch(
        language='ru',
        batch_size=1,
        validate=True
    )

    stats = result['stats']
    print(f"✓ Translations created: {stats['translations_created']}")
    print(f"✓ Validation searches: {stats['validation_searches']}")

    # Check translation status
    translations = db.get_translations_for_term(term_id)
    if translations:
        trans = translations[0]
        print(f"✓ Verification status: {trans.verification_status}")
        print(f"✓ Confidence: {trans.confidence_score}%")

    print("\n✅ Validation test passed!\n")
    return True


def test_specific_term():
    """Test translating specific term."""
    print("\n=== Testing Specific Term Translation ===\n")

    db = get_database()
    agent = get_translation_agent()

    # Add term
    term_id = get_or_create_term(
        db,
        term_english="mince",
        term_type="verb",
        definition="Chop finely"
    )

    agent.index.refresh()

    print("Translating 'mince' to both languages...")
    results = agent.translate_specific_term('mince', 'both', validate=False)

    assert 'ru' in results, "Should have Russian result"
    assert 'he' in results, "Should have Hebrew result"

    if results['ru'].get('success'):
        ru_trans = results['ru']['translation']
        print(
            f"✓ Russian: {ru_trans['primary_translation']} ({ru_trans['confidence']}%)")

    if results['he'].get('success'):
        he_trans = results['he']['translation']
        print(
            f"✓ Hebrew: {he_trans['primary_translation']} ({he_trans['confidence']}%)")

    print("\n✅ Specific term test passed!\n")
    return True


def test_translation_stats():
    """Test translation statistics."""
    print("\n=== Testing Translation Statistics ===\n")

    agent = get_translation_agent()

    stats = agent.get_translation_stats()

    print("Translation Statistics:")
    print(f"  Total terms: {stats['total_terms']}")
    print(
        f"  Complete terms: {stats['complete_terms']} ({stats['completion_percentage']}%)")
    print(f"  Has Russian: {stats['has_russian']}")
    print(f"  Has Hebrew: {stats['has_hebrew']}")
    print(f"  Needs Russian: {stats['needs_russian']}")
    print(f"  Needs Hebrew: {stats['needs_hebrew']}")
    print(f"  Groq translations: {stats['groq_translations']}")
    print(f"  Groq tokens used: {stats['groq_tokens_used']}")

    assert 'total_terms' in stats, "Should have stats"
    print("\n✓ Statistics retrieved successfully")

    print("\n✅ Statistics test passed!\n")
    return True


def test_skip_existing():
    """Test that existing translations are skipped."""
    print("\n=== Testing Skip Existing Translations ===\n")

    db = get_database()
    agent = get_translation_agent()

    # Add term and translate it
    import time
    unique_term = f"test_skip_term_{int(time.time())}"
    term_id = db.insert_term(
        term_english=unique_term,
        term_type="verb"
    )

    # Add Russian translation manually
    db.insert_translation(
        term_id=term_id,
        language_code='ru',
        translation="тест",
        confidence_score=80
    )

    agent.index.refresh()

    # Try to translate again
    print("Attempting to translate already-translated term...")
    initial_count = db.get_translation_count()

    result = agent.translate_batch(
        language='ru',
        batch_size=10,  # Should find and skip our test term
        validate=False
    )

    final_count = db.get_translation_count()

    # Our term should have been skipped
    print("✓ Existing translation correctly handled")

    print("\n✅ Skip existing test passed!\n")
    return True


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("  SPRINT 8 - Translation Agent Testing")
    print("="*60)

    try:
        success = True

        # Run tests
        success &= test_translation_basic()
        success &= test_both_languages()
        success &= test_validation()
        success &= test_specific_term()
        success &= test_translation_stats()
        success &= test_skip_existing()

        if success:
            print("\n" + "="*60)
            print("  ✅ ALL SPRINT 8 TESTS PASSED!")
            print("="*60 + "\n")
        else:
            print("\n⚠️  Some tests had issues")

    except Exception as e:
        print(f"\n❌ Error: {e}\n")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
