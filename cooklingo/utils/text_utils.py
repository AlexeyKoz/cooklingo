"""
Text utilities for CookLingo.
Handles text normalization, validation, and processing.
"""

import re
import hashlib
from typing import Optional


def clean_html(text: str) -> str:
    """
    Remove HTML tags and entities from text.

    Args:
        text: Text potentially containing HTML

    Returns:
        Clean text without HTML

    Examples:
        >>> clean_html("<strong>sauté</strong>")
        'sauté'
        >>> clean_html("slice &amp; dice")
        'slice & dice'
    """
    if not text:
        return ""

    # Remove HTML tags
    text = re.sub(r'<[^>]+>', '', text)

    # Decode common HTML entities
    entities = {
        '&amp;': '&',
        '&lt;': '<',
        '&gt;': '>',
        '&quot;': '"',
        '&#x27;': "'",
        '&#39;': "'",
        '&apos;': "'",
        '&nbsp;': ' '
    }

    for entity, char in entities.items():
        text = text.replace(entity, char)

    # Remove any remaining HTML entities
    text = re.sub(r'&[a-zA-Z0-9#]+;', '', text)

    return text.strip()


def normalize_term(text: str) -> str:
    """
    Normalize a cooking term for consistent storage and comparison.

    Args:
        text: Raw term text

    Returns:
        Normalized term (lowercase, trimmed, cleaned)

    Examples:
        >>> normalize_term("  Sauté  ")
        'sauté'
        >>> normalize_term("DICE!")
        'dice'
        >>> normalize_term("<strong>slice</strong>")
        'slice'
    """
    if not text:
        return ""

    # Clean HTML first
    text = clean_html(text)

    # Convert to lowercase
    normalized = text.lower()

    # Strip whitespace
    normalized = normalized.strip()

    # Remove extra whitespace
    normalized = re.sub(r'\s+', ' ', normalized)

    # Remove trailing punctuation (but keep internal punctuation like hyphens)
    normalized = re.sub(r'[!.?;,]+$', '', normalized)

    return normalized


def generate_hash(text: str) -> str:
    """
    Generate MD5 hash for text (used for cache keys).

    Args:
        text: Text to hash

    Returns:
        MD5 hash as hex string

    Examples:
        >>> hash1 = generate_hash("cooking techniques")
        >>> hash2 = generate_hash("cooking techniques")
        >>> hash1 == hash2
        True
    """
    if not text:
        return ""

    return hashlib.md5(text.encode('utf-8')).hexdigest()


def is_valid_term(text: str, min_length: int = 2, max_length: int = 60) -> bool:
    """
    Validate if text is a valid cooking term.

    Args:
        text: Term to validate
        min_length: Minimum length (default: 2)
        max_length: Maximum length (default: 60 chars for real terms)

    Returns:
        True if valid, False otherwise

    Examples:
        >>> is_valid_term("sauté")
        True
        >>> is_valid_term("a")
        False
        >>> is_valid_term("test_unique_term_12345")
        False
        >>> is_valid_term("this is a very long sentence that is not a cooking term at all")
        False
    """
    if not text:
        return False

    # Clean and normalize first
    normalized = normalize_term(text)
    if not normalized:
        return False

    # Check length - cooking terms should be concise (not sentences)
    if len(normalized) < min_length or len(normalized) > max_length:
        return False

    # Check word count - real terms are typically 1-8 words max
    word_count = len(normalized.split())
    if word_count > 8:
        return False

    # Must contain at least one letter
    if not re.search(r'[a-zA-Zа-яА-ЯёЁא-ת]', normalized):
        return False

    # Reject if only numbers or special characters
    if re.match(r'^[\d\s\W]+$', normalized):
        return False

    # Reject test terms
    if re.match(r'^test[_\s]', normalized, re.IGNORECASE):
        return False

    # Reject single common words that aren't cooking terms
    single_word_blacklist = {
        'a', 'an', 'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'from', 'up', 'about', 'into', 'through', 'during',
        'before', 'after', 'above', 'below', 'between', 'under', 'again', 'further',
        'then', 'once', 'here', 'there', 'when', 'where', 'why', 'how', 'all',
        'each', 'other', 'some', 'such', 'no', 'nor', 'not', 'only', 'own', 'same',
        'so', 'than', 'too', 'very', 'can', 'will', 'just', 'should', 'now'
    }

    if normalized.lower() in single_word_blacklist:
        return False

    # Reject if starts with common non-term phrases
    bad_starts = [
        'watch ', 'learn ', 'see ', 'click ', 'subscribe ', 'follow ',
        'join ', 'post ', 'share ', 'like ', 'comment ', 'visit ',
        'go to ', 'check out ', 'find out ', 'discover ', 'explore ',
        'but ', 'and ', 'or ', 'if ', 'when ', 'where ', 'what ', 'how ',
        'why ', 'who ', 'which ', 'so ', 'as ', 'like ', 'just ', 'wish ',
        'many ', 'some ', 'all ', 'you ', 'your ', 'we ', 'our ', 'they ',
        'this ', 'that ', 'these ', 'those ', 'it ', 'its ', 'the ', 'a ', 'an '
    ]

    normalized_lower = normalized.lower()
    for bad_start in bad_starts:
        if normalized_lower.startswith(bad_start):
            return False

    # Reject if contains URLs or email-like patterns
    if re.search(r'https?://|www\.|@|\.(com|org|net|io)', normalized, re.IGNORECASE):
        return False

    # Reject if contains repeated underscores or numbers (like test_term_12345)
    if re.search(r'_\d{4,}|\d{4,}_', normalized):
        return False

    # Reject incomplete sentences (ends with incomplete markers)
    if re.search(r'(\.\.\.|…|,$|^-|^–)', normalized):
        return False

    # Reject if too many non-letter characters (probably garbage)
    letter_count = len(re.findall(r'[a-zA-Zа-яА-ЯёЁא-ת]', normalized))
    total_count = len(normalized.replace(' ', ''))
    if total_count > 0 and letter_count / total_count < 0.5:
        return False

    return True


def detect_language(text: str) -> Optional[str]:
    """
    Simple language detection for text.

    Args:
        text: Text to analyze

    Returns:
        Language code ('en', 'ru', 'he') or None

    Examples:
        >>> detect_language("sauté")
        'en'
        >>> detect_language("обжаривать")
        'ru'
        >>> detect_language("לטגן")
        'he'
    """
    if not text:
        return None

    # Hebrew characters (Unicode range)
    if re.search(r'[\u0590-\u05FF]', text):
        return 'he'

    # Cyrillic characters (Russian)
    if re.search(r'[\u0400-\u04FF]', text):
        return 'ru'

    # Latin characters (English)
    if re.search(r'[a-zA-Z]', text):
        return 'en'

    return None


def clean_definition(text: str) -> str:
    """
    Clean and format a definition text.

    Args:
        text: Raw definition

    Returns:
        Cleaned definition
    """
    if not text:
        return ""

    # Strip whitespace
    cleaned = text.strip()

    # Remove extra whitespace
    cleaned = re.sub(r'\s+', ' ', cleaned)

    # Ensure ends with period if it doesn't have punctuation
    if cleaned and not re.search(r'[.!?]$', cleaned):
        cleaned += '.'

    return cleaned


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    Truncate text to maximum length.

    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to add if truncated

    Returns:
        Truncated text
    """
    if not text or len(text) <= max_length:
        return text

    return text[:max_length - len(suffix)] + suffix


def extract_terms_from_text(text: str, min_length: int = 3) -> list:
    """
    Extract potential cooking terms from text.

    Args:
        text: Text to analyze
        min_length: Minimum term length

    Returns:
        List of potential terms
    """
    if not text:
        return []

    # Split by common separators
    words = re.split(r'[,;.\n\r]+', text)

    terms = []
    for word in words:
        word = word.strip()
        if is_valid_term(word, min_length=min_length):
            normalized = normalize_term(word)
            if normalized and normalized not in terms:
                terms.append(normalized)

    return terms


def is_hebrew_text(text: str) -> bool:
    """
    Check if text contains Hebrew characters.

    Args:
        text: Text to check

    Returns:
        True if contains Hebrew
    """
    return bool(re.search(r'[\u0590-\u05FF]', text))


def is_russian_text(text: str) -> bool:
    """
    Check if text contains Russian/Cyrillic characters.

    Args:
        text: Text to check

    Returns:
        True if contains Cyrillic
    """
    return bool(re.search(r'[\u0400-\u04FF]', text))


def sanitize_for_search(text: str) -> str:
    """
    Sanitize text for use in search queries.

    Args:
        text: Text to sanitize

    Returns:
        Sanitized text safe for search
    """
    if not text:
        return ""

    # Remove special search operators that might break queries
    sanitized = re.sub(r'["\'\[\]\(\)\{\}]', '', text)

    # Remove extra whitespace
    sanitized = re.sub(r'\s+', ' ', sanitized)

    return sanitized.strip()
