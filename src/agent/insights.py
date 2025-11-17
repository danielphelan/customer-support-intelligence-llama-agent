"""
Weekly insights and pattern detection for support tickets.
"""

from typing import Dict, Any, List
from datetime import datetime, timedelta
from collections import Counter
from dataclasses import dataclass

from src.vector_db.qdrant_client import QdrantVectorDB
from src.mcp_clients.salesforce_client import SalesforceMCPClient
from src.mcp_clients.jira_client import JiraMCPClient
from src.llm.ollama_client import OllamaClient
from src.utils.logger import get_logger
from src.utils.helpers import get_date_range, calculate_resolution_time, parse_datetime

logger = get_logger(__name__)


@dataclass
class WeeklyInsightsReport:
    """Weekly insights report data."""

    period_start: str
    period_end: str
    total_tickets: int
    top_issues: List[Dict[str, Any]]
    trending_problems: List[Dict[str, Any]]
    escalation_metrics: Dict[str, Any]
    resolution_metrics: Dict[str, Any]
    recommendations: List[str]
    generated_at: str


class WeeklyInsightsGenerator:
    """
    Generates weekly insights from support tickets.
    Identifies patterns, trends, and systemic issues.
    """

    def __init__(self):
        """Initialize insights generator."""
        self.vector_db = QdrantVectorDB()
        self.salesforce = SalesforceMCPClient()
        self.jira = JiraMCPClient()
        self.ollama = OllamaClient()

        logger.info("Weekly Insights Generator initialized")

    def generate_report(
        self,
        days: int = 7,
        include_jira: bool = True
    ) -> WeeklyInsightsReport:
        """
        Generate weekly insights report.

        Args:
            days: Number of days to analyze
            include_jira: Whether to include JIRA data

        Returns:
            WeeklyInsightsReport with analysis
        """
        logger.info(f"Generating insights report for last {days} days")

        # Get date range
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)

        # Fetch tickets from Salesforce
        sf_tickets = self.salesforce.query_cases(
            since_date=start_date,
            limit=1000
        )

        logger.info(f"Retrieved {len(sf_tickets)} Salesforce tickets")

        # Analyze patterns
        top_issues = self._identify_top_issues(sf_tickets)
        trending = self._identify_trending_issues(sf_tickets)
        escalation_metrics = self._calculate_escalation_metrics(sf_tickets)
        resolution_metrics = self._calculate_resolution_metrics(sf_tickets)

        # Generate AI recommendations
        recommendations = self._generate_recommendations(
            sf_tickets,
            top_issues,
            trending
        )

        # Create report
        report = WeeklyInsightsReport(
            period_start=start_date.isoformat(),
            period_end=end_date.isoformat(),
            total_tickets=len(sf_tickets),
            top_issues=top_issues,
            trending_problems=trending,
            escalation_metrics=escalation_metrics,
            resolution_metrics=resolution_metrics,
            recommendations=recommendations,
            generated_at=datetime.utcnow().isoformat()
        )

        logger.info("Insights report generated successfully")

        return report

    def _identify_top_issues(
        self,
        tickets: List[Dict[str, Any]],
        top_n: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Identify top recurring issues by category/subject.

        Args:
            tickets: List of tickets
            top_n: Number of top issues to return

        Returns:
            List of top issues with counts
        """
        # Count by category
        categories = Counter([t.get('category', 'Unknown') for t in tickets])

        # Count by priority
        priorities = Counter([t.get('priority', 'Unknown') for t in tickets])

        top_issues = []
        for category, count in categories.most_common(top_n):
            percentage = (count / len(tickets)) * 100 if tickets else 0
            top_issues.append({
                'category': category,
                'count': count,
                'percentage': round(percentage, 1)
            })

        return top_issues

    def _identify_trending_issues(
        self,
        tickets: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Identify trending issues (increasing frequency).

        Args:
            tickets: List of tickets

        Returns:
            List of trending issues
        """
        # Group tickets by category and date
        from collections import defaultdict

        category_by_date = defaultdict(lambda: defaultdict(int))

        for ticket in tickets:
            try:
                created_date = parse_datetime(ticket.get('created_date', ''))
                date_key = created_date.strftime('%Y-%m-%d')
                category = ticket.get('category', 'Unknown')
                category_by_date[category][date_key] += 1
            except Exception:
                continue

        # Identify categories with increasing trends
        trending = []
        for category, date_counts in category_by_date.items():
            if len(date_counts) < 2:
                continue

            # Simple trend: compare recent vs earlier counts
            dates = sorted(date_counts.keys())
            mid_point = len(dates) // 2
            early_count = sum(date_counts[d] for d in dates[:mid_point])
            recent_count = sum(date_counts[d] for d in dates[mid_point:])

            if recent_count > early_count * 1.5:  # 50% increase
                trending.append({
                    'category': category,
                    'early_count': early_count,
                    'recent_count': recent_count,
                    'increase_percentage': round(((recent_count - early_count) / early_count) * 100, 1)
                })

        # Sort by increase percentage
        trending.sort(key=lambda x: x['increase_percentage'], reverse=True)

        return trending[:5]

    def _calculate_escalation_metrics(
        self,
        tickets: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Calculate escalation metrics.

        Args:
            tickets: List of tickets

        Returns:
            Escalation metrics dictionary
        """
        total = len(tickets)
        if total == 0:
            return {
                'total_tickets': 0,
                'escalated_count': 0,
                'escalation_rate': 0.0
            }

        # Count escalated tickets (you would check for actual escalation field)
        # For now, using priority as proxy
        high_priority = sum(1 for t in tickets if t.get('priority') == 'High')
        critical_priority = sum(1 for t in tickets if t.get('priority') == 'Critical')
        escalated = high_priority + critical_priority

        escalation_rate = (escalated / total) * 100

        return {
            'total_tickets': total,
            'escalated_count': escalated,
            'escalation_rate': round(escalation_rate, 1)
        }

    def _calculate_resolution_metrics(
        self,
        tickets: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Calculate resolution time metrics.

        Args:
            tickets: List of tickets

        Returns:
            Resolution metrics dictionary
        """
        resolution_times = []

        for ticket in tickets:
            try:
                if ticket.get('created_date') and ticket.get('resolved_date'):
                    created = parse_datetime(ticket['created_date'])
                    resolved = parse_datetime(ticket['resolved_date'])
                    hours = calculate_resolution_time(created, resolved)
                    if hours is not None:
                        resolution_times.append(hours)
            except Exception:
                continue

        if not resolution_times:
            return {
                'average_resolution_hours': 0.0,
                'min_resolution_hours': 0.0,
                'max_resolution_hours': 0.0,
                'resolved_count': 0
            }

        return {
            'average_resolution_hours': round(sum(resolution_times) / len(resolution_times), 2),
            'min_resolution_hours': round(min(resolution_times), 2),
            'max_resolution_hours': round(max(resolution_times), 2),
            'resolved_count': len(resolution_times)
        }

    def _generate_recommendations(
        self,
        tickets: List[Dict[str, Any]],
        top_issues: List[Dict[str, Any]],
        trending: List[Dict[str, Any]]
    ) -> List[str]:
        """
        Generate AI-powered recommendations.

        Args:
            tickets: List of tickets
            top_issues: Top issues data
            trending: Trending issues data

        Returns:
            List of recommendations
        """
        # Use LLM to generate insights
        summary = self.ollama.summarize_tickets(tickets, summary_type="weekly")

        # Parse recommendations from summary (simplified)
        recommendations = [
            f"Address top issue: {top_issues[0]['category']}" if top_issues else "Monitor ticket trends",
            f"Investigate trending increase in: {trending[0]['category']}" if trending else "No significant trends",
            "Update knowledge base for recurring issues"
        ]

        return recommendations

    def format_report_text(self, report: WeeklyInsightsReport) -> str:
        """
        Format report as readable text.

        Args:
            report: Report data

        Returns:
            Formatted text
        """
        text = f"""
# Weekly Support Insights Report
**Period:** {report.period_start} to {report.period_end}
**Total Tickets:** {report.total_tickets}

## Top Issues
"""
        for issue in report.top_issues:
            text += f"- {issue['category']}: {issue['count']} tickets ({issue['percentage']}%)\n"

        text += "\n## Trending Problems\n"
        for trend in report.trending_problems:
            text += f"- {trend['category']}: +{trend['increase_percentage']}% increase\n"

        text += f"\n## Escalation Metrics\n"
        text += f"- Escalation Rate: {report.escalation_metrics['escalation_rate']}%\n"
        text += f"- Escalated Tickets: {report.escalation_metrics['escalated_count']}/{report.escalation_metrics['total_tickets']}\n"

        text += f"\n## Resolution Metrics\n"
        text += f"- Average Resolution Time: {report.resolution_metrics['average_resolution_hours']} hours\n"
        text += f"- Resolved Tickets: {report.resolution_metrics['resolved_count']}\n"

        text += "\n## Recommendations\n"
        for rec in report.recommendations:
            text += f"- {rec}\n"

        return text
