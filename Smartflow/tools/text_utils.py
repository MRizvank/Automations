# features/text_utils.py
# A small text utility module for Relay
# Built by the Agent Development Workspace pipeline

import re


def slugify(text):
    """Convert text to a URL-friendly slug.
    
    Args:
        text: Input string
    Returns:
        Lowercased, hyphenated slug
    """
    text = text.lower().strip()
    text = re.sub(r'[^a-z0-9\s-]', '', text)
    text = re.sub(r'[\s-]+', '-', text)
    return text.strip('-')


def truncate(text, max_len=100, suffix='...'):
    """Truncate text to max_len, adding suffix if trimmed.
    
    Args:
        text: Input string
        max_len: Maximum length (default 100)
        suffix: Suffix to add when truncated (default '...')
    Returns:
        Original or truncated string
    """
    if len(text) <= max_len:
        return text
    return text[:max_len - len(suffix)].rstrip() + suffix


def word_count(text):
    """Count words in a string.
    
    Args:
        text: Input string
    Returns:
        Number of words
    """
    return len(text.split()) if text.strip() else 0


def mask_sensitive(text, visible=4):
    """Mask sensitive data, showing only last N chars.
    
    Args:
        text: Sensitive string to mask
        visible: Number of trailing chars to keep visible (default 4)
    Returns:
        Masked string (e.g. '****1234')
    """
    if len(text) <= visible:
        return text
    return '*' * (len(text) - visible) + text[-visible:]
