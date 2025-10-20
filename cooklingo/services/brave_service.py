"""
Brave Search API service for CookLingo.
Handles web searches with automatic caching.
"""

import time
import requests
from typing import Dict, Any, List, Optional
from ..cache import get_cache
from ..config import get_config


class BraveSearchService:
    """
    Brave Search API wrapper with caching.
    """

    def __init__(self, api_key: Optional[str] = None, cache=None):
        """
        Initialize Brave Search service.

        Args:
            api_key: Brave API key (uses config if None)
            cache: Cache instance (uses global if None)
        """
        config = get_config()

        self.api_key = api_key or config.brave_api_key
        self.cache = cache or get_cache()
        self.max_results = config.brave_max_results
        self.safe_search = config.brave_safe_search
        self.search_delay_ms = config.search_delay_ms

        self.base_url = "https://api.search.brave.com/res/v1/web/search"

        # Statistics
        self.stats = {
            'api_calls': 0,
            'cache_hits': 0,
            'errors': 0
        }

    def search(
        self,
        query: str,
        search_type: str = 'term_research',
        use_cache: bool = True,
        max_retries: int = 3
    ) -> Optional[Dict[str, Any]]:
        """
        Search with automatic caching.

        Args:
            query: Search query
            search_type: Type of search (term_research, translation_validation, context_search)
            use_cache: Whether to use cache
            max_retries: Number of retry attempts

        Returns:
            Search results dictionary or None on failure
        """
        # Check cache first
        if use_cache:
            cached_results = self.cache.get_cached_search(query)
            if cached_results is not None:
                self.stats['cache_hits'] += 1
                return cached_results

        # Cache miss - make API call
        results = self._make_api_call(query, max_retries=max_retries)

        if results:
            # Cache the results
            if use_cache:
                # Determine TTL based on result count
                result_count = self._count_results(results)
                ttl_hours = 4 if result_count > 0 else 1  # Shorter TTL for empty results

                self.cache.cache_search(
                    query,
                    results,
                    search_type=search_type,
                    ttl_hours=ttl_hours,
                    was_useful=(result_count > 0)
                )

            self.stats['api_calls'] += 1

        return results

    def _make_api_call(
        self,
        query: str,
        max_retries: int = 3
    ) -> Optional[Dict[str, Any]]:
        """
        Make actual API call to Brave Search.

        Args:
            query: Search query
            max_retries: Number of retry attempts

        Returns:
            Search results or None
        """
        if not self.api_key:
            print("❌ Brave API key not configured")
            return None

        headers = {
            'Accept': 'application/json',
            'Accept-Encoding': 'gzip',
            'X-Subscription-Token': self.api_key
        }

        params = {
            'q': query,
            'count': self.max_results,
            'safesearch': self.safe_search
        }

        for attempt in range(max_retries):
            try:
                # Add delay to be polite
                if self.search_delay_ms > 0:
                    time.sleep(self.search_delay_ms / 1000.0)

                response = requests.get(
                    self.base_url,
                    headers=headers,
                    params=params,
                    timeout=10
                )

                # Check for rate limit
                if response.status_code == 429:
                    wait_time = int(response.headers.get('Retry-After', 60))
                    print(f"⚠️  Rate limited. Waiting {wait_time}s...")
                    time.sleep(wait_time)
                    continue

                # Check for success
                if response.status_code == 200:
                    return response.json()

                # Check for auth error
                elif response.status_code == 401:
                    print("❌ Invalid Brave API key")
                    self.stats['errors'] += 1
                    return None

                # Other errors
                else:
                    print(f"⚠️  Brave API error: {response.status_code}")
                    if attempt < max_retries - 1:
                        wait_time = (2 ** attempt)  # Exponential backoff
                        print(f"   Retrying in {wait_time}s...")
                        time.sleep(wait_time)
                        continue

            except requests.exceptions.Timeout:
                print(
                    f"⚠️  Request timeout (attempt {attempt + 1}/{max_retries})")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue

            except requests.exceptions.RequestException as e:
                print(f"❌ Request error: {e}")
                self.stats['errors'] += 1
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue

        # All retries failed
        self.stats['errors'] += 1
        return None

    def _count_results(self, results: Dict[str, Any]) -> int:
        """Count number of results in response."""
        if not results:
            return 0

        # Brave Search structure: results -> web -> results
        if 'web' in results and 'results' in results['web']:
            return len(results['web']['results'])

        return 0

    def extract_cooking_terms(self, search_results: Dict[str, Any]) -> List[str]:
        """
        Extract potential cooking terms from search results.

        Args:
            search_results: Brave search results

        Returns:
            List of extracted terms
        """
        if not search_results:
            return []

        from ..utils import extract_terms_from_text, is_valid_term

        terms = []

        # Get web results
        web_results = search_results.get('web', {}).get('results', [])

        for result in web_results:
            # Extract from title
            title = result.get('title', '')
            if title:
                title_terms = extract_terms_from_text(title, min_length=3)
                terms.extend(title_terms)

            # Extract from description
            description = result.get('description', '')
            if description:
                desc_terms = extract_terms_from_text(description, min_length=3)
                terms.extend(desc_terms)

        # Remove duplicates and filter
        unique_terms = []
        seen = set()

        for term in terms:
            if term not in seen and is_valid_term(term, min_length=3):
                unique_terms.append(term)
                seen.add(term)

        return unique_terms

    def validate_translation_in_results(
        self,
        translation: str,
        search_results: Dict[str, Any],
        threshold: int = 1
    ) -> bool:
        """
        Check if translation appears in search results.

        Args:
            translation: Translation to validate
            search_results: Search results
            threshold: Minimum occurrences needed

        Returns:
            True if translation found at least threshold times
        """
        if not search_results or not translation:
            return False

        translation_lower = translation.lower()
        occurrences = 0

        web_results = search_results.get('web', {}).get('results', [])

        for result in web_results:
            # Check title
            title = result.get('title', '').lower()
            if translation_lower in title:
                occurrences += 1

            # Check description
            description = result.get('description', '').lower()
            if translation_lower in description:
                occurrences += 1

            if occurrences >= threshold:
                return True

        return occurrences >= threshold

    def search_cooking_term(self, term: str) -> Optional[Dict[str, Any]]:
        """
        Search for information about a cooking term.

        Args:
            term: Cooking term to search

        Returns:
            Search results
        """
        query = f"{term} cooking technique culinary"
        return self.search(query, search_type='term_research')

    def search_translation_validation(
        self,
        translation: str,
        language: str,
        context: str = "cooking"
    ) -> Optional[Dict[str, Any]]:
        """
        Search to validate a translation.

        Args:
            translation: Translation to validate
            language: Language name (e.g., 'Russian', 'Hebrew')
            context: Context word

        Returns:
            Search results
        """
        query = f"{translation} {context} {language}"
        return self.search(query, search_type='translation_validation')

    def get_stats(self) -> Dict[str, Any]:
        """
        Get service statistics.

        Returns:
            Dictionary with statistics
        """
        total_requests = self.stats['api_calls'] + self.stats['cache_hits']
        cache_hit_rate = (
            (self.stats['cache_hits'] / total_requests * 100)
            if total_requests > 0 else 0
        )

        return {
            'api_calls': self.stats['api_calls'],
            'cache_hits': self.stats['cache_hits'],
            'errors': self.stats['errors'],
            'total_requests': total_requests,
            'cache_hit_rate': round(cache_hit_rate, 1)
        }

    def reset_stats(self):
        """Reset statistics."""
        self.stats = {
            'api_calls': 0,
            'cache_hits': 0,
            'errors': 0
        }


# Global service instance
_brave_service = None


def get_brave_service() -> BraveSearchService:
    """Get global Brave Search service instance."""
    global _brave_service
    if _brave_service is None:
        _brave_service = BraveSearchService()
    return _brave_service
