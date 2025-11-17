"""
Ollama client for LLM inference and embedding generation.
Handles dynamic model routing and streaming responses.
"""

from typing import List, Dict, Any, Optional, Union
from enum import Enum

import ollama

from src.utils.config import get_config
from src.utils.logger import get_logger

logger = get_logger(__name__)


class TaskType(Enum):
    """Types of tasks for dynamic model routing."""

    ROOT_CAUSE_ANALYSIS = "root_cause_analysis"
    TECHNICAL_DIAGNOSIS = "technical_diagnosis"
    GENERATE_RESPONSE = "generate_response"
    SUMMARIZE = "summarize"
    EMBEDDING = "embedding"


class OllamaClient:
    """
    Ollama client for interacting with local LLMs.
    Implements dynamic model routing based on task complexity.
    """

    def __init__(self, host: Optional[str] = None):
        """
        Initialize Ollama client.

        Args:
            host: Ollama host URL (defaults to config)
        """
        config = get_config()
        self.host = host or config.ollama.host
        self.primary_model = config.ollama.primary_model
        self.secondary_model = config.ollama.secondary_model
        self.embedding_model = config.ollama.embedding_model
        self.timeout = config.ollama.timeout

        # Configure ollama client
        ollama._client.base_url = self.host

        logger.info(f"Ollama client initialized: {self.host}")
        logger.info(f"Primary model: {self.primary_model}")
        logger.info(f"Secondary model: {self.secondary_model}")
        logger.info(f"Embedding model: {self.embedding_model}")

    def _select_model(self, task_type: TaskType) -> str:
        """
        Select appropriate model based on task type.

        Args:
            task_type: Type of task

        Returns:
            Model name
        """
        if task_type in [TaskType.ROOT_CAUSE_ANALYSIS, TaskType.TECHNICAL_DIAGNOSIS]:
            return self.primary_model
        elif task_type in [TaskType.GENERATE_RESPONSE, TaskType.SUMMARIZE]:
            return self.secondary_model
        elif task_type == TaskType.EMBEDDING:
            return self.embedding_model
        else:
            return self.secondary_model

    def generate(
        self,
        prompt: str,
        task_type: TaskType = TaskType.GENERATE_RESPONSE,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False
    ) -> Union[str, Any]:
        """
        Generate text using Ollama.

        Args:
            prompt: User prompt
            task_type: Type of task for model selection
            system_prompt: System prompt (optional)
            temperature: Sampling temperature (0.0-1.0)
            max_tokens: Maximum tokens to generate
            stream: Whether to stream the response

        Returns:
            Generated text or stream iterator
        """
        model = self._select_model(task_type)

        logger.info(f"Generating with {model} (task: {task_type.value})")

        # Build messages
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        # Generate options
        options = {
            "temperature": temperature,
        }
        if max_tokens:
            options["num_predict"] = max_tokens

        try:
            response = ollama.chat(
                model=model,
                messages=messages,
                options=options,
                stream=stream
            )

            if stream:
                return response
            else:
                return response['message']['content']

        except Exception as e:
            logger.error(f"Error generating with Ollama: {e}")
            raise

    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding vector for text.

        Args:
            text: Input text

        Returns:
            Embedding vector
        """
        logger.debug(f"Generating embedding for text (length: {len(text)})")

        try:
            response = ollama.embeddings(
                model=self.embedding_model,
                prompt=text
            )

            embedding = response['embedding']
            logger.debug(f"Generated embedding with dimension: {len(embedding)}")

            return embedding

        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            raise

    def batch_generate_embeddings(
        self,
        texts: List[str],
        show_progress: bool = True
    ) -> List[List[float]]:
        """
        Generate embeddings for multiple texts.

        Args:
            texts: List of input texts
            show_progress: Whether to show progress (optional)

        Returns:
            List of embedding vectors
        """
        embeddings = []
        total = len(texts)

        logger.info(f"Generating embeddings for {total} texts")

        for i, text in enumerate(texts):
            if show_progress and (i + 1) % 10 == 0:
                logger.info(f"Progress: {i + 1}/{total}")

            embedding = self.generate_embedding(text)
            embeddings.append(embedding)

        logger.info(f"Completed embedding generation for {total} texts")

        return embeddings

    def analyze_root_cause(
        self,
        ticket_description: str,
        similar_tickets: List[Dict[str, Any]],
        system_prompt: Optional[str] = None
    ) -> str:
        """
        Analyze root cause using the primary model (deepseek-coder-v2).

        Args:
            ticket_description: Current ticket description
            similar_tickets: List of similar historical tickets
            system_prompt: Custom system prompt (optional)

        Returns:
            Root cause analysis
        """
        if system_prompt is None:
            system_prompt = """You are an expert technical support analyst specializing in root cause analysis.
Analyze the ticket symptoms and compare with historical similar cases to determine the likely root cause.
Be specific, cite evidence, and provide a confidence assessment."""

        # Build context from similar tickets
        similar_context = "\n\n".join([
            f"Similar Ticket {i + 1} (similarity: {ticket.get('score', 0):.2f}):\n"
            f"Subject: {ticket.get('subject', 'N/A')}\n"
            f"Issue: {ticket.get('description', 'N/A')}\n"
            f"Resolution: {ticket.get('resolution', 'N/A')}"
            for i, ticket in enumerate(similar_tickets[:5])
        ])

        prompt = f"""Analyze the following support ticket and determine the root cause:

CURRENT TICKET:
{ticket_description}

SIMILAR HISTORICAL TICKETS:
{similar_context}

Provide:
1. Root cause analysis
2. Supporting evidence from similar tickets
3. Confidence level (0-100%)
4. Recommended next steps"""

        return self.generate(
            prompt=prompt,
            task_type=TaskType.ROOT_CAUSE_ANALYSIS,
            system_prompt=system_prompt,
            temperature=0.3  # Lower temperature for more focused analysis
        )

    def generate_customer_response(
        self,
        ticket_description: str,
        recommended_solution: str,
        customer_name: Optional[str] = None,
        system_prompt: Optional[str] = None
    ) -> str:
        """
        Generate customer-friendly response using secondary model (llama3.1).

        Args:
            ticket_description: Ticket description
            recommended_solution: Recommended solution steps
            customer_name: Customer name for personalization
            system_prompt: Custom system prompt (optional)

        Returns:
            Customer response text
        """
        if system_prompt is None:
            system_prompt = """You are a professional customer support representative.
Generate empathetic, clear, and helpful responses to customers.
Use friendly language, avoid technical jargon, and provide step-by-step instructions."""

        customer_greeting = f"Hi {customer_name}," if customer_name else "Hello,"

        prompt = f"""Generate a customer response for the following support ticket:

TICKET ISSUE:
{ticket_description}

RECOMMENDED SOLUTION:
{recommended_solution}

Create a professional, empathetic email response that:
1. Starts with: "{customer_greeting}"
2. Acknowledges the issue
3. Provides clear step-by-step resolution instructions
4. Offers additional help if needed
5. Ends with a professional signature"""

        return self.generate(
            prompt=prompt,
            task_type=TaskType.GENERATE_RESPONSE,
            system_prompt=system_prompt,
            temperature=0.7
        )

    def summarize_tickets(
        self,
        tickets: List[Dict[str, Any]],
        summary_type: str = "weekly"
    ) -> str:
        """
        Summarize multiple tickets for insights.

        Args:
            tickets: List of ticket dictionaries
            summary_type: Type of summary (weekly, monthly, etc.)

        Returns:
            Summary text
        """
        system_prompt = """You are a support analytics expert.
Analyze ticket data and identify patterns, trends, and actionable insights."""

        tickets_text = "\n\n".join([
            f"Ticket {i + 1}: {ticket.get('subject', 'N/A')}\n"
            f"Priority: {ticket.get('priority', 'N/A')}\n"
            f"Status: {ticket.get('status', 'N/A')}\n"
            f"Description: {ticket.get('description', 'N/A')[:200]}..."
            for i, ticket in enumerate(tickets[:20])  # Limit to 20 for context
        ])

        prompt = f"""Analyze the following {summary_type} support tickets and provide:

1. Top 5 recurring issues
2. Priority distribution
3. Resolution trends
4. Recommendations for improvement

TICKETS:
{tickets_text}

Total tickets in analysis: {len(tickets)}"""

        return self.generate(
            prompt=prompt,
            task_type=TaskType.SUMMARIZE,
            system_prompt=system_prompt,
            temperature=0.5
        )

    def list_models(self) -> List[str]:
        """
        List available Ollama models.

        Returns:
            List of model names
        """
        try:
            models = ollama.list()
            model_names = [model['name'] for model in models.get('models', [])]
            logger.info(f"Available models: {model_names}")
            return model_names
        except Exception as e:
            logger.error(f"Error listing models: {e}")
            return []

    def health_check(self) -> bool:
        """
        Check if Ollama is healthy and models are available.

        Returns:
            True if healthy, False otherwise
        """
        try:
            models = self.list_models()
            required_models = [
                self.primary_model,
                self.secondary_model,
                self.embedding_model
            ]

            for model in required_models:
                # Check if model name (without tag) is in available models
                model_base = model.split(':')[0]
                if not any(model_base in m for m in models):
                    logger.warning(f"Required model not found: {model}")
                    return False

            logger.info("Ollama health check passed")
            return True

        except Exception as e:
            logger.error(f"Ollama health check failed: {e}")
            return False
