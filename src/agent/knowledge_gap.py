"""
Knowledge base gap detection and article generation.
"""

from typing import List, Dict, Any
from dataclasses import dataclass
from datetime import datetime, timedelta

from src.vector_db.qdrant_client import QdrantVectorDB
from src.mcp_clients.salesforce_client import SalesforceMCPClient
from src.llm.ollama_client import OllamaClient, TaskType
from src.utils.logger import get_logger
from src.utils.text_processing import TextCleaner

logger = get_logger(__name__)


@dataclass
class KnowledgeBaseArticle:
    """Draft knowledge base article."""

    title: str
    category: str
    symptom_description: str
    resolution_steps: str
    related_tickets: List[str]
    created_at: str
    confidence: float


class KnowledgeGapDetector:
    """
    Detects gaps in knowledge base and generates article drafts.
    """

    def __init__(self):
        """Initialize knowledge gap detector."""
        self.vector_db = QdrantVectorDB()
        self.salesforce = SalesforceMCPClient()
        self.ollama = OllamaClient()
        self.text_cleaner = TextCleaner()

        logger.info("Knowledge Gap Detector initialized")

    def find_knowledge_gaps(
        self,
        days: int = 30,
        min_occurrences: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Find topics that lack knowledge base documentation.

        Args:
            days: Number of days to look back
            min_occurrences: Minimum ticket occurrences to consider

        Returns:
            List of knowledge gaps with ticket counts
        """
        logger.info(f"Finding knowledge gaps (last {days} days, min {min_occurrences} occurrences)")

        # Get resolved tickets
        start_date = datetime.utcnow() - timedelta(days=days)
        tickets = self.salesforce.query_cases(
            since_date=start_date,
            status="Closed",
            limit=500
        )

        logger.info(f"Retrieved {len(tickets)} resolved tickets")

        # Group by category and identify frequent issues
        from collections import defaultdict

        category_tickets = defaultdict(list)
        for ticket in tickets:
            if ticket.get('resolution'):  # Only tickets with documented resolution
                category = ticket.get('category', 'Unknown')
                category_tickets[category].append(ticket)

        # Identify gaps (frequent issues without KB articles)
        gaps = []
        for category, cat_tickets in category_tickets.items():
            if len(cat_tickets) >= min_occurrences:
                # Check if KB article exists (simplified - in production, query actual KB)
                has_kb_article = self._check_kb_article_exists(category)

                if not has_kb_article:
                    gaps.append({
                        'category': category,
                        'ticket_count': len(cat_tickets),
                        'sample_tickets': [t['case_id'] for t in cat_tickets[:5]],
                        'tickets_data': cat_tickets
                    })

        logger.info(f"Found {len(gaps)} knowledge gaps")

        return gaps

    def generate_kb_article_draft(
        self,
        category: str,
        related_tickets: List[Dict[str, Any]]
    ) -> KnowledgeBaseArticle:
        """
        Generate a draft knowledge base article from similar resolved tickets.

        Args:
            category: Issue category
            related_tickets: Related tickets with resolutions

        Returns:
            Draft KB article
        """
        logger.info(f"Generating KB article draft for: {category}")

        # Combine ticket information
        symptom_examples = []
        resolution_examples = []

        for ticket in related_tickets[:5]:  # Use top 5
            symptom_examples.append(ticket.get('description', ''))
            if ticket.get('resolution'):
                resolution_examples.append(ticket.get('resolution'))

        # Generate article using LLM
        article_content = self._generate_article_content(
            category=category,
            symptoms=symptom_examples,
            resolutions=resolution_examples
        )

        # Parse generated content
        title, symptom_desc, resolution_steps = self._parse_article_content(article_content)

        # Calculate confidence based on resolution similarity
        confidence = self._calculate_article_confidence(related_tickets)

        article = KnowledgeBaseArticle(
            title=title or f"Resolving {category} Issues",
            category=category,
            symptom_description=symptom_desc,
            resolution_steps=resolution_steps,
            related_tickets=[t['case_id'] for t in related_tickets],
            created_at=datetime.utcnow().isoformat(),
            confidence=confidence
        )

        logger.info(f"KB article draft generated (confidence: {confidence}%)")

        return article

    def _check_kb_article_exists(self, category: str) -> bool:
        """
        Check if KB article exists for category.

        Args:
            category: Category to check

        Returns:
            True if article exists, False otherwise
        """
        # Placeholder implementation
        # In production, query actual knowledge base system
        # For now, assume no articles exist to demonstrate gap detection
        return False

    def _generate_article_content(
        self,
        category: str,
        symptoms: List[str],
        resolutions: List[str]
    ) -> str:
        """
        Generate article content using LLM.

        Args:
            category: Issue category
            symptoms: List of symptom descriptions
            resolutions: List of resolutions

        Returns:
            Generated article content
        """
        system_prompt = """You are a technical writer creating knowledge base articles for customer support.
Generate clear, step-by-step documentation that helps support agents resolve customer issues."""

        symptoms_text = "\n".join([f"- {s[:200]}" for s in symptoms if s])
        resolutions_text = "\n".join([f"- {r[:200]}" for r in resolutions if r])

        prompt = f"""Create a knowledge base article for the following issue category:

**Category:** {category}

**Customer-Reported Symptoms:**
{symptoms_text}

**Successful Resolutions:**
{resolutions_text}

Generate a KB article with:
1. Title (clear and descriptive)
2. Symptom Description (what customers experience)
3. Resolution Steps (clear, numbered steps)

Format:
---
TITLE: [Your title here]
---
SYMPTOMS:
[Describe the symptoms customers report]
---
RESOLUTION:
1. [First step]
2. [Second step]
...
---"""

        content = self.ollama.generate(
            prompt=prompt,
            task_type=TaskType.GENERATE_RESPONSE,
            system_prompt=system_prompt,
            temperature=0.5
        )

        return content

    def _parse_article_content(self, content: str) -> tuple:
        """
        Parse generated article content into components.

        Args:
            content: Generated content

        Returns:
            Tuple of (title, symptoms, resolution)
        """
        # Simple parsing (can be improved with structured output)
        title = ""
        symptoms = ""
        resolution = ""

        sections = content.split("---")
        for section in sections:
            if "TITLE:" in section:
                title = section.split("TITLE:")[1].strip()
            elif "SYMPTOMS:" in section:
                symptoms = section.split("SYMPTOMS:")[1].strip()
            elif "RESOLUTION:" in section:
                resolution = section.split("RESOLUTION:")[1].strip()

        return title, symptoms, resolution

    def _calculate_article_confidence(
        self,
        tickets: List[Dict[str, Any]]
    ) -> float:
        """
        Calculate confidence score for article.

        Args:
            tickets: Related tickets

        Returns:
            Confidence score (0-100)
        """
        # Base confidence on number of similar resolutions
        resolutions = [t.get('resolution', '') for t in tickets if t.get('resolution')]

        if not resolutions:
            return 0.0

        # Simple confidence: more tickets = higher confidence
        base_confidence = min(len(resolutions) * 15, 85)

        # Check resolution similarity (simplified)
        # In production, use embeddings to measure similarity
        unique_resolutions = len(set(resolutions))
        similarity_factor = 1 - (unique_resolutions / len(resolutions))

        confidence = base_confidence * (0.7 + 0.3 * similarity_factor)

        return round(confidence, 1)

    def export_kb_article_markdown(self, article: KnowledgeBaseArticle) -> str:
        """
        Export KB article as markdown.

        Args:
            article: KB article

        Returns:
            Markdown formatted article
        """
        markdown = f"""# {article.title}

**Category:** {article.category}
**Confidence:** {article.confidence}%
**Related Tickets:** {', '.join(article.related_tickets)}
**Generated:** {article.created_at}

## Symptoms

{article.symptom_description}

## Resolution Steps

{article.resolution_steps}

## Notes

This article was automatically generated from {len(article.related_tickets)} similar resolved support tickets.
Please review and edit before publishing to the knowledge base.

---
*Auto-generated by Support Intelligence Agent*
"""
        return markdown
