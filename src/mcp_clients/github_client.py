"""
GitHub MCP client for linking to code changes and deployments (optional).
"""

from typing import List, Dict, Any, Optional
from datetime import datetime

from src.utils.config import get_config
from src.utils.logger import get_logger

logger = get_logger(__name__)


class GitHubMCPClient:
    """
    Client for interacting with GitHub via MCP (Model Context Protocol).
    Optional component for linking support issues to code changes.
    """

    def __init__(
        self,
        token: Optional[str] = None,
        repo_owner: Optional[str] = None,
        repo_name: Optional[str] = None
    ):
        """
        Initialize GitHub MCP client.

        Args:
            token: GitHub personal access token
            repo_owner: Repository owner
            repo_name: Repository name
        """
        config = get_config()
        self.token = token or config.github.token
        self.repo_owner = repo_owner or config.github.repo_owner
        self.repo_name = repo_name or config.github.repo_name

        self._connected = False

        if self.token and self.repo_owner and self.repo_name:
            logger.info(f"GitHub MCP client initialized: {self.repo_owner}/{self.repo_name}")
        else:
            logger.warning("GitHub client not fully configured")

    def connect(self):
        """
        Establish connection to GitHub.
        """
        if not self.token:
            logger.warning("GitHub token not configured")
            return False

        try:
            # In production, authenticate with PyGithub or GitHub REST API
            logger.info("Connected to GitHub (mock)")
            self._connected = True
            return True

        except Exception as e:
            logger.error(f"Failed to connect to GitHub: {e}")
            return False

    def get_recent_deployments(self, days: int = 7) -> List[Dict[str, Any]]:
        """
        Get recent deployments.

        Args:
            days: Number of days to look back

        Returns:
            List of deployment information
        """
        logger.info(f"Fetching recent deployments (last {days} days)")

        if not self._connected:
            self.connect()

        # Mock data
        deployments = [
            {
                'deployment_id': 'deploy-001',
                'environment': 'production',
                'commit_sha': 'abc123def456',
                'deployed_at': datetime.utcnow().isoformat(),
                'deployed_by': 'CI/CD Pipeline',
                'status': 'success'
            }
        ]

        return deployments

    def search_pull_requests(self, search_text: str) -> List[Dict[str, Any]]:
        """
        Search pull requests by text.

        Args:
            search_text: Text to search for

        Returns:
            List of matching pull requests
        """
        logger.info(f"Searching pull requests for: {search_text}")

        if not self._connected:
            self.connect()

        # Mock data
        prs = [
            {
                'pr_number': 234,
                'title': 'Fix authentication cache issue',
                'state': 'merged',
                'merged_at': datetime.utcnow().isoformat(),
                'author': 'developer1',
                'url': f'https://github.com/{self.repo_owner}/{self.repo_name}/pull/234'
            }
        ]

        return prs

    def health_check(self) -> bool:
        """
        Check if GitHub connection is healthy.

        Returns:
            True if healthy, False otherwise
        """
        try:
            if not self._connected:
                return self.connect()
            return True
        except Exception as e:
            logger.error(f"GitHub health check failed: {e}")
            return False
