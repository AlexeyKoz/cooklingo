"""
Utility functions for CookLingo.
"""

from .text_utils import (
    clean_html,
    normalize_term,
    generate_hash,
    is_valid_term,
    detect_language,
    clean_definition,
    truncate_text,
    extract_terms_from_text,
    is_hebrew_text,
    is_russian_text,
    sanitize_for_search
)

from .stats_utils import (
    calculate_percentage,
    calculate_cache_hit_rate,
    calculate_completion_rate,
    format_duration,
    calculate_efficiency_score
)

__all__ = [
    # Text utils
    'clean_html',
    'normalize_term',
    'generate_hash',
    'is_valid_term',
    'detect_language',
    'clean_definition',
    'truncate_text',
    'extract_terms_from_text',
    'is_hebrew_text',
    'is_russian_text',
    'sanitize_for_search',
    # Stats utils
    'calculate_percentage',
    'calculate_cache_hit_rate',
    'calculate_completion_rate',
    'format_duration',
    'calculate_efficiency_score',
]
