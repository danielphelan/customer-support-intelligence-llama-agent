# Customer Support Intelligence Agent

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

An intelligent AI agent built on the Llama Stack framework that autonomously analyzes customer support tickets from Salesforce (Tier 1) and JIRA (Tier 2), leverages RAG (Retrieval-Augmented Generation) to search historical issues, and automatically generates solution recommendations and customer responses.

## Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Usage](#usage)
- [Jupyter Notebooks](#jupyter-notebooks)
- [Configuration](#configuration)
- [Deployment](#deployment)
- [Contributing](#contributing)
- [License](#license)

## Features

- **Intelligent Ticket Analysis**: Automatically analyzes new support tickets using deepseek-coder-v2 (33B) for root cause analysis
- **RAG-Powered Search**: Finds similar historical tickets using vector similarity search with Qdrant
- **Multi-Tier Support**: Bridges knowledge gaps between Tier 1 (Salesforce) and Tier 2 (JIRA) support
- **Automated Responses**: Generates customer-friendly responses using llama3.1 (8B)
- **Weekly Insights**: Identifies recurring patterns and systemic issues
- **Knowledge Gap Detection**: Automatically suggests new knowledge base articles
- **MCP Integration**: Seamlessly connects to Salesforce, JIRA, and GitHub via Model Context Protocol

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│        Customer Support Intelligence Agent               │
├─────────────────────────────────────────────────────────┤
│  Llama Stack Framework (Orchestration Layer)            │
├─────────────────────────────────────────────────────────┤
│  LLM Provider: Ollama                                    │
│    ├── deepseek-coder-v2 (33B) - Root cause analysis   │
│    ├── llama3.1 (8B) - Response generation             │
│    └── nomic-embed-text - Ticket embeddings            │
├─────────────────────────────────────────────────────────┤
│  Vector Database: Qdrant                                │
├─────────────────────────────────────────────────────────┤
│  MCP Servers: Salesforce | JIRA | GitHub                │
└─────────────────────────────────────────────────────────┘
```

## Prerequisites

Before you begin, ensure you have the following installed:

- **Python 3.11+**
- **Ollama** - For running local LLMs
  ```bash
  curl -fsSL https://ollama.com/install.sh | sh
  ```
- **Docker** (optional) - For containerized deployment
- **Qdrant** - Vector database
  ```bash
  docker run -p 6333:6333 qdrant/qdrant
  ```

### Required Ollama Models

Pull the required models:

```bash
# Primary model for root cause analysis
ollama pull deepseek-coder-v2:33b

# Secondary model for text generation
ollama pull llama3.1:8b

# Embedding model for vector search
ollama pull nomic-embed-text
```

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/customer-support-intelligence-llama-agent.git
cd customer-support-intelligence-llama-agent
```

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env` with your actual configuration:

```bash
# Required configurations
OLLAMA_HOST=http://localhost:11434
QDRANT_HOST=localhost
QDRANT_PORT=6333

# Salesforce credentials
SALESFORCE_INSTANCE_URL=https://your-instance.salesforce.com
SALESFORCE_USERNAME=your-username@company.com
SALESFORCE_PASSWORD=your-password
SALESFORCE_SECURITY_TOKEN=your-security-token

# JIRA credentials
JIRA_SERVER=https://your-company.atlassian.net
JIRA_EMAIL=your-email@company.com
JIRA_API_TOKEN=your-jira-api-token
```

## Quick Start

### 1. Start Required Services

```bash
# Start Qdrant vector database
docker run -d -p 6333:6333 qdrant/qdrant

# Verify Ollama is running
ollama list
```

### 2. Run Jupyter Notebooks

Start JupyterLab:

```bash
jupyter lab
```

Navigate to the `notebooks/` directory and run the notebooks in order:

1. **00_environment_setup.ipynb** - Verify installation and test connections
2. **01_data_ingestion.ipynb** - Ingest historical tickets into Qdrant
3. **02_agent_setup.ipynb** - Initialize the Llama Stack agent
4. **03_ticket_analysis_workflow.ipynb** - Test ticket analysis workflow
5. **04_weekly_insights.ipynb** - Generate weekly insights report
6. **05_knowledge_gap_detection.ipynb** - Identify knowledge base gaps

### 3. Test the Agent

```python
from src.agent.core import SupportIntelligenceAgent

# Initialize agent
agent = SupportIntelligenceAgent()

# Analyze a ticket
result = agent.analyze_ticket("SF-12345")

print(result.recommendation)
print(result.customer_response)
```

## Usage

### Analyzing a New Ticket

```python
from src.agent.core import SupportIntelligenceAgent

agent = SupportIntelligenceAgent()

# Real-time analysis
analysis = agent.analyze_ticket(
    ticket_id="SF-98765",
    auto_post=True,  # Automatically post to Salesforce
    confidence_threshold=90  # Only auto-post if confidence >= 90%
)

print(f"Confidence: {analysis.confidence_score}%")
print(f"Root Cause: {analysis.root_cause}")
print(f"Recommended Solution: {analysis.solution}")
```

### Searching Similar Tickets

```python
from src.vector_db.qdrant_client import QdrantVectorDB

vector_db = QdrantVectorDB()

# Find similar tickets
similar = vector_db.search_similar_tickets(
    query="Dashboard not loading - 404 error",
    top_k=10,
    similarity_threshold=0.75
)

for ticket in similar:
    print(f"{ticket.id}: {ticket.subject} (similarity: {ticket.score})")
```

### Generating Weekly Insights

```python
from src.agent.insights import WeeklyInsightsGenerator

insights = WeeklyInsightsGenerator()
report = insights.generate_report(days=7)

print(report.top_issues)
print(report.trending_problems)
print(report.escalation_metrics)
```

## Jupyter Notebooks

### Notebook Overview

| Notebook | Description | Key Features |
|----------|-------------|--------------|
| `00_environment_setup.ipynb` | Setup and verification | Test Ollama, Qdrant, MCP connections |
| `01_data_ingestion.ipynb` | Historical data ingestion | Bulk load Salesforce/JIRA tickets |
| `02_agent_setup.ipynb` | Agent initialization | Configure Llama Stack, register tools |
| `03_ticket_analysis_workflow.ipynb` | Ticket analysis demo | Step-by-step analysis workflow |
| `04_weekly_insights.ipynb` | Insights generation | Pattern detection, trend analysis |
| `05_knowledge_gap_detection.ipynb` | KB gap identification | Auto-generate KB article drafts |

### Running Notebooks

Each notebook is self-contained with:
- Clear explanations and documentation
- Code cells with detailed comments
- Visualizations of results
- Sample outputs

## Configuration

### Agent Configuration

Edit `config/agent_config.yaml`:

```yaml
agent:
  name: "Support Intelligence Agent"
  confidence_threshold: 90
  enable_auto_reply: false

rag:
  similarity_threshold: 0.75
  top_k: 10

models:
  primary: "deepseek-coder-v2:33b"
  secondary: "llama3.1:8b"
  embedding: "nomic-embed-text"
```

### MCP Server Configuration

Configure MCP servers in `config/mcp_servers.json`:

```json
{
  "salesforce": {
    "enabled": true,
    "auth": "oauth2",
    "rate_limit": 100
  },
  "jira": {
    "enabled": true,
    "auth": "api_token",
    "rate_limit": 50
  }
}
```

## Deployment

See [DEPLOYMENT.md](docs/DEPLOYMENT.md) for detailed deployment instructions.

### Quick Deploy with Docker

```bash
# Build image
docker build -t support-agent .

# Run container
docker-compose up -d
```

### AWS Lambda Deployment

```bash
# Package for Lambda
./scripts/package_lambda.sh

# Deploy using AWS CLI
aws lambda update-function-code \
  --function-name support-agent-webhook-handler \
  --zip-file fileb://lambda_package.zip
```

## Project Structure

```
customer-support-intelligence-llama-agent/
├── notebooks/              # Jupyter notebooks
├── src/
│   ├── agent/             # Agent core logic
│   ├── llm/               # Ollama integration
│   ├── mcp_clients/       # MCP server clients
│   ├── vector_db/         # Qdrant wrapper
│   └── utils/             # Utility functions
├── config/                # Configuration files
├── tests/                 # Unit tests
├── data/                  # Sample data (gitignored)
├── docs/                  # Documentation
└── .github/workflows/     # CI/CD pipelines
```

## Key Components

### Agent Core (`src/agent/core.py`)
- Orchestrates ticket analysis workflow
- Manages RAG retrieval and LLM inference
- Generates recommendations and responses

### Vector Database (`src/vector_db/qdrant_client.py`)
- Manages Qdrant collections
- Handles embedding and search operations
- Implements incremental ingestion

### LLM Integration (`src/llm/ollama_client.py`)
- Dynamic model routing
- Embedding generation
- Response streaming

### MCP Clients (`src/mcp_clients/`)
- Salesforce connector
- JIRA connector
- GitHub connector (optional)

## Performance Metrics

Expected performance on recommended hardware:

| Metric | Target | Typical |
|--------|--------|---------|
| Ticket Analysis Time | <30s | 15-20s |
| Vector Search Latency | <500ms | 200-300ms |
| Embedding Generation | <2s | 1-1.5s |
| Agent Response Time | <30s | 20-25s |

## Monitoring

View agent metrics in real-time:

```bash
# View logs
tail -f logs/agent.log

# Monitor Qdrant
curl http://localhost:6333/metrics

# Check Ollama models
ollama list
```

## Troubleshooting

### Common Issues

1. **Qdrant Connection Failed**
   ```bash
   # Verify Qdrant is running
   curl http://localhost:6333/health
   ```

2. **Ollama Model Not Found**
   ```bash
   # Pull missing models
   ollama pull deepseek-coder-v2:33b
   ```

3. **Salesforce Authentication Error**
   - Verify credentials in `.env`
   - Check security token is correct
   - Ensure IP is whitelisted in Salesforce

## Contributing

Contributions are welcome! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- **Llama Stack** - Agent framework
- **Ollama** - Local LLM runtime
- **Qdrant** - Vector database
- **Meta AI** - Llama models
- **DeepSeek** - DeepSeek Coder models

## Support

For issues and questions:
- Open an issue on GitHub
- Contact: support@yourcompany.com
- Documentation: https://docs.yourcompany.com/support-agent

---

**Built with Llama Stack | Powered by Ollama | Secured by MCP**
