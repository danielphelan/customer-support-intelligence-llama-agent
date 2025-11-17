"""
Helper utilities for the Customer Support Intelligence Agent.
"""

import hashlib
import json
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import pytz


def generate_session_id(prefix: str = "session") -> str:
    """
    Generate a unique session ID.

    Args:
        prefix: Prefix for the session ID

    Returns:
        Unique session ID
    """
    timestamp = datetime.utcnow().isoformat()
    hash_input = f"{prefix}-{timestamp}".encode()
    hash_digest = hashlib.md5(hash_input).hexdigest()[:12]
    return f"{prefix}-{hash_digest}"


def calculate_confidence_score(
    similarity_scores: List[float],
    resolution_matches: int,
    total_similar_tickets: int
) -> float:
    """
    Calculate confidence score for ticket analysis.

    Args:
        similarity_scores: List of similarity scores from RAG
        resolution_matches: Number of similar tickets with successful resolutions
        total_similar_tickets: Total number of similar tickets found

    Returns:
        Confidence score (0-100)
    """
    if not similarity_scores:
        return 0.0

    # Average similarity score (0-1)
    avg_similarity = sum(similarity_scores) / len(similarity_scores)

    # Resolution match rate (0-1)
    resolution_rate = resolution_matches / total_similar_tickets if total_similar_tickets > 0 else 0

    # Weighted combination (similarity 60%, resolution rate 40%)
    confidence = (avg_similarity * 0.6 + resolution_rate * 0.4) * 100

    return round(confidence, 2)


def parse_datetime(date_str: str, timezone: str = "UTC") -> datetime:
    """
    Parse datetime string to datetime object.

    Args:
        date_str: Datetime string in ISO format
        timezone: Timezone name

    Returns:
        Datetime object
    """
    tz = pytz.timezone(timezone)

    # Try ISO format first
    try:
        dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        return dt.astimezone(tz)
    except ValueError:
        pass

    # Try common formats
    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d",
        "%m/%d/%Y %H:%M:%S",
        "%m/%d/%Y"
    ]

    for fmt in formats:
        try:
            dt = datetime.strptime(date_str, fmt)
            return tz.localize(dt)
        except ValueError:
            continue

    raise ValueError(f"Unable to parse datetime: {date_str}")


def get_date_range(days: int = 7, end_date: Optional[datetime] = None) -> tuple:
    """
    Get date range for a number of days back.

    Args:
        days: Number of days to go back
        end_date: End date (defaults to now)

    Returns:
        Tuple of (start_date, end_date)
    """
    if end_date is None:
        end_date = datetime.utcnow()

    start_date = end_date - timedelta(days=days)

    return start_date, end_date


def format_ticket_summary(ticket_data: Dict[str, Any]) -> str:
    """
    Format ticket data into a readable summary.

    Args:
        ticket_data: Ticket data dictionary

    Returns:
        Formatted summary string
    """
    summary = []

    if 'ticket_id' in ticket_data:
        summary.append(f"Ticket ID: {ticket_data['ticket_id']}")

    if 'subject' in ticket_data:
        summary.append(f"Subject: {ticket_data['subject']}")

    if 'priority' in ticket_data:
        summary.append(f"Priority: {ticket_data['priority']}")

    if 'status' in ticket_data:
        summary.append(f"Status: {ticket_data['status']}")

    if 'created_date' in ticket_data:
        summary.append(f"Created: {ticket_data['created_date']}")

    if 'description' in ticket_data:
        desc = ticket_data['description']
        if len(desc) > 200:
            desc = desc[:200] + "..."
        summary.append(f"Description: {desc}")

    return "\n".join(summary)


def safe_json_loads(json_str: str, default: Any = None) -> Any:
    """
    Safely load JSON string.

    Args:
        json_str: JSON string
        default: Default value if parsing fails

    Returns:
        Parsed JSON or default value
    """
    try:
        return json.loads(json_str)
    except (json.JSONDecodeError, TypeError):
        return default


def safe_json_dumps(obj: Any, default: str = "{}") -> str:
    """
    Safely dump object to JSON string.

    Args:
        obj: Object to serialize
        default: Default value if serialization fails

    Returns:
        JSON string or default value
    """
    try:
        return json.dumps(obj, indent=2, default=str)
    except (TypeError, ValueError):
        return default


def batch_list(items: List[Any], batch_size: int) -> List[List[Any]]:
    """
    Split list into batches.

    Args:
        items: List to batch
        batch_size: Size of each batch

    Returns:
        List of batches
    """
    return [items[i:i + batch_size] for i in range(0, len(items), batch_size)]


def deduplicate_tickets(tickets: List[Dict[str, Any]], key: str = 'ticket_id') -> List[Dict[str, Any]]:
    """
    Remove duplicate tickets based on a key.

    Args:
        tickets: List of ticket dictionaries
        key: Key to use for deduplication

    Returns:
        Deduplicated list of tickets
    """
    seen = set()
    unique_tickets = []

    for ticket in tickets:
        ticket_key = ticket.get(key)
        if ticket_key and ticket_key not in seen:
            seen.add(ticket_key)
            unique_tickets.append(ticket)

    return unique_tickets


def calculate_resolution_time(created_date: datetime, resolved_date: Optional[datetime]) -> Optional[float]:
    """
    Calculate resolution time in hours.

    Args:
        created_date: Ticket creation datetime
        resolved_date: Ticket resolution datetime

    Returns:
        Resolution time in hours or None if not resolved
    """
    if not resolved_date:
        return None

    delta = resolved_date - created_date
    hours = delta.total_seconds() / 3600

    return round(hours, 2)


def extract_metadata_from_ticket(ticket: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract important metadata from ticket for analytics.

    Args:
        ticket: Ticket dictionary

    Returns:
        Metadata dictionary
    """
    metadata = {
        'ticket_id': ticket.get('ticket_id'),
        'tier': ticket.get('tier', 'unknown'),
        'priority': ticket.get('priority', 'unknown'),
        'status': ticket.get('status', 'unknown'),
        'category': ticket.get('category', 'unknown'),
        'created_date': ticket.get('created_date'),
        'resolved_date': ticket.get('resolved_date'),
    }

    # Calculate resolution time if possible
    if ticket.get('created_date') and ticket.get('resolved_date'):
        try:
            created = parse_datetime(ticket['created_date'])
            resolved = parse_datetime(ticket['resolved_date'])
            metadata['resolution_time_hours'] = calculate_resolution_time(created, resolved)
        except (ValueError, TypeError):
            metadata['resolution_time_hours'] = None

    return metadata
