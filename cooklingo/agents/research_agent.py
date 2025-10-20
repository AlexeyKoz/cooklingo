"""
Research Agent for CookLingo.
Discovers new cooking terms from web searches.
"""

from typing import List, Dict, Any, Optional, Set
from .base_agent import BaseAgent
from ..services import get_brave_service
from ..term_index import get_term_index
from ..database import get_database
from ..utils import normalize_term, is_valid_term, extract_terms_from_text


class ResearchAgent(BaseAgent):
    """
    Agent that discovers new cooking terms through web research.

    Uses Brave Search to find cooking-related content and extracts
    potential terms, checking against the term index to avoid duplicates.
    """

    def __init__(self, brave_service=None, term_index=None, db=None):
        """
        Initialize research agent.

        Args:
            brave_service: Brave Search service (uses global if None)
            term_index: Term index (uses global if None)
            db: Database instance (uses global if None)
        """
        super().__init__("Research Agent")

        self.brave = brave_service or get_brave_service()
        self.index = term_index or get_term_index()
        self.db = db or get_database()

        # Make sure index is loaded
        if not self.index.is_loaded():
            self.log("Loading term index into memory...")
            self.index.load_from_database()

        # Extended stats for research agent
        self.stats.update({
            'searches_made': 0,
            'searches_cached': 0,
            'terms_discovered': 0,
            'terms_skipped_memory': 0,
            'terms_skipped_db': 0,
            'new_terms': []
        })

    def discover_terms(
        self,
        search_topics: List[str],
        batch_size: int = 50,
        min_term_length: int = 3
    ) -> Dict[str, Any]:
        """
        Discover new cooking terms from search topics.

        Args:
            search_topics: List of topics to search
            batch_size: Maximum terms to process
            min_term_length: Minimum term length

        Returns:
            Dictionary with results and statistics
        """
        self.start()
        self.reset_stats()

        candidate_terms: Set[str] = set()

        # Search each topic
        for topic in search_topics:
            if self.stats['items_processed'] >= batch_size:
                self.log(f"Reached batch size limit ({batch_size})", 'info')
                break

            self.log(f"Researching topic: '{topic}'")

            # Search with Brave
            search_results = self._search_topic(topic)

            if not search_results:
                self.log("No results returned", 'warning')
                continue

            # Extract terms from results
            extracted = self.brave.extract_cooking_terms(search_results)

            self.log(f"Extracted {len(extracted)} potential terms")

            # Add to candidates
            for term in extracted:
                if is_valid_term(term, min_length=min_term_length):
                    candidate_terms.add(normalize_term(term))

        self.log(f"Total unique candidates: {len(candidate_terms)}")

        # Process candidates
        for term in candidate_terms:
            if self.stats['items_processed'] >= batch_size:
                break

            self._process_candidate_term(term)

        self.finish()

        return {
            'success': True,
            'new_terms': self.stats['new_terms'],
            'stats': self.get_stats()
        }

    def _search_topic(self, topic: str) -> Optional[Dict[str, Any]]:
        """
        Search for a topic using Brave.

        Args:
            topic: Topic to search

        Returns:
            Search results or None
        """
        # Build search query
        query = f"{topic} cooking techniques culinary"

        # Track if from cache
        initial_cache_hits = self.brave.stats['cache_hits']

        # Search
        results = self.brave.search(query, search_type='term_research')

        # Update stats
        if self.brave.stats['cache_hits'] > initial_cache_hits:
            self.stats['searches_cached'] += 1
        else:
            self.stats['searches_made'] += 1

        return results

    def _process_candidate_term(self, term: str) -> bool:
        """
        Process a candidate term.

        Args:
            term: Normalized term to process

        Returns:
            True if term was added, False if skipped
        """
        # Quick memory check
        if self.index.exists(term):
            self.stats['terms_skipped_memory'] += 1
            self.stats['items_skipped'] += 1
            return False

        # Term is new!
        self.stats['terms_discovered'] += 1

        # Enrich term (get basic info)
        term_data = self._enrich_term(term)

        # Save to database
        try:
            term_id = self.db.insert_term(
                term_english=term_data['term'],
                term_type=term_data.get('type'),
                category=term_data.get('category'),
                definition=term_data.get('definition'),
                usage_frequency=term_data.get('frequency', 'medium'),
                difficulty_level=term_data.get('difficulty', 'basic'),
                confidence_score=term_data.get('confidence', 50)
            )

            self.log(f"Added term: {term} (ID: {term_id})")

            # Add to index
            self.index.add(term, term_id)

            # Track
            self.stats['items_processed'] += 1
            self.stats['new_terms'].append(term)

            return True

        except Exception as e:
            self.log(f"Failed to save term '{term}': {e}", 'error')
            self.stats['items_failed'] += 1
            return False

    def _enrich_term(self, term: str) -> Dict[str, Any]:
        """
        Enrich term with basic metadata.

        Args:
            term: Term to enrich

        Returns:
            Dictionary with term data
        """
        # For now, we'll use simple heuristics
        # In future, could use Groq to get definitions

        term_data = {
            'term': term,
            'type': self._guess_term_type(term),
            'category': None,
            'definition': None,
            'frequency': 'medium',
            'difficulty': 'basic',
            'confidence': 60
        }

        return term_data

    def _guess_term_type(self, term: str) -> Optional[str]:
        """
        Guess term type based on word endings and patterns.

        Args:
            term: Term to analyze

        Returns:
            Guessed type or None
        """
        term_lower = term.lower()

        # Verb endings
        if any(term_lower.endswith(ending) for ending in ['ing', 'ize', 'ate', 'fy']):
            return 'verb'

        # Equipment words
        equipment_words = ['pan', 'pot', 'knife',
                           'oven', 'grater', 'peeler', 'bowl']
        if any(word in term_lower for word in equipment_words):
            return 'equipment'

        # Measurement
        measurement_words = ['cup', 'spoon', 'ounce', 'gram', 'liter', 'pound']
        if any(word in term_lower for word in measurement_words):
            return 'measurement'

        # Default to technique
        return 'technique'

    def search_specific_terms(
        self,
        terms: List[str]
    ) -> Dict[str, Any]:
        """
        Research specific cooking terms.

        Args:
            terms: List of specific terms to research

        Returns:
            Results dictionary
        """
        self.start()
        self.reset_stats()

        self.log(f"Researching {len(terms)} specific terms")

        for term in terms:
            normalized = normalize_term(term)

            if not is_valid_term(normalized):
                self.log(f"Invalid term: {term}", 'warning')
                continue

            # Check if exists
            if self.index.exists(normalized):
                self.log(f"Term already exists: {term}")
                self.stats['items_skipped'] += 1
                continue

            # Search for information about this term
            self.log(f"Searching: {term}")
            results = self.brave.search_cooking_term(term)

            if results:
                self.stats['searches_made'] += 1

                # Process term
                self._process_candidate_term(normalized)
            else:
                self.log(f"No results for: {term}", 'warning')

        self.finish()

        return {
            'success': True,
            'new_terms': self.stats['new_terms'],
            'stats': self.get_stats()
        }


# Global agent instance
_research_agent = None


def get_research_agent() -> ResearchAgent:
    """Get global research agent instance."""
    global _research_agent
    if _research_agent is None:
        _research_agent = ResearchAgent()
    return _research_agent
