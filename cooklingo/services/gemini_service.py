"""
Google Gemini API service for CookLingo.
Handles AI-powered translations of cooking terms using Gemini.
"""

import json
import time
from typing import Dict, Any, Optional, List
import google.generativeai as genai

from ..config import get_config


class GeminiService:
    """
    Google Gemini API wrapper for cooking term translations.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ):
        """
        Initialize Gemini service.

        Args:
            api_key: Gemini API key (uses config if None)
            model: Model name (uses config if None)
            temperature: Temperature setting (uses config if None)
            max_tokens: Max tokens (uses config if None)
        """
        config = get_config()

        self.api_key = api_key or config.gemini_api_key
        self.model_name = model or config.gemini_model
        self.temperature = temperature if temperature is not None else config.gemini_temperature
        self.max_tokens = max_tokens or config.gemini_max_tokens

        if not self.api_key:
            raise ValueError("Gemini API key not configured")

        # Configure Gemini
        genai.configure(api_key=self.api_key)

        # Initialize model with correct format
        # Gemini expects format like "models/gemini-1.5-flash" or just "gemini-1.5-flash"
        model_name = self.model_name
        if not model_name.startswith("models/"):
            # Try with just the model name (API will handle the prefix)
            model_name = self.model_name

        self.model = genai.GenerativeModel(
            model_name=model_name,
            generation_config={
                "temperature": self.temperature,
                "max_output_tokens": self.max_tokens,
                "response_mime_type": "application/json",
            }
        )

        # Statistics
        self.stats = {
            'translations': 0,
            'tokens_used': 0,
            'errors': 0
        }

    def translate_term(
        self,
        term: str,
        definition: Optional[str],
        target_language: str,
        max_retries: int = 3
    ) -> Optional[Dict[str, Any]]:
        """
        Translate cooking term to target language.

        Args:
            term: English term to translate
            definition: Definition of the term
            target_language: Target language code (ru, he)
            max_retries: Number of retry attempts

        Returns:
            Dictionary with translation data or None on failure
        """
        if target_language not in ['ru', 'he']:
            print(f"❌ Unsupported language: {target_language}")
            return None

        # Build prompt
        prompt = self._build_translation_prompt(
            term, definition, target_language)

        # Make API call with retries
        for attempt in range(max_retries):
            try:
                response = self.model.generate_content(prompt)

                # Parse response
                result = self._parse_translation_response(
                    response, term, target_language)

                if result:
                    # Update stats
                    self.stats['translations'] += 1
                    # Gemini doesn't provide token usage in the same way
                    # Estimate based on response length
                    if hasattr(response, 'text'):
                        self.stats['tokens_used'] += len(response.text) // 4

                    return result
                else:
                    print(
                        f"⚠️  Failed to parse response (attempt {attempt + 1}/{max_retries})")
                    if attempt < max_retries - 1:
                        time.sleep(1)
                        continue

            except Exception as e:
                print(
                    f"❌ Gemini API error: {e} (attempt {attempt + 1}/{max_retries})")
                self.stats['errors'] += 1

                if attempt < max_retries - 1:
                    wait_time = (2 ** attempt)  # Exponential backoff
                    time.sleep(wait_time)
                    continue

        return None

    def _build_translation_prompt(
        self,
        term: str,
        definition: Optional[str],
        target_language: str
    ) -> str:
        """
        Build translation prompt.

        Args:
            term: Term to translate
            definition: Term definition
            target_language: Target language code

        Returns:
            Formatted prompt
        """
        language_names = {
            'ru': 'Russian',
            'he': 'Hebrew'
        }

        language_name = language_names.get(target_language, target_language)

        prompt = f"""You are a professional culinary translator specializing in cooking terminology.

Translate the cooking term "{term}" into {language_name}.

Term: {term}
"""

        if definition:
            prompt += f"Definition: {definition}\n"

        prompt += f"""
Context: This is a culinary/cooking term used in recipes and professional kitchens.

Provide your response as a JSON object with the following structure:
{{
  "primary_translation": "the main translation",
  "alternatives": ["alternative1", "alternative2"],
  "transliteration": "transliteration if applicable (for Hebrew/Russian)",
  "usage_notes": "any important notes about usage or regional variations",
  "confidence": 85
}}

Guidelines:
- For {language_name}, provide the most commonly used translation in cooking contexts
- If there are multiple common translations, list them in "alternatives"
- For Russian: use Cyrillic script
- For Hebrew: use Hebrew script (not Latin transliteration)
- Confidence score: 0-100 (how confident you are in this translation)
- Consider whether the term should be transliterated or translated
- Note if the term is commonly used in its English form

Respond ONLY with valid JSON, no additional text.
"""

        return prompt

    def _parse_translation_response(
        self,
        response: Any,
        original_term: str,
        target_language: str
    ) -> Optional[Dict[str, Any]]:
        """
        Parse Gemini API response.

        Args:
            response: API response
            original_term: Original English term
            target_language: Target language code

        Returns:
            Parsed translation data or None
        """
        try:
            # Check finish_reason
            if hasattr(response, 'candidates') and response.candidates:
                candidate = response.candidates[0]
                finish_reason = candidate.finish_reason

                # finish_reason: 1=STOP (normal), 2=MAX_TOKENS, 3=SAFETY, 4=RECITATION
                if finish_reason == 2:
                    print(
                        f"⚠️  Response truncated (MAX_TOKENS). Try increasing GEMINI_MAX_TOKENS in .env")
                    return None
                elif finish_reason == 3:
                    print(f"⚠️  Response blocked by safety filters")
                    return None
                elif finish_reason == 4:
                    print(f"⚠️  Response blocked due to recitation")
                    return None
                elif finish_reason != 1:
                    print(f"⚠️  Unexpected finish_reason: {finish_reason}")
                    return None

            # Get content from response
            content = response.text

            # Parse JSON
            data = json.loads(content)

            # Validate required fields
            if 'primary_translation' not in data:
                print("⚠️  Missing primary_translation in response")
                return None

            # Ensure all fields exist with defaults
            result = {
                'primary_translation': data.get('primary_translation', ''),
                'alternatives': data.get('alternatives', []),
                'transliteration': data.get('transliteration', ''),
                'usage_notes': data.get('usage_notes', ''),
                'confidence': data.get('confidence', 70),
                'original_term': original_term,
                'target_language': target_language
            }

            # Validate translation is not empty
            if not result['primary_translation']:
                print("⚠️  Empty primary_translation")
                return None

            return result

        except json.JSONDecodeError as e:
            print(f"❌ JSON parse error: {e}")
            print(
                f"   Content: {content[:200] if 'content' in locals() else 'N/A'}")
            return None
        except Exception as e:
            print(f"❌ Parse error: {e}")
            return None

    def batch_translate(
        self,
        terms: List[Dict[str, str]],
        target_language: str,
        delay_ms: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Translate multiple terms.

        Args:
            terms: List of dicts with 'term' and 'definition' keys
            target_language: Target language code
            delay_ms: Delay between requests in milliseconds

        Returns:
            List of translation results
        """
        results = []

        for i, term_data in enumerate(terms):
            term = term_data.get('term', '')
            definition = term_data.get('definition')

            if not term:
                continue

            print(f"Translating {i+1}/{len(terms)}: {term}")

            result = self.translate_term(term, definition, target_language)

            if result:
                results.append(result)
            else:
                print(f"⚠️  Failed to translate: {term}")

            # Polite delay
            if delay_ms > 0 and i < len(terms) - 1:
                time.sleep(delay_ms / 1000.0)

        return results

    def validate_translation(
        self,
        term: str,
        translation: str,
        language: str
    ) -> Dict[str, Any]:
        """
        Ask Gemini to validate a translation.

        Args:
            term: Original English term
            translation: Translation to validate
            language: Language code

        Returns:
            Validation result with confidence and notes
        """
        language_names = {'ru': 'Russian', 'he': 'Hebrew'}
        language_name = language_names.get(language, language)

        prompt = f"""You are a culinary translation expert.

Evaluate if this is a good translation of a cooking term:

English term: {term}
{language_name} translation: {translation}

Is this translation:
1. Accurate for culinary/cooking context?
2. Commonly used in {language_name} recipes?
3. Grammatically correct?

Respond with JSON:
{{
  "is_valid": true/false,
  "confidence": 0-100,
  "notes": "explanation",
  "better_alternative": "if translation is poor, suggest better one"
}}
"""

        try:
            response = self.model.generate_content(prompt)
            content = response.text
            return json.loads(content)

        except Exception as e:
            print(f"Validation error: {e}")
            return {
                'is_valid': False,
                'confidence': 0,
                'notes': f"Error: {e}",
                'better_alternative': ''
            }

    def get_stats(self) -> Dict[str, Any]:
        """
        Get service statistics.

        Returns:
            Dictionary with statistics
        """
        return {
            'translations': self.stats['translations'],
            'tokens_used': self.stats['tokens_used'],
            'errors': self.stats['errors'],
            'model': self.model_name
        }

    def reset_stats(self):
        """Reset statistics."""
        self.stats = {
            'translations': 0,
            'tokens_used': 0,
            'errors': 0
        }


# Global service instance
_gemini_service = None


def get_gemini_service() -> GeminiService:
    """Get global Gemini service instance."""
    global _gemini_service
    if _gemini_service is None:
        _gemini_service = GeminiService()
    return _gemini_service
