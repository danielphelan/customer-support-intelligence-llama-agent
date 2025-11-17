# Deployment Guide

This guide covers deploying the Customer Support Intelligence Agent in different environments.

## Table of Contents

- [Local Development](#local-development)
- [Docker Deployment](#docker-deployment)
- [AWS Lambda Deployment](#aws-lambda-deployment)
- [Production Deployment](#production-deployment)
- [Monitoring and Maintenance](#monitoring-and-maintenance)

---

## Local Development

### Prerequisites

1. **Python 3.11+**
2. **Ollama** (with required models)
3. **Qdrant** (via Docker or standalone)

### Setup Steps

```bash
# 1. Clone repository
git clone <repository-url>
cd customer-support-intelligence-llama-agent

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env with your credentials

# 5. Start Qdrant
docker run -d -p 6333:6333 qdrant/qdrant

# 6. Pull Ollama models
ollama pull deepseek-coder-v2:33b
ollama pull llama3.1:8b
ollama pull nomic-embed-text

# 7. Start Jupyter Lab
jupyter lab
```

---

## Docker Deployment

### Using Docker Compose

The easiest way to run the entire stack:

```bash
# 1. Ensure .env file is configured
cp .env.example .env
# Edit .env with your credentials

# 2. Start all services
docker-compose up -d

# 3. Access Jupyter Lab
# Open browser to: http://localhost:8888

# 4. Access Qdrant dashboard
# Open browser to: http://localhost:6333/dashboard
```

### Services Included

- **Qdrant**: Vector database (port 6333)
- **Ollama**: LLM server (port 11434)
- **Jupyter**: Notebook server (port 8888)

### Managing Services

```bash
# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Rebuild after code changes
docker-compose up -d --build

# View resource usage
docker stats
```

---

## AWS Lambda Deployment

### Architecture

```
Salesforce Webhook → API Gateway → Lambda → EC2 (Ollama + Qdrant)
```

### Prerequisites

1. AWS Account with appropriate permissions
2. EC2 instance with GPU (g5.xlarge or similar)
3. Ollama and Qdrant running on EC2

### Step 1: Setup EC2 Instance

```bash
# 1. Launch EC2 instance (Ubuntu 22.04, g5.xlarge)
# 2. SSH into instance

# 3. Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# 4. Install NVIDIA drivers and container toolkit
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | sudo tee /etc/apt/sources.list.d/nvidia-docker.list

sudo apt-get update
sudo apt-get install -y nvidia-docker2
sudo systemctl restart docker

# 5. Start Qdrant
docker run -d -p 6333:6333 --name qdrant qdrant/qdrant

# 6. Start Ollama
docker run -d --gpus all -p 11434:11434 --name ollama ollama/ollama

# 7. Pull models
docker exec ollama ollama pull deepseek-coder-v2:33b
docker exec ollama ollama pull llama3.1:8b
docker exec ollama ollama pull nomic-embed-text
```

### Step 2: Create Lambda Function

```bash
# 1. Package Lambda function
cd lambda/
zip -r function.zip .

# 2. Create Lambda function via AWS CLI
aws lambda create-function \
  --function-name support-agent-webhook-handler \
  --runtime python3.11 \
  --role arn:aws:iam::YOUR_ACCOUNT:role/lambda-execution-role \
  --handler lambda_function.lambda_handler \
  --zip-file fileb://function.zip \
  --timeout 30 \
  --memory-size 512 \
  --environment Variables="{OLLAMA_HOST=http://YOUR_EC2_IP:11434,QDRANT_HOST=YOUR_EC2_IP}"
```

### Step 3: Setup API Gateway

```bash
# Create REST API
aws apigateway create-rest-api \
  --name "Support Agent API" \
  --description "API for Support Intelligence Agent"

# Configure webhook endpoint
# POST /webhook/salesforce → Lambda function
```

### Step 4: Configure Salesforce Webhook

1. Go to Salesforce Setup → Workflow Rules
2. Create Outbound Message
3. Set URL to: `https://YOUR_API_GATEWAY_URL/webhook/salesforce`
4. Select fields: Case ID, Subject, Description, Priority

---

## Production Deployment

### High Availability Setup

```
┌─────────────────────────────────────────┐
│         Load Balancer (ALB)              │
└───────────────┬─────────────────────────┘
                │
        ┌───────┴───────┐
        │               │
    ┌───▼───┐       ┌───▼───┐
    │EC2-1  │       │EC2-2  │
    │Ollama │       │Ollama │
    │Qdrant │       │Qdrant │
    └───────┘       └───────┘
```

### Step 1: Setup Qdrant Cluster

```bash
# Use Qdrant Cloud or deploy cluster
# https://cloud.qdrant.io/

# Or self-host with docker-compose
version: '3.8'
services:
  qdrant-1:
    image: qdrant/qdrant
    ports:
      - "6333:6333"
    volumes:
      - ./qdrant_data_1:/qdrant/storage
    environment:
      - QDRANT__CLUSTER__ENABLED=true
      - QDRANT__CLUSTER__CONSENSUS__TICK_PERIOD_MS=100

  qdrant-2:
    image: qdrant/qdrant
    ports:
      - "6334:6333"
    volumes:
      - ./qdrant_data_2:/qdrant/storage
    environment:
      - QDRANT__CLUSTER__ENABLED=true
      - QDRANT__CLUSTER__P2P__PORT=6335
```

### Step 2: Load Balancer Configuration

```bash
# Create Application Load Balancer
aws elbv2 create-load-balancer \
  --name support-agent-alb \
  --subnets subnet-xxx subnet-yyy \
  --security-groups sg-xxx

# Create target group
aws elbv2 create-target-group \
  --name support-agent-targets \
  --protocol HTTP \
  --port 80 \
  --vpc-id vpc-xxx \
  --health-check-path /health
```

### Step 3: Auto Scaling

```bash
# Create launch template
aws ec2 create-launch-template \
  --launch-template-name support-agent-template \
  --version-description "v1" \
  --launch-template-data file://launch-template.json

# Create Auto Scaling group
aws autoscaling create-auto-scaling-group \
  --auto-scaling-group-name support-agent-asg \
  --launch-template LaunchTemplateName=support-agent-template \
  --min-size 2 \
  --max-size 10 \
  --desired-capacity 2 \
  --target-group-arns arn:aws:elasticloadbalancing:...
```

### Step 4: CloudWatch Monitoring

```bash
# Create dashboard
aws cloudwatch put-dashboard \
  --dashboard-name SupportAgentMetrics \
  --dashboard-body file://dashboard.json

# Create alarms
aws cloudwatch put-metric-alarm \
  --alarm-name high-response-time \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 2 \
  --metric-name ResponseTime \
  --namespace SupportAgent \
  --period 60 \
  --statistic Average \
  --threshold 30.0 \
  --alarm-actions arn:aws:sns:...
```

---

## Monitoring and Maintenance

### Health Checks

```bash
# Check Ollama
curl http://localhost:11434/api/tags

# Check Qdrant
curl http://localhost:6333/health

# Check Agent
python scripts/health_check.py
```

### Log Monitoring

```bash
# View application logs
tail -f logs/agent.log

# View Qdrant logs
docker logs -f qdrant

# View Ollama logs
docker logs -f ollama
```

### Backup Strategy

```bash
# Backup Qdrant data
docker exec qdrant qdrant-backup create /qdrant/storage/backup

# Backup to S3
aws s3 sync ./qdrant_data s3://your-backup-bucket/qdrant/$(date +%Y%m%d)/
```

### Performance Tuning

1. **Ollama**: Adjust `num_gpu_layers` for optimal GPU utilization
2. **Qdrant**: Configure HNSW parameters based on data size
3. **Agent**: Tune `batch_size` for embedding generation

### Troubleshooting

#### Ollama Not Responding

```bash
# Restart Ollama
docker restart ollama

# Check GPU availability
nvidia-smi

# Pull model again if corrupted
docker exec ollama ollama pull deepseek-coder-v2:33b
```

#### Qdrant Connection Issues

```bash
# Check Qdrant status
curl http://localhost:6333/collections

# Restart Qdrant
docker restart qdrant

# Check disk space
df -h
```

#### Agent Analysis Failures

```bash
# Check logs
tail -f logs/agent.log

# Test components individually
python scripts/test_ollama.py
python scripts/test_qdrant.py
python scripts/test_salesforce.py
```

---

## Security Considerations

1. **Secrets Management**: Use AWS Secrets Manager or HashiCorp Vault
2. **Network Security**: Configure VPC, security groups, and NACLs
3. **Encryption**: Enable encryption at rest for Qdrant and in transit for all APIs
4. **Access Control**: Implement IAM roles and least-privilege access
5. **Audit Logging**: Enable CloudTrail for all API calls

---

## Cost Optimization

1. **EC2 Reserved Instances**: For predictable workloads
2. **Spot Instances**: For development/testing environments
3. **Auto Scaling**: Scale down during off-peak hours
4. **Model Selection**: Use smaller models when appropriate (llama3.1:8b vs deepseek-coder-v2:33b)

---

## Support

For deployment issues:
- Check logs: `logs/agent.log`
- Review health checks: `python scripts/health_check.py`
- Contact: support@yourcompany.com
