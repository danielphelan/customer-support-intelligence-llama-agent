"""
Text processing utilities for ticket analysis.
Includes PII redaction, text cleaning, and preprocessing.
"""

import re
from typing import List, Dict, Any


class PIIRedactor:
    """Redacts personally identifiable information from text."""

    # Regular expressions for common PII patterns
    EMAIL_PATTERN = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    PHONE_PATTERN = r'\b(?:\+?1[-.]?)?\(?([0-9]{3})\)?[-.]?([0-9]{3})[-.]?([0-9]{4})\b'
    SSN_PATTERN = r'\b\d{3}-\d{2}-\d{4}\b'
    CREDIT_CARD_PATTERN = r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b'
    IP_ADDRESS_PATTERN = r'\b(?:\d{1,3}\.){3}\d{1,3}\b'

    def __init__(self, enabled: bool = True):
        """
        Initialize PII redactor.

        Args:
            enabled: Whether PII redaction is enabled
        """
        self.enabled = enabled

    def redact(self, text: str) -> str:
        """
        Redact PII from text.

        Args:
            text: Input text

        Returns:
            Text with PII redacted
        """
        if not self.enabled:
            return text

        # Redact emails
        text = re.sub(self.EMAIL_PATTERN, '[EMAIL_REDACTED]', text)

        # Redact phone numbers
        text = re.sub(self.PHONE_PATTERN, '[PHONE_REDACTED]', text)

        # Redact SSNs
        text = re.sub(self.SSN_PATTERN, '[SSN_REDACTED]', text)

        # Redact credit card numbers
        text = re.sub(self.CREDIT_CARD_PATTERN, '[CC_REDACTED]', text)

        # Redact IP addresses
        text = re.sub(self.IP_ADDRESS_PATTERN, '[IP_REDACTED]', text)

        return text

    def redact_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Recursively redact PII from dictionary values.

        Args:
            data: Dictionary with potential PII

        Returns:
            Dictionary with PII redacted
        """
        if not self.enabled:
            return data

        redacted = {}
        for key, value in data.items():
            if isinstance(value, str):
                redacted[key] = self.redact(value)
            elif isinstance(value, dict):
                redacted[key] = self.redact_dict(value)
            elif isinstance(value, list):
                redacted[key] = [
                    self.redact(item) if isinstance(item, str)
                    else self.redact_dict(item) if isinstance(item, dict)
                    else item
                    for item in value
                ]
            else:
                redacted[key] = value

        return redacted


class TextCleaner:
    """Cleans and preprocesses text for embedding and analysis."""

    @staticmethod
    def clean_ticket_text(text: str) -> str:
        """
        Clean ticket text for embedding.

        Args:
            text: Raw ticket text

        Returns:
            Cleaned text
        """
        if not text:
            return ""

        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)

        # Remove special characters but keep basic punctuation
        text = re.sub(r'[^\w\s.,!?-]', '', text)

        # Strip leading/trailing whitespace
        text = text.strip()

        return text

    @staticmethod
    def extract_keywords(text: str, top_n: int = 10) -> List[str]:
        """
        Extract keywords from text (simple version).

        Args:
            text: Input text
            top_n: Number of top keywords to extract

        Returns:
            List of keywords
        """
        # Remove common stop words
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at',
            'to', 'for', 'of', 'with', 'by', 'from', 'is', 'was',
            'are', 'were', 'been', 'be', 'have', 'has', 'had', 'do',
            'does', 'did', 'will', 'would', 'could', 'should', 'may',
            'might', 'can', 'this', 'that', 'these', 'those'
        }

        # Tokenize and filter
        words = re.findall(r'\b[a-z]{3,}\b', text.lower())
        keywords = [w for w in words if w not in stop_words]

        # Count frequency
        word_freq = {}
        for word in keywords:
            word_freq[word] = word_freq.get(word, 0) + 1

        # Sort by frequency and return top N
        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        return [word for word, _ in sorted_words[:top_n]]

    @staticmethod
    def combine_ticket_fields(
        subject: str,
        description: str,
        resolution: str = "",
        priority: str = "",
        category: str = ""
    ) -> str:
        """
        Combine ticket fields into a single text for embedding.

        Args:
            subject: Ticket subject
            description: Ticket description
            resolution: Resolution text (optional)
            priority: Priority level (optional)
            category: Category/type (optional)

        Returns:
            Combined text
        """
        parts = []

        if subject:
            parts.append(f"Subject: {subject}")

        if description:
            parts.append(f"Description: {description}")

        if category:
            parts.append(f"Category: {category}")

        if priority:
            parts.append(f"Priority: {priority}")

        if resolution:
            parts.append(f"Resolution: {resolution}")

        return " | ".join(parts)


def truncate_text(text: str, max_length: int = 1000, ellipsis: str = "...") -> str:
    """
    Truncate text to maximum length.

    Args:
        text: Input text
        max_length: Maximum length
        ellipsis: String to append if truncated

    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text

    return text[:max_length - len(ellipsis)] + ellipsis


def extract_ticket_id_from_text(text: str) -> List[str]:
    """
    Extract ticket IDs from text (both Salesforce and JIRA formats).

    Args:
        text: Text to search

    Returns:
        List of found ticket IDs
    """
    # Salesforce pattern: SF-12345
    sf_pattern = r'\bSF-\d{5,}\b'

    # JIRA pattern: PROJ-1234
    jira_pattern = r'\b[A-Z]{2,}-\d+\b'

    sf_ids = re.findall(sf_pattern, text, re.IGNORECASE)
    jira_ids = re.findall(jira_pattern, text)

    # Combine and deduplicate
    all_ids = list(set(sf_ids + jira_ids))

    return all_ids
