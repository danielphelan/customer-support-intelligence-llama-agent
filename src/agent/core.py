"""
Core agent logic for the Customer Support Intelligence Agent.
Orchestrates ticket analysis, RAG retrieval, and response generation.
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from datetime import datetime

from src.llm.ollama_client import OllamaClient, TaskType
from src.vector_db.qdrant_client import QdrantVectorDB, SimilarTicket
from src.mcp_clients.salesforce_client import SalesforceMCPClient
from src.mcp_clients.jira_client import JiraMCPClient
from src.mcp_clients.github_client import GitHubMCPClient
from src.utils.config import get_config
from src.utils.logger import get_logger
from src.utils.text_processing import PIIRedactor, TextCleaner
from src.utils.helpers import calculate_confidence_score, generate_session_id

logger = get_logger(__name__)


@dataclass
class TicketAnalysisResult:
    """Result of ticket analysis."""

    ticket_id: str
    root_cause: str
    confidence_score: float
    similar_tickets: List[SimilarTicket]
    recommended_solution: str
    customer_response: str
    escalate_to_tier2: bool
    analysis_timestamp: str
    session_id: str


class SupportIntelligenceAgent:
    """
    Main agent class for customer support intelligence.
    Analyzes tickets, retrieves similar cases, and generates recommendations.
    """

    def __init__(self):
        """Initialize the support intelligence agent."""
        self.config = get_config()

        # Initialize components
        self.ollama = OllamaClient()
        self.vector_db = QdrantVectorDB()
        self.salesforce = SalesforceMCPClient()
        self.jira = JiraMCPClient()
        self.github = GitHubMCPClient()

        # Initialize utilities
        self.pii_redactor = PIIRedactor(enabled=self.config.security.enable_pii_redaction)
        self.text_cleaner = TextCleaner()

        # Agent configuration
        self.confidence_threshold = self.config.agent.confidence_threshold
        self.similarity_threshold = self.config.agent.rag_similarity_threshold
        self.top_k = self.config.agent.rag_top_k
        self.enable_auto_reply = self.config.agent.enable_auto_reply
        self.enable_internal_notes = self.config.agent.enable_internal_notes

        logger.info("Support Intelligence Agent initialized")

    def analyze_ticket(
        self,
        ticket_id: str,
        auto_post: bool = False,
        confidence_threshold: Optional[int] = None
    ) -> TicketAnalysisResult:
        """
        Analyze a support ticket and generate recommendations.

        Args:
            ticket_id: Salesforce ticket ID
            auto_post: Whether to automatically post results to Salesforce
            confidence_threshold: Override default confidence threshold

        Returns:
            TicketAnalysisResult with analysis and recommendations
        """
        session_id = generate_session_id("ticket-analysis")
        logger.info(f"[{session_id}] Starting ticket analysis: {ticket_id}")

        # Step 1: Fetch ticket details from Salesforce
        logger.info(f"[{session_id}] Fetching ticket details from Salesforce")
        ticket_data = self.salesforce.get_case_details(ticket_id)

        if not ticket_data:
            raise ValueError(f"Ticket not found: {ticket_id}")

        # Step 2: Clean and prepare ticket text
        logger.info(f"[{session_id}] Preparing ticket text")
        ticket_text = self.text_cleaner.combine_ticket_fields(
            subject=ticket_data.get('subject', ''),
            description=ticket_data.get('description', ''),
            priority=ticket_data.get('priority', ''),
            category=ticket_data.get('category', '')
        )

        # Redact PII if enabled
        ticket_text_clean = self.pii_redactor.redact(ticket_text)

        # Step 3: Generate embedding and search for similar tickets
        logger.info(f"[{session_id}] Searching for similar tickets (RAG)")
        query_vector = self.ollama.generate_embedding(ticket_text_clean)

        similar_tickets = self.vector_db.search_similar_tickets(
            query_vector=query_vector,
            top_k=self.top_k,
            similarity_threshold=self.similarity_threshold
        )

        logger.info(f"[{session_id}] Found {len(similar_tickets)} similar tickets")

        # Step 4: Check for linked JIRA issues
        logger.info(f"[{session_id}] Checking for linked JIRA issues")
        jira_issues = self.jira.find_linked_issues(ticket_id)

        # Step 5: Perform root cause analysis
        logger.info(f"[{session_id}] Analyzing root cause")
        similar_tickets_data = [
            {
                'ticket_id': st.ticket_id,
                'subject': st.subject,
                'description': st.description,
                'resolution': st.resolution,
                'score': st.score,
                'tier': st.tier
            }
            for st in similar_tickets
        ]

        root_cause_analysis = self.ollama.analyze_root_cause(
            ticket_description=ticket_text_clean,
            similar_tickets=similar_tickets_data
        )

        # Step 6: Calculate confidence score
        similarity_scores = [st.score for st in similar_tickets]
        resolution_matches = sum(
            1 for st in similar_tickets
            if st.status in ['Closed', 'Resolved', 'Done'] and st.resolution
        )

        confidence = calculate_confidence_score(
            similarity_scores=similarity_scores,
            resolution_matches=resolution_matches,
            total_similar_tickets=len(similar_tickets)
        )

        logger.info(f"[{session_id}] Confidence score: {confidence}%")

        # Step 7: Generate recommended solution
        logger.info(f"[{session_id}] Generating solution recommendation")
        recommended_solution = self._generate_solution(
            similar_tickets=similar_tickets,
            root_cause_analysis=root_cause_analysis,
            confidence=confidence
        )

        # Step 8: Determine if escalation is needed
        escalate = self._should_escalate(
            confidence=confidence,
            similar_tickets=similar_tickets,
            jira_issues=jira_issues
        )

        logger.info(f"[{session_id}] Escalation recommended: {escalate}")

        # Step 9: Generate customer response
        logger.info(f"[{session_id}] Generating customer response")
        customer_response = self.ollama.generate_customer_response(
            ticket_description=ticket_text,
            recommended_solution=recommended_solution,
            customer_name=ticket_data.get('customer_name')
        )

        # Step 10: Create analysis result
        result = TicketAnalysisResult(
            ticket_id=ticket_id,
            root_cause=root_cause_analysis,
            confidence_score=confidence,
            similar_tickets=similar_tickets,
            recommended_solution=recommended_solution,
            customer_response=customer_response,
            escalate_to_tier2=escalate,
            analysis_timestamp=datetime.utcnow().isoformat(),
            session_id=session_id
        )

        # Step 11: Auto-post if requested and confidence is high enough
        threshold = confidence_threshold or self.confidence_threshold
        if auto_post and self.enable_internal_notes:
            self._post_to_salesforce(result, threshold)

        logger.info(f"[{session_id}] Ticket analysis complete")

        return result

    def _generate_solution(
        self,
        similar_tickets: List[SimilarTicket],
        root_cause_analysis: str,
        confidence: float
    ) -> str:
        """
        Generate solution recommendation based on similar tickets.

        Args:
            similar_tickets: List of similar tickets
            root_cause_analysis: Root cause analysis text
            confidence: Confidence score

        Returns:
            Recommended solution text
        """
        if not similar_tickets:
            return "No similar historical tickets found. Manual investigation required."

        # Aggregate resolutions from similar tickets
        resolutions = []
        for ticket in similar_tickets[:5]:  # Top 5
            if ticket.resolution:
                resolutions.append(f"- {ticket.resolution} (from {ticket.ticket_id})")

        if not resolutions:
            return "Similar tickets found but no documented resolutions. Escalation recommended."

        solution = f"""Based on {len(similar_tickets)} similar historical tickets:

**Recommended Resolution Steps:**
{chr(10).join(resolutions)}

**Root Cause:**
{root_cause_analysis[:500]}...

**Confidence:** {confidence}%
"""
        return solution

    def _should_escalate(
        self,
        confidence: float,
        similar_tickets: List[SimilarTicket],
        jira_issues: List[Dict[str, Any]]
    ) -> bool:
        """
        Determine if ticket should be escalated to Tier 2.

        Args:
            confidence: Confidence score
            similar_tickets: Similar tickets
            jira_issues: Linked JIRA issues

        Returns:
            True if escalation is recommended
        """
        # Escalate if confidence is low
        if confidence < 70:
            logger.info("Escalation: Low confidence score")
            return True

        # Escalate if there are open JIRA issues
        open_jira = [j for j in jira_issues if j.get('status') not in ['Done', 'Closed', 'Resolved']]
        if open_jira:
            logger.info("Escalation: Open JIRA issues found")
            return True

        # Escalate if no resolved similar tickets
        resolved_count = sum(
            1 for st in similar_tickets
            if st.status in ['Closed', 'Resolved', 'Done']
        )
        if resolved_count == 0:
            logger.info("Escalation: No resolved similar tickets")
            return True

        return False

    def _post_to_salesforce(
        self,
        result: TicketAnalysisResult,
        confidence_threshold: int
    ):
        """
        Post analysis result to Salesforce as internal note.

        Args:
            result: Analysis result
            confidence_threshold: Minimum confidence for auto-posting
        """
        if result.confidence_score < confidence_threshold:
            logger.info(f"Skipping auto-post: confidence {result.confidence_score}% < threshold {confidence_threshold}%")
            return

        # Format internal note
        note = self._format_internal_note(result)

        # Post to Salesforce
        success = self.salesforce.create_case_comment(
            case_id=result.ticket_id,
            comment=note,
            is_public=False
        )

        if success:
            logger.info(f"Posted analysis to Salesforce: {result.ticket_id}")
        else:
            logger.error(f"Failed to post analysis to Salesforce: {result.ticket_id}")

    def _format_internal_note(self, result: TicketAnalysisResult) -> str:
        """
        Format analysis result as Salesforce internal note.

        Args:
            result: Analysis result

        Returns:
            Formatted note text
        """
        note = f"""🤖 **Support Intelligence Agent - Analysis Report**

**Ticket:** {result.ticket_id}
**Confidence:** {result.confidence_score}%
**Timestamp:** {result.analysis_timestamp}

---

### 🔍 Root Cause Analysis
{result.root_cause[:1000]}

---

### 📋 Similar Cases Found
Found {len(result.similar_tickets)} similar historical tickets:
"""

        for i, ticket in enumerate(result.similar_tickets[:3], 1):
            note += f"\n{i}. {ticket.ticket_id} (similarity: {ticket.score:.2f}) - {ticket.status}"

        note += f"""

---

### ✅ Recommended Solution
{result.recommended_solution[:1000]}

---

### ⚠️ Escalation
{"⚠️ **ESCALATE TO TIER 2**" if result.escalate_to_tier2 else "✅ Can be resolved at Tier 1"}

---

### 📧 Suggested Customer Response
{result.customer_response[:500]}...

---
*Analysis Session: {result.session_id}*
"""

        return note

    def health_check(self) -> Dict[str, bool]:
        """
        Check health of all components.

        Returns:
            Dictionary of component health statuses
        """
        logger.info("Running health check on all components")

        health = {
            'ollama': self.ollama.health_check(),
            'qdrant': self.vector_db.health_check(),
            'salesforce': self.salesforce.health_check(),
            'jira': self.jira.health_check(),
            'github': self.github.health_check()
        }

        all_healthy = all(health.values())
        logger.info(f"Health check complete. All healthy: {all_healthy}")

        return health
