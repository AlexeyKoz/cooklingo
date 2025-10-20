
"""
Test script for Sprint 2 functionality.
"""

import sys
import os

# Fix Windows console encoding for Unicode characters
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass

from cooklingo.config import get_config
from cooklingo.database import get_database
from cooklingo.utils import (
    normalize_term,
    generate_hash,
    is_valid_term,
    detect_language,
    clean_definition,
    is_hebrew_text,
    is_russian_text
)
from cooklingo.models import Term, Translation


def test_text_utils():
    """Test text utility functions."""
    print("\n=== Testing Text Utils ===\n")

    # Test normalize_term
    assert normalize_term("  Sauté  ") == "sauté"
    assert normalize_term("DICE!") == "dice"
    print("✓ normalize_term works")

    # Test generate_hash
    hash1 = generate_hash("cooking techniques")
    hash2 = generate_hash("cooking techniques")
    assert hash1 == hash2
    print("✓ generate_hash works")

    # Test is_valid_term
    assert is_valid_term("sauté") == True
    assert is_valid_term("a") == False
    assert is_valid_term("") == False
    print("✓ is_valid_term works")

    # Test detect_language
    assert detect_language("sauté") == "en"
    assert detect_language("обжаривать") == "ru"
    assert detect_language("לטגן") == "he"
    print("✓ detect_language works")

    # Test clean_definition
    assert clean_definition("  Cook quickly  ") == "Cook quickly."
    print("✓ clean_definition works")

    # Test Hebrew/Russian detection
    assert is_hebrew_text("לטגן") == True
    assert is_russian_text("обжаривать") == True
    print("✓ Language detection works")

    print("\n✅ All text utils tests passed!\n")


def test_models():
    """Test data models."""
    print("\n=== Testing Models ===\n")

    # Test Term model
    term = Term(
        term_english="sauté",
        term_english_normalized="sauté",
        term_type="verb",
        category="heat_method"
    )
    term_dict = term.to_dict()
    term_restored = Term.from_dict(term_dict)
    assert term_restored.term_english == "sauté"
    print("✓ Term model works")

    # Test Translation model
    translation = Translation(
        term_id=1,
        language_code="ru",
        translation="обжаривать",
        confidence_score=85
    )
    trans_dict = translation.to_dict()
    trans_restored = Translation.from_dict(trans_dict)
    assert trans_restored.translation == "обжаривать"
    print("✓ Translation model works")

    print("\n✅ All model tests passed!\n")


def test_database_crud():
    """Test database CRUD operations."""
    print("\n=== Testing Database CRUD ===\n")

    db = get_database()

    # Test insert_term
    term_id = db.insert_term(
        term_english="braise",
        term_type="verb",
        category="heat_method",
        definition="Cook slowly in liquid",
        usage_frequency="medium",
        difficulty_level="intermediate",
        confidence_score=70
    )
    print(f"✓ Inserted term with ID: {term_id}")

    # Test get_term_by_id
    term = db.get_term_by_id(term_id)
    assert term is not None
    assert term.term_english == "braise"
    print(f"✓ Retrieved term: {term.term_english}")

    # Test get_term_by_normalized
    term2 = db.get_term_by_normalized("braise")
    assert term2 is not None
    assert term2.id == term_id
    print("✓ Retrieved term by normalized name")

    # Test term_exists
    exists = db.term_exists("braise")
    assert exists == True
    not_exists = db.term_exists("nonexistent")
    assert not_exists == False
    print("✓ term_exists works correctly")

    # Test insert_translation (Russian)
    trans_id_ru = db.insert_translation(
        term_id=term_id,
        language_code="ru",
        translation="тушить",
        verification_status="ai_generated",
        confidence_score=75
    )
    print(f"✓ Inserted Russian translation with ID: {trans_id_ru}")

    # Test insert_translation (Hebrew)
    trans_id_he = db.insert_translation(
        term_id=term_id,
        language_code="he",
        translation="לבשל באיטיות",
        verification_status="ai_generated",
        confidence_score=70
    )
    print(f"✓ Inserted Hebrew translation with ID: {trans_id_he}")

    # Test get_translations_for_term
    translations = db.get_translations_for_term(term_id)
    assert len(translations) == 2
    print(f"✓ Retrieved {len(translations)} translations")

    # Test counts
    term_count = db.get_term_count()
    translation_count = db.get_translation_count()
    complete_count = db.get_complete_term_count()

    print(f"✓ Total terms: {term_count}")
    print(f"✓ Total translations: {translation_count}")
    print(f"✓ Complete terms (both languages): {complete_count}")

    # Test update_term_verified
    db.update_term_verified(term_id, True)
    term_verified = db.get_term_by_id(term_id)
    assert term_verified.verified == True
    print("✓ Term verification update works")

    print("\n✅ All database CRUD tests passed!\n")


def main():
    """Run all tests."""
    print("\n" + "="*50)
    print("  SPRINT 2 - Testing")
    print("="*50)

    try:
        test_text_utils()
        test_models()
        test_database_crud()

        print("\n" + "="*50)
        print("  ✅ ALL SPRINT 2 TESTS PASSED!")
        print("="*50 + "\n")

    except AssertionError as e:
        print(f"\n❌ Test failed: {e}\n")
    except Exception as e:
        print(f"\n❌ Error: {e}\n")


if __name__ == '__main__':
    main()
