"""
Translation Agent for CookLingo.
Translates cooking terms to Russian and Hebrew.
"""

from typing import List, Dict, Any, Optional
from .base_agent import BaseAgent
# Groq temporarily commented out
# from ..services import get_groq_service, get_brave_service
from ..services import get_gemini_service, get_brave_service
from ..term_index import get_term_index
from ..database import get_database


class TranslationAgent(BaseAgent):
    """
    Agent that translates cooking terms to target languages.

    Uses Gemini for AI translation and optionally Brave Search
    for validation.
    """

    def __init__(self, gemini_service=None, brave_service=None, term_index=None, db=None):
        """
        Initialize translation agent.

        Args:
            gemini_service: Gemini service (uses global if None)
            brave_service: Brave service (uses global if None)
            term_index: Term index (uses global if None)
            db: Database instance (uses global if None)
        """
        super().__init__("Translation Agent")

        self.gemini = gemini_service or get_gemini_service()
        self.brave = brave_service or get_brave_service()
        self.index = term_index or get_term_index()
        self.db = db or get_database()

        # Make sure index is loaded
        if not self.index.is_loaded():
            self.log("Loading term index into memory...")
            self.index.load_from_database()

        # Extended stats
        self.stats.update({
            'translations_created': 0,
            'translations_validated': 0,
            'validation_searches': 0,
            'gemini_tokens_used': 0,
            'terms_completed': 0  # Both languages
        })

    def translate_batch(
        self,
        language: str,
        batch_size: int = 50,
        validate: bool = True,
        min_confidence: int = 60
    ) -> Dict[str, Any]:
        """
        Translate batch of terms to target language.

        Args:
            language: Target language code (ru, he, or 'both')
            batch_size: Maximum terms to translate
            validate: Whether to validate with web search
            min_confidence: Minimum confidence to save translation

        Returns:
            Dictionary with results and statistics
        """
        self.start()
        self.reset_stats()

        # Handle 'both' language option
        if language == 'both':
            self.log("Translating to both Russian and Hebrew")

            # Translate Russian first
            self._translate_language(
                'ru', batch_size, validate, min_confidence)

            # Then Hebrew
            self._translate_language(
                'he', batch_size, validate, min_confidence)
        else:
            self._translate_language(
                language, batch_size, validate, min_confidence)

        self.finish()

        return {
            'success': True,
            'stats': self.get_stats()
        }

    def _translate_language(
        self,
        language: str,
        batch_size: int,
        validate: bool,
        min_confidence: int
    ):
        """
        Translate terms to specific language.

        Args:
            language: Language code (ru or he)
            batch_size: Batch size
            validate: Validate translations
            min_confidence: Minimum confidence
        """
        language_names = {'ru': 'Russian', 'he': 'Hebrew'}
        lang_name = language_names.get(language, language)

        self.log(f"Translating to {lang_name}")

        # Get terms needing this language
        terms = self.index.get_incomplete_terms(
            limit=batch_size, language=language)

        if not terms:
            self.log(f"No terms need {lang_name} translation", 'info')
            return

        self.log(f"Found {len(terms)} terms needing {lang_name}")

        # Translate each term
        for i, term_data in enumerate(terms, 1):
            self.log(
                f"[{i}/{len(terms)}] Translating: {term_data['term_english']}")

            success = self._translate_term(
                term_data,
                language,
                validate=validate,
                min_confidence=min_confidence
            )

            if success:
                self.stats['items_processed'] += 1
            else:
                self.stats['items_failed'] += 1

    def _translate_term(
        self,
        term_data: Dict[str, Any],
        language: str,
        validate: bool,
        min_confidence: int
    ) -> bool:
        """
        Translate a single term.

        Args:
            term_data: Term data from database
            language: Target language
            validate: Whether to validate
            min_confidence: Minimum confidence

        Returns:
            True if successful
        """
        term_id = term_data['id']
        term = term_data['term_english']
        definition = term_data.get('definition')

        try:
            # Translate with Gemini
            translation_result = self.gemini.translate_term(
                term=term,
                definition=definition,
                target_language=language
            )

            if not translation_result:
                self.log(f"Translation failed for: {term}", 'error')
                return False

            primary = translation_result['primary_translation']
            confidence = translation_result['confidence']

            self.log(f"  → {primary} (confidence: {confidence}%)")

            # Validate with web search if requested
            verification_status = 'ai_generated'

            if validate and confidence >= min_confidence:
                is_valid = self._validate_translation(primary, language, term)

                if is_valid:
                    verification_status = 'search_validated'
                    confidence = min(95, confidence + 10)  # Boost confidence
                    self.stats['translations_validated'] += 1
                    self.log(f"  ✓ Validated via web search")

            # Check if confidence meets minimum
            if confidence < min_confidence:
                self.log(
                    f"  ⚠ Confidence too low ({confidence}% < {min_confidence}%), skipping", 'warning')
                return False

            # Save translation
            self.db.insert_translation(
                term_id=term_id,
                language_code=language,
                translation=primary,
                verification_status=verification_status,
                alternative_translations=translation_result.get(
                    'alternatives'),
                cultural_notes=translation_result.get('usage_notes'),
                source='groq_ai',
                confidence_score=confidence
            )

            self.stats['translations_created'] += 1

            # Check if term is now complete
            if self._check_term_complete(term_id):
                self.stats['terms_completed'] += 1
                self.log(f"  ✓ Term complete (both languages)")

            return True

        except Exception as e:
            self.log(f"Error translating {term}: {e}", 'error')
            return False

    def _validate_translation(
        self,
        translation: str,
        language: str,
        original_term: str
    ) -> bool:
        """
        Validate translation using web search.

        Args:
            translation: Translation to validate
            language: Language code
            original_term: Original English term

        Returns:
            True if translation appears valid
        """
        language_names = {'ru': 'Russian', 'he': 'Hebrew'}
        lang_name = language_names.get(language, language)

        # Search for translation in cooking context
        search_query = f"{translation} cooking {lang_name}"

        try:
            results = self.brave.search(
                search_query, search_type='translation_validation')

            self.stats['validation_searches'] += 1

            if not results:
                return False

            # Check if translation appears in results
            found = self.brave.validate_translation_in_results(
                translation, results, threshold=1)

            return found

        except Exception as e:
            self.log(f"Validation search failed: {e}", 'warning')
            return False

    def _check_term_complete(self, term_id: int) -> bool:
        """
        Check if term has both languages translated.

        Args:
            term_id: Term ID

        Returns:
            True if complete
        """
        sql = """
            SELECT has_russian, has_hebrew
            FROM term_index
            WHERE term_id = ?
        """

        results = self.db.execute_query(sql, (term_id,))

        if results:
            return results[0]['has_russian'] and results[0]['has_hebrew']

        return False

    def translate_specific_term(
        self,
        term: str,
        language: str,
        validate: bool = True
    ) -> Dict[str, Any]:
        """
        Translate a specific term.

        Args:
            term: Term to translate
            language: Target language (ru, he, or 'both')
            validate: Whether to validate

        Returns:
            Translation result
        """
        from ..utils import normalize_term

        normalized = normalize_term(term)

        # Get term from database
        term_obj = self.db.get_term_by_normalized(normalized)

        if not term_obj:
            return {
                'success': False,
                'error': f"Term '{term}' not found in database"
            }

        # Translate
        languages = ['ru', 'he'] if language == 'both' else [language]

        results = {}

        for lang in languages:
            # Check if already translated
            translations = self.db.get_translations_for_term(term_obj.id)
            has_translation = any(
                t.language_code == lang for t in translations)

            if has_translation:
                results[lang] = {
                    'success': False,
                    'error': 'Already translated'
                }
                continue

            # Translate
            translation = self.groq.translate_term(
                term=term_obj.term_english,
                definition=term_obj.definition,
                target_language=lang
            )

            if translation:
                # Optionally validate
                if validate:
                    is_valid = self._validate_translation(
                        translation['primary_translation'],
                        lang,
                        term
                    )
                    translation['validated'] = is_valid

                # Save
                self.db.insert_translation(
                    term_id=term_obj.id,
                    language_code=lang,
                    translation=translation['primary_translation'],
                    verification_status='search_validated' if (
                        validate and translation.get('validated')) else 'ai_generated',
                    confidence_score=translation['confidence']
                )

                results[lang] = {
                    'success': True,
                    'translation': translation
                }
            else:
                results[lang] = {
                    'success': False,
                    'error': 'Translation failed'
                }

        return results

    def get_translation_stats(self) -> Dict[str, Any]:
        """
        Get overall translation statistics from database.

        Returns:
            Statistics dictionary
        """
        # Get index stats
        index_stats = self.index.get_stats()

        # Get Gemini stats
        gemini_stats = self.gemini.get_stats()

        return {
            'total_terms': index_stats['total_terms'],
            'complete_terms': index_stats['complete_terms'],
            'completion_percentage': index_stats['complete_percentage'],
            'has_russian': index_stats['has_russian'],
            'has_hebrew': index_stats['has_hebrew'],
            'needs_russian': index_stats['needs_russian'],
            'needs_hebrew': index_stats['needs_hebrew'],
            'gemini_tokens_used': gemini_stats['tokens_used'],
            'gemini_translations': gemini_stats['translations']
        }


# Global agent instance
_translation_agent = None


def get_translation_agent() -> TranslationAgent:
    """Get global translation agent instance."""
    global _translation_agent
    if _translation_agent is None:
        _translation_agent = TranslationAgent()
    return _translation_agent
