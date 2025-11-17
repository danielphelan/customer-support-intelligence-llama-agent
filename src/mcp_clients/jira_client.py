"""
JIRA MCP client for accessing Tier 2 engineering issues.
This is a simplified implementation that can be extended with actual JIRA API integration.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

from src.utils.config import get_config
from src.utils.logger import get_logger

logger = get_logger(__name__)


class JiraMCPClient:
    """
    Client for interacting with JIRA via MCP (Model Context Protocol).

    Note: This is a simplified implementation. In production, this would connect
    to an actual JIRA MCP server or use the JIRA REST API directly.
    """

    def __init__(
        self,
        server: Optional[str] = None,
        email: Optional[str] = None,
        api_token: Optional[str] = None
    ):
        """
        Initialize JIRA MCP client.

        Args:
            server: JIRA server URL
            email: JIRA email
            api_token: JIRA API token
        """
        config = get_config()
        self.server = server or config.jira.server
        self.email = email or config.jira.email
        self.api_token = api_token or config.jira.api_token
        self.project_key = config.jira.project_key
        self.max_results = config.jira.max_results

        # Initialize connection (placeholder)
        self._connected = False

        logger.info(f"JIRA MCP client initialized: {self.server}")

    def connect(self):
        """
        Establish connection to JIRA.

        In production, this would authenticate with JIRA API.
        """
        if not self.server or not self.email:
            logger.warning("JIRA credentials not configured")
            return False

        try:
            # Placeholder for actual JIRA authentication
            # In production, use jira-python library or JIRA REST API
            logger.info("Connected to JIRA (mock)")
            self._connected = True
            return True

        except Exception as e:
            logger.error(f"Failed to connect to JIRA: {e}")
            self._connected = False
            return False

    def get_issue_details(self, issue_key: str) -> Optional[Dict[str, Any]]:
        """
        Get details of a specific JIRA issue.

        Args:
            issue_key: JIRA issue key (e.g., SUPPORT-123)

        Returns:
            Issue details dictionary or None if not found
        """
        logger.info(f"Fetching JIRA issue: {issue_key}")

        if not self._connected:
            self.connect()

        # In production: GET /rest/api/3/issue/{issue_key}

        # Mock data for demonstration
        issue_data = {
            'issue_key': issue_key,
            'summary': 'Sample JIRA issue',
            'description': 'Detailed description of the technical issue',
            'issue_type': 'Bug',
            'status': 'Done',
            'priority': 'High',
            'labels': ['backend', 'api', 'authentication'],
            'assignee': 'John Doe',
            'reporter': 'Jane Smith',
            'created_date': datetime.utcnow().isoformat(),
            'updated_date': datetime.utcnow().isoformat(),
            'resolved_date': datetime.utcnow().isoformat(),
            'resolution': 'Fixed in PR #234',
            'linked_salesforce_cases': ['SF-12345', 'SF-12390'],
            'comments': [
                {
                    'author': 'John Doe',
                    'body': 'Working on this issue',
                    'created': datetime.utcnow().isoformat()
                }
            ]
        }

        return issue_data

    def search_issues(
        self,
        jql_query: Optional[str] = None,
        since_date: Optional[datetime] = None,
        status: Optional[str] = None,
        issue_type: Optional[str] = None,
        max_results: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Search JIRA issues using JQL.

        Args:
            jql_query: JQL query string (if provided, other filters are ignored)
            since_date: Filter issues updated after this date
            status: Filter by status
            issue_type: Filter by issue type (Bug, Story, Task, etc.)
            max_results: Maximum number of results

        Returns:
            List of issue dictionaries
        """
        max_results = max_results or self.max_results

        logger.info(f"Searching JIRA issues (max_results: {max_results})")

        if not self._connected:
            self.connect()

        # Build JQL query if not provided
        if not jql_query:
            conditions = [f"project = {self.project_key}"]

            if since_date:
                date_str = since_date.strftime("%Y-%m-%d")
                conditions.append(f"updated >= '{date_str}'")

            if status:
                conditions.append(f"status = '{status}'")

            if issue_type:
                conditions.append(f"type = '{issue_type}'")

            jql_query = " AND ".join(conditions) + " ORDER BY updated DESC"

        logger.debug(f"JQL Query: {jql_query}")

        # In production: POST /rest/api/3/search
        # {"jql": jql_query, "maxResults": max_results}

        # Mock data
        issues = []
        for i in range(min(5, max_results)):
            issue = {
                'issue_key': f'{self.project_key}-{1000 + i}',
                'summary': f'Sample issue {i + 1}',
                'description': f'Description for issue {i + 1}',
                'issue_type': issue_type or 'Bug',
                'status': status or 'In Progress',
                'priority': 'Medium',
                'labels': ['support', 'customer-facing'],
                'created_date': (datetime.utcnow() - timedelta(days=i * 2)).isoformat(),
                'updated_date': datetime.utcnow().isoformat(),
                'resolved_date': None if status != 'Done' else datetime.utcnow().isoformat(),
                'resolution': None if status != 'Done' else f'Fixed issue {i + 1}'
            }
            issues.append(issue)

        logger.info(f"Retrieved {len(issues)} issues from JIRA")
        return issues

    def get_issue_comments(self, issue_key: str) -> List[Dict[str, Any]]:
        """
        Get comments for a JIRA issue.

        Args:
            issue_key: JIRA issue key

        Returns:
            List of comment dictionaries
        """
        logger.info(f"Fetching comments for issue: {issue_key}")

        if not self._connected:
            self.connect()

        # In production: GET /rest/api/3/issue/{issue_key}/comment

        # Mock data
        comments = [
            {
                'author': 'Engineer 1',
                'body': 'Root cause identified: cache invalidation issue',
                'created': (datetime.utcnow() - timedelta(hours=2)).isoformat(),
                'updated': (datetime.utcnow() - timedelta(hours=2)).isoformat()
            },
            {
                'author': 'Engineer 2',
                'body': 'Fix implemented in PR #234',
                'created': (datetime.utcnow() - timedelta(hours=1)).isoformat(),
                'updated': (datetime.utcnow() - timedelta(hours=1)).isoformat()
            }
        ]

        return comments

    def find_linked_issues(self, salesforce_case_id: str) -> List[Dict[str, Any]]:
        """
        Find JIRA issues linked to a Salesforce case.

        Args:
            salesforce_case_id: Salesforce case ID

        Returns:
            List of linked JIRA issues
        """
        logger.info(f"Finding JIRA issues linked to: {salesforce_case_id}")

        if not self._connected:
            self.connect()

        # In production: Search for issues that mention the Salesforce case ID
        # JQL: text ~ "SF-12345" OR description ~ "SF-12345"

        jql_query = f'text ~ "{salesforce_case_id}" OR description ~ "{salesforce_case_id}"'

        return self.search_issues(jql_query=jql_query)

    def get_recent_resolutions(
        self,
        days: int = 30,
        max_results: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Get recently resolved issues for knowledge base.

        Args:
            days: Number of days to look back
            max_results: Maximum results to return

        Returns:
            List of resolved issues
        """
        logger.info(f"Fetching recent resolutions (last {days} days)")

        if not self._connected:
            self.connect()

        since_date = datetime.utcnow() - timedelta(days=days)
        date_str = since_date.strftime("%Y-%m-%d")

        # In production: JQL query for resolved issues
        jql_query = (
            f"project = {self.project_key} AND "
            f"status in (Done, Resolved, Closed) AND "
            f"resolved >= '{date_str}' "
            f"ORDER BY resolved DESC"
        )

        return self.search_issues(jql_query=jql_query, max_results=max_results)

    def add_comment(self, issue_key: str, comment: str) -> bool:
        """
        Add a comment to a JIRA issue.

        Args:
            issue_key: JIRA issue key
            comment: Comment text

        Returns:
            True if successful, False otherwise
        """
        logger.info(f"Adding comment to issue {issue_key}")

        if not self._connected:
            self.connect()

        # In production: POST /rest/api/3/issue/{issue_key}/comment
        # {"body": {"type": "doc", "content": [...]}}

        logger.info(f"Comment added successfully (mock): {comment[:100]}...")
        return True

    def create_issue_link(
        self,
        issue_key: str,
        salesforce_case_id: str
    ) -> bool:
        """
        Create a link between JIRA issue and Salesforce case.

        Args:
            issue_key: JIRA issue key
            salesforce_case_id: Salesforce case ID

        Returns:
            True if successful, False otherwise
        """
        logger.info(f"Linking {issue_key} to {salesforce_case_id}")

        if not self._connected:
            self.connect()

        # In production: Update issue description or add a custom field
        # Or use JIRA's remote link feature

        comment = f"Linked to Salesforce case: {salesforce_case_id}"
        return self.add_comment(issue_key, comment)

    def search_by_keywords(
        self,
        keywords: List[str],
        max_results: int = 20
    ) -> List[Dict[str, Any]]:
        """
        Search issues by keywords.

        Args:
            keywords: List of keywords to search
            max_results: Maximum results

        Returns:
            List of matching issues
        """
        logger.info(f"Searching JIRA by keywords: {keywords}")

        if not self._connected:
            self.connect()

        # Build JQL with text search
        keyword_conditions = [f'text ~ "{kw}"' for kw in keywords]
        jql_query = (
            f"project = {self.project_key} AND "
            f"({' OR '.join(keyword_conditions)}) "
            f"ORDER BY updated DESC"
        )

        return self.search_issues(jql_query=jql_query, max_results=max_results)

    def health_check(self) -> bool:
        """
        Check if JIRA connection is healthy.

        Returns:
            True if healthy, False otherwise
        """
        try:
            if not self._connected:
                return self.connect()
            return True
        except Exception as e:
            logger.error(f"JIRA health check failed: {e}")
            return False
