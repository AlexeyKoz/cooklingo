"""
Full end-to-end test: Research + Translate workflow.
"""

from cooklingo.agents import get_research_agent, get_translation_agent
from cooklingo.term_index import get_term_index


def test_full_workflow():
    """Test complete workflow from research to translation."""
    print("\n" + "="*60)
    print("  FULL END-TO-END WORKFLOW TEST")
    print("="*60 + "\n")

    # Step 1: Research
    print("STEP 1: Research new cooking terms")
    print("-" * 40)

    research_agent = get_research_agent()

    research_result = research_agent.discover_terms(
        search_topics=["baking techniques"],
        batch_size=5
    )

    print(f"✓ Discovered {len(research_result['new_terms'])} new terms")
    if research_result['new_terms']:
        print(f"  Terms: {', '.join(research_result['new_terms'][:5])}")

    # Step 2: Translate to Russian
    print("\nSTEP 2: Translate to Russian")
    print("-" * 40)

    translation_agent = get_translation_agent()

    ru_result = translation_agent.translate_batch(
        language='ru',
        batch_size=5,
        validate=False  # Skip validation for speed
    )

    print(
        f"✓ Created {ru_result['stats']['translations_created']} Russian translations")

    # Step 3: Translate to Hebrew
    print("\nSTEP 3: Translate to Hebrew")
    print("-" * 40)

    he_result = translation_agent.translate_batch(
        language='he',
        batch_size=5,
        validate=False
    )

    print(
        f"✓ Created {he_result['stats']['translations_created']} Hebrew translations")

    # Step 4: Check completion
    print("\nSTEP 4: Check completion status")
    print("-" * 40)

    index = get_term_index()
    stats = index.get_stats()

    print(f"✓ Total terms: {stats['total_terms']}")
    print(
        f"✓ Complete terms: {stats['complete_terms']} ({stats.get('complete_percentage', 0)}%)")
    print(f"✓ Russian coverage: {stats.get('russian_percentage', 0)}%")
    print(f"✓ Hebrew coverage: {stats.get('hebrew_percentage', 0)}%")

    print("\n" + "="*60)
    print("  ✅ FULL WORKFLOW COMPLETE!")
    print("="*60 + "\n")


if __name__ == '__main__':
    test_full_workflow()
