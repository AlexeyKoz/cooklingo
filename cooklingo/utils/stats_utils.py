"""
Statistics utilities for CookLingo.
Calculates various metrics and statistics.
"""

from typing import Dict, Any, Optional


def calculate_percentage(part: int, total: int, decimals: int = 1) -> float:
    """
    Calculate percentage with error handling.
    
    Args:
        part: Part value
        total: Total value
        decimals: Decimal places
        
    Returns:
        Percentage value
    """
    if total == 0:
        return 0.0
    return round((part / total) * 100, decimals)


def calculate_cache_hit_rate(hits: int, total: int) -> float:
    """
    Calculate cache hit rate percentage.
    
    Args:
        hits: Number of cache hits
        total: Total requests
        
    Returns:
        Hit rate as percentage
    """
    return calculate_percentage(hits, total, decimals=1)


def calculate_completion_rate(complete: int, total: int) -> float:
    """
    Calculate completion rate percentage.
    
    Args:
        complete: Number of complete items
        total: Total items
        
    Returns:
        Completion rate as percentage
    """
    return calculate_percentage(complete, total, decimals=1)


def format_duration(seconds: int) -> str:
    """
    Format duration in seconds to human-readable string.
    
    Args:
        seconds: Duration in seconds
        
    Returns:
        Formatted string (e.g., "2m 30s", "1h 15m")
    """
    if seconds < 60:
        return f"{seconds}s"
    
    minutes = seconds // 60
    remaining_seconds = seconds % 60
    
    if minutes < 60:
        if remaining_seconds > 0:
            return f"{minutes}m {remaining_seconds}s"
        return f"{minutes}m"
    
    hours = minutes // 60
    remaining_minutes = minutes % 60
    
    if remaining_minutes > 0:
        return f"{hours}h {remaining_minutes}m"
    return f"{hours}h"


def calculate_efficiency_score(
    terms_skipped: int,
    terms_processed: int,
    cache_hits: int,
    total_searches: int
) -> Dict[str, Any]:
    """
    Calculate overall efficiency metrics.
    
    Args:
        terms_skipped: Terms skipped (already in index)
        terms_processed: Terms actually processed
        cache_hits: Number of cache hits
        total_searches: Total search requests
        
    Returns:
        Dictionary with efficiency metrics
    """
    total_terms = terms_skipped + terms_processed
    
    return {
        'skip_rate': calculate_percentage(terms_skipped, total_terms),
        'cache_hit_rate': calculate_cache_hit_rate(cache_hits, total_searches),
        'efficiency_score': calculate_percentage(
            terms_skipped + cache_hits,
            total_terms + total_searches
        ) if (total_terms + total_searches) > 0 else 0
    }