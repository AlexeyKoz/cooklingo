"""
Quick test script to verify Gemini integration.
Run this after setting up your GEMINI_API_KEY in .env
"""

import os
from dotenv import load_dotenv

# Load environment
load_dotenv()


def test_gemini_connection():
    """Test if Gemini API key is configured and working."""
    print("=" * 60)
    print("CookLingo - Gemini Integration Test")
    print("=" * 60)

    # Check API key
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key:
        print("\n❌ ERROR: GEMINI_API_KEY not found in .env file")
        print("\nPlease:")
        print("1. Get your API key from https://makersuite.google.com/app/apikey")
        print("2. Add it to your .env file:")
        print("   GEMINI_API_KEY=your_key_here")
        return False

    print(f"\n✓ API Key found: {api_key[:10]}...")

    # Try importing Gemini service
    try:
        from cooklingo.services import get_gemini_service
        print("✓ Gemini service imported successfully")
    except ImportError as e:
        print(f"\n❌ ERROR: Failed to import Gemini service")
        print(f"   {e}")
        print("\nPlease run: pip install google-generativeai>=0.3.0")
        return False

    # Try initializing service
    try:
        service = get_gemini_service()
        print(f"✓ Gemini service initialized")
        print(f"  Model: {service.model_name}")
        print(f"  Temperature: {service.temperature}")
        print(f"  Max tokens: {service.max_tokens}")
    except Exception as e:
        print(f"\n❌ ERROR: Failed to initialize Gemini service")
        print(f"   {e}")
        return False

    # Try a simple translation
    print("\n" + "=" * 60)
    print("Testing translation: 'bake' -> Russian")
    print("=" * 60)

    try:
        result = service.translate_term(
            term="bake",
            definition="To cook food using dry heat in an oven",
            target_language="ru"
        )

        if result:
            print(f"\n✓ Translation successful!")
            print(f"  Term: bake")
            print(f"  Russian: {result['primary_translation']}")
            print(f"  Transliteration: {result.get('transliteration', 'N/A')}")
            print(f"  Confidence: {result['confidence']}%")
            print(
                f"  Alternatives: {', '.join(result.get('alternatives', []))}")
            if result.get('usage_notes'):
                print(f"  Notes: {result['usage_notes']}")
        else:
            print("\n❌ Translation returned None")
            return False

    except Exception as e:
        print(f"\n❌ ERROR: Translation failed")
        print(f"   {e}")
        return False

    print("\n" + "=" * 60)
    print("✅ ALL TESTS PASSED!")
    print("=" * 60)
    print("\nGemini integration is working correctly!")
    print("\nYou can now use:")
    print("  python -m cooklingo.main translate 'your_term' -l ru")
    print("  python -m cooklingo.main batch-run -l ru -b 5")
    print("\n")

    return True


if __name__ == "__main__":
    import sys

    success = test_gemini_connection()
    sys.exit(0 if success else 1)
