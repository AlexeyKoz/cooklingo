"""
End-to-end test: Add term and translate it.
"""

from cooklingo.database import get_database
from cooklingo.services import get_groq_service
from cooklingo.term_index import get_term_index


def test_full_workflow():
    """Test adding a term and translating it."""
    print("\n=== End-to-End Translation Workflow ===\n")

    db = get_database()
    groq = get_groq_service()
    index = get_term_index()

    # Add a new term
    term = "deglaze"
    definition = "Add liquid to a pan to loosen browned bits"

    print(f"1. Adding term: {term}")
    term_id = db.insert_term(
        term_english=term,
        term_type="technique",
        category="cooking_method",
        definition=definition
    )
    print(f"   ✓ Term ID: {term_id}")

    # Translate to Russian
    print(f"\n2. Translating to Russian...")
    ru_result = groq.translate_term(term, definition, 'ru')

    if ru_result:
        print(f"   ✓ Russian: {ru_result['primary_translation']}")

        # Save translation
        db.insert_translation(
            term_id=term_id,
            language_code='ru',
            translation=ru_result['primary_translation'],
            verification_status='ai_generated',
            confidence_score=ru_result['confidence']
        )
        print(f"   ✓ Saved to database")

    # Translate to Hebrew
    print(f"\n3. Translating to Hebrew...")
    he_result = groq.translate_term(term, definition, 'he')

    if he_result:
        print(f"   ✓ Hebrew: {he_result['primary_translation']}")

        # Save translation
        db.insert_translation(
            term_id=term_id,
            language_code='he',
            translation=he_result['primary_translation'],
            verification_status='ai_generated',
            confidence_score=he_result['confidence']
        )
        print(f"   ✓ Saved to database")

    # Verify in index
    print(f"\n4. Checking term index...")
    index.refresh()
    stats = index.get_stats()
    print(f"   ✓ Total terms: {stats['total_terms']}")
    print(f"   ✓ Complete terms: {stats['complete_terms']}")

    # Get translations from DB
    print(f"\n5. Retrieving saved translations...")
    translations = db.get_translations_for_term(term_id)
    print(f"   ✓ Found {len(translations)} translations")

    for trans in translations:
        print(
            f"   - {trans.language_code}: {trans.translation} (confidence: {trans.confidence_score}%)")

    print("\n✅ End-to-end workflow complete!\n")


if __name__ == '__main__':
    test_full_workflow()
