"""
Configuration management for the Customer Support Intelligence Agent.
Loads and validates environment variables and configuration files.
"""

import os
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class OllamaConfig(BaseSettings):
    """Ollama LLM configuration."""

    host: str = Field(default="http://localhost:11434", env="OLLAMA_HOST")
    primary_model: str = Field(default="deepseek-coder-v2:33b", env="OLLAMA_PRIMARY_MODEL")
    secondary_model: str = Field(default="llama3.1:8b", env="OLLAMA_SECONDARY_MODEL")
    embedding_model: str = Field(default="nomic-embed-text:latest", env="OLLAMA_EMBEDDING_MODEL")
    timeout: int = Field(default=120, env="OLLAMA_TIMEOUT")


class QdrantConfig(BaseSettings):
    """Qdrant vector database configuration."""

    host: str = Field(default="localhost", env="QDRANT_HOST")
    port: int = Field(default=6333, env="QDRANT_PORT")
    api_key: Optional[str] = Field(default=None, env="QDRANT_API_KEY")
    https: bool = Field(default=False, env="QDRANT_HTTPS")
    collection_salesforce: str = Field(default="salesforce_tickets", env="QDRANT_COLLECTION_SALESFORCE")
    collection_jira: str = Field(default="jira_tickets", env="QDRANT_COLLECTION_JIRA")
    collection_resolutions: str = Field(default="resolutions", env="QDRANT_COLLECTION_RESOLUTIONS")
    vector_size: int = Field(default=768, env="QDRANT_VECTOR_SIZE")


class LlamaStackConfig(BaseSettings):
    """Llama Stack framework configuration."""

    host: str = Field(default="http://localhost:5000", env="LLAMA_STACK_HOST")
    api_key: Optional[str] = Field(default=None, env="LLAMA_STACK_API_KEY")
    agent_id: str = Field(default="support-intelligence-agent", env="AGENT_ID")
    session_prefix: str = Field(default="ticket-analysis", env="AGENT_SESSION_PREFIX")


class SalesforceConfig(BaseSettings):
    """Salesforce MCP server configuration."""

    instance_url: str = Field(default="", env="SALESFORCE_INSTANCE_URL")
    username: str = Field(default="", env="SALESFORCE_USERNAME")
    password: str = Field(default="", env="SALESFORCE_PASSWORD")
    security_token: str = Field(default="", env="SALESFORCE_SECURITY_TOKEN")
    api_version: str = Field(default="v59.0", env="SALESFORCE_API_VERSION")
    domain: str = Field(default="login", env="SALESFORCE_DOMAIN")


class JiraConfig(BaseSettings):
    """JIRA MCP server configuration."""

    server: str = Field(default="", env="JIRA_SERVER")
    email: str = Field(default="", env="JIRA_EMAIL")
    api_token: str = Field(default="", env="JIRA_API_TOKEN")
    project_key: str = Field(default="SUPPORT", env="JIRA_PROJECT_KEY")
    max_results: int = Field(default=100, env="JIRA_MAX_RESULTS")


class GitHubConfig(BaseSettings):
    """GitHub MCP server configuration (optional)."""

    token: Optional[str] = Field(default=None, env="GITHUB_TOKEN")
    repo_owner: Optional[str] = Field(default=None, env="GITHUB_REPO_OWNER")
    repo_name: Optional[str] = Field(default=None, env="GITHUB_REPO_NAME")


class SlackConfig(BaseSettings):
    """Slack notifications configuration."""

    webhook_url: Optional[str] = Field(default=None, env="SLACK_WEBHOOK_URL")
    channel_insights: str = Field(default="#support-insights", env="SLACK_CHANNEL_INSIGHTS")
    channel_kb_suggestions: str = Field(default="#kb-suggestions", env="SLACK_CHANNEL_KB_SUGGESTIONS")
    channel_alerts: str = Field(default="#support-agent-alerts", env="SLACK_CHANNEL_ALERTS")


class AgentConfig(BaseSettings):
    """Agent behavior configuration."""

    confidence_threshold: int = Field(default=90, env="AGENT_CONFIDENCE_THRESHOLD")
    rag_similarity_threshold: float = Field(default=0.75, env="RAG_SIMILARITY_THRESHOLD")
    rag_top_k: int = Field(default=10, env="RAG_TOP_K")
    enable_auto_reply: bool = Field(default=False, env="ENABLE_AUTO_REPLY")
    enable_internal_notes: bool = Field(default=True, env="ENABLE_INTERNAL_NOTES")
    timeout: int = Field(default=30, env="AGENT_TIMEOUT")


class DataIngestionConfig(BaseSettings):
    """Data ingestion configuration."""

    initial_ingestion_days: int = Field(default=365, env="INITIAL_INGESTION_DAYS")
    daily_ingestion_time: str = Field(default="02:00", env="DAILY_INGESTION_TIME")
    embedding_batch_size: int = Field(default=50, env="EMBEDDING_BATCH_SIZE")


class LoggingConfig(BaseSettings):
    """Logging configuration."""

    level: str = Field(default="INFO", env="LOG_LEVEL")
    format: str = Field(default="json", env="LOG_FORMAT")
    file_path: str = Field(default="logs/agent.log", env="LOG_FILE_PATH")


class SecurityConfig(BaseSettings):
    """Security and privacy configuration."""

    enable_pii_redaction: bool = Field(default=True, env="ENABLE_PII_REDACTION")
    data_retention_days: int = Field(default=730, env="DATA_RETENTION_DAYS")
    enable_vector_encryption: bool = Field(default=True, env="ENABLE_VECTOR_ENCRYPTION")


class AppConfig(BaseSettings):
    """Main application configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    environment: str = Field(default="development", env="ENVIRONMENT")
    use_mock_data: bool = Field(default=False, env="USE_MOCK_DATA")
    debug_mode: bool = Field(default=False, env="DEBUG_MODE")

    # Sub-configurations
    ollama: OllamaConfig = Field(default_factory=OllamaConfig)
    qdrant: QdrantConfig = Field(default_factory=QdrantConfig)
    llama_stack: LlamaStackConfig = Field(default_factory=LlamaStackConfig)
    salesforce: SalesforceConfig = Field(default_factory=SalesforceConfig)
    jira: JiraConfig = Field(default_factory=JiraConfig)
    github: GitHubConfig = Field(default_factory=GitHubConfig)
    slack: SlackConfig = Field(default_factory=SlackConfig)
    agent: AgentConfig = Field(default_factory=AgentConfig)
    data_ingestion: DataIngestionConfig = Field(default_factory=DataIngestionConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    security: SecurityConfig = Field(default_factory=SecurityConfig)

    def __init__(self, **kwargs):
        """Initialize configuration with sub-configs."""
        super().__init__(**kwargs)
        # Initialize sub-configurations
        self.ollama = OllamaConfig()
        self.qdrant = QdrantConfig()
        self.llama_stack = LlamaStackConfig()
        self.salesforce = SalesforceConfig()
        self.jira = JiraConfig()
        self.github = GitHubConfig()
        self.slack = SlackConfig()
        self.agent = AgentConfig()
        self.data_ingestion = DataIngestionConfig()
        self.logging = LoggingConfig()
        self.security = SecurityConfig()


def get_config() -> AppConfig:
    """
    Get application configuration.

    Returns:
        AppConfig: Application configuration instance
    """
    return AppConfig()


def get_project_root() -> Path:
    """
    Get the project root directory.

    Returns:
        Path: Project root directory path
    """
    return Path(__file__).parent.parent.parent


def ensure_directories():
    """Create necessary directories if they don't exist."""
    root = get_project_root()
    directories = [
        root / "logs",
        root / "data" / "exports",
        root / "data" / "sample_tickets",
    ]

    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
