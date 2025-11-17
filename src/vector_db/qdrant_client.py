"""
Qdrant vector database client for ticket embeddings and similarity search.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
    SearchParams,
)

from src.utils.config import get_config
from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class SimilarTicket:
    """Data class for similar ticket search results."""

    ticket_id: str
    score: float
    payload: Dict[str, Any]
    subject: str
    description: str
    resolution: str
    tier: str
    status: str
    priority: str


class QdrantVectorDB:
    """
    Qdrant vector database client for managing ticket embeddings.
    """

    def __init__(self, host: Optional[str] = None, port: Optional[int] = None):
        """
        Initialize Qdrant client.

        Args:
            host: Qdrant host (defaults to config)
            port: Qdrant port (defaults to config)
        """
        config = get_config()
        self.host = host or config.qdrant.host
        self.port = port or config.qdrant.port
        self.api_key = config.qdrant.api_key
        self.https = config.qdrant.https
        self.vector_size = config.qdrant.vector_size

        # Collection names
        self.collection_salesforce = config.qdrant.collection_salesforce
        self.collection_jira = config.qdrant.collection_jira
        self.collection_resolutions = config.qdrant.collection_resolutions

        # Initialize client
        self.client = self._create_client()

        logger.info(f"Qdrant client initialized: {self.host}:{self.port}")

    def _create_client(self) -> QdrantClient:
        """Create Qdrant client instance."""
        if self.api_key:
            return QdrantClient(
                host=self.host,
                port=self.port,
                api_key=self.api_key,
                https=self.https
            )
        else:
            return QdrantClient(
                host=self.host,
                port=self.port
            )

    def create_collection(
        self,
        collection_name: str,
        vector_size: Optional[int] = None,
        distance: Distance = Distance.COSINE
    ):
        """
        Create a collection in Qdrant.

        Args:
            collection_name: Name of the collection
            vector_size: Size of the vectors (defaults to config)
            distance: Distance metric (COSINE, EUCLID, DOT)
        """
        vector_size = vector_size or self.vector_size

        # Check if collection already exists
        collections = self.client.get_collections().collections
        if any(col.name == collection_name for col in collections):
            logger.info(f"Collection '{collection_name}' already exists")
            return

        # Create collection
        self.client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=vector_size, distance=distance)
        )

        logger.info(f"Created collection: {collection_name} (vector_size={vector_size}, distance={distance})")

    def initialize_collections(self):
        """Initialize all required collections."""
        collections = [
            self.collection_salesforce,
            self.collection_jira,
            self.collection_resolutions
        ]

        for collection in collections:
            self.create_collection(collection)

        logger.info("All collections initialized")

    def upsert_ticket(
        self,
        collection_name: str,
        ticket_id: str,
        vector: List[float],
        payload: Dict[str, Any]
    ):
        """
        Insert or update a ticket in the collection.

        Args:
            collection_name: Name of the collection
            ticket_id: Unique ticket ID
            vector: Embedding vector
            payload: Ticket metadata
        """
        point = PointStruct(
            id=ticket_id,
            vector=vector,
            payload=payload
        )

        self.client.upsert(
            collection_name=collection_name,
            points=[point]
        )

        logger.debug(f"Upserted ticket {ticket_id} to {collection_name}")

    def batch_upsert_tickets(
        self,
        collection_name: str,
        tickets: List[Dict[str, Any]],
        batch_size: int = 100
    ):
        """
        Batch insert or update multiple tickets.

        Args:
            collection_name: Name of the collection
            tickets: List of ticket dictionaries with 'id', 'vector', and 'payload'
            batch_size: Number of tickets per batch
        """
        total = len(tickets)
        logger.info(f"Batch upserting {total} tickets to {collection_name}")

        for i in range(0, total, batch_size):
            batch = tickets[i:i + batch_size]

            points = [
                PointStruct(
                    id=ticket['id'],
                    vector=ticket['vector'],
                    payload=ticket['payload']
                )
                for ticket in batch
            ]

            self.client.upsert(
                collection_name=collection_name,
                points=points
            )

            logger.debug(f"Upserted batch {i // batch_size + 1}/{(total + batch_size - 1) // batch_size}")

        logger.info(f"Completed batch upsert of {total} tickets")

    def search_similar_tickets(
        self,
        query_vector: List[float],
        collection_names: Optional[List[str]] = None,
        top_k: int = 10,
        similarity_threshold: float = 0.75,
        filter_conditions: Optional[Dict[str, Any]] = None
    ) -> List[SimilarTicket]:
        """
        Search for similar tickets using vector similarity.

        Args:
            query_vector: Query embedding vector
            collection_names: Collections to search (defaults to all)
            top_k: Number of results to return
            similarity_threshold: Minimum similarity score (0-1)
            filter_conditions: Additional filter conditions

        Returns:
            List of similar tickets with scores
        """
        if collection_names is None:
            collection_names = [self.collection_salesforce, self.collection_jira]

        all_results = []

        for collection_name in collection_names:
            # Build filter if provided
            query_filter = None
            if filter_conditions:
                must_conditions = []
                for key, value in filter_conditions.items():
                    must_conditions.append(
                        FieldCondition(key=key, match=MatchValue(value=value))
                    )
                query_filter = Filter(must=must_conditions)

            # Perform search
            try:
                results = self.client.search(
                    collection_name=collection_name,
                    query_vector=query_vector,
                    limit=top_k,
                    score_threshold=similarity_threshold,
                    query_filter=query_filter,
                    search_params=SearchParams(hnsw_ef=128, exact=False)
                )

                # Convert to SimilarTicket objects
                for result in results:
                    similar_ticket = SimilarTicket(
                        ticket_id=result.payload.get('ticket_id', str(result.id)),
                        score=result.score,
                        payload=result.payload,
                        subject=result.payload.get('subject', ''),
                        description=result.payload.get('description', ''),
                        resolution=result.payload.get('resolution', ''),
                        tier=result.payload.get('tier', 'unknown'),
                        status=result.payload.get('status', 'unknown'),
                        priority=result.payload.get('priority', 'unknown')
                    )
                    all_results.append(similar_ticket)

            except Exception as e:
                logger.error(f"Error searching collection {collection_name}: {e}")

        # Sort by score (highest first) and limit to top_k
        all_results.sort(key=lambda x: x.score, reverse=True)
        all_results = all_results[:top_k]

        logger.info(f"Found {len(all_results)} similar tickets (threshold={similarity_threshold})")

        return all_results

    def get_ticket_by_id(
        self,
        collection_name: str,
        ticket_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Retrieve a ticket by ID.

        Args:
            collection_name: Name of the collection
            ticket_id: Ticket ID

        Returns:
            Ticket data or None if not found
        """
        try:
            result = self.client.retrieve(
                collection_name=collection_name,
                ids=[ticket_id]
            )

            if result:
                return result[0].payload
            return None

        except Exception as e:
            logger.error(f"Error retrieving ticket {ticket_id}: {e}")
            return None

    def delete_ticket(self, collection_name: str, ticket_id: str):
        """
        Delete a ticket from the collection.

        Args:
            collection_name: Name of the collection
            ticket_id: Ticket ID to delete
        """
        self.client.delete(
            collection_name=collection_name,
            points_selector=[ticket_id]
        )

        logger.info(f"Deleted ticket {ticket_id} from {collection_name}")

    def get_collection_info(self, collection_name: str) -> Dict[str, Any]:
        """
        Get information about a collection.

        Args:
            collection_name: Name of the collection

        Returns:
            Collection information
        """
        info = self.client.get_collection(collection_name=collection_name)

        return {
            'name': collection_name,
            'vectors_count': info.vectors_count,
            'points_count': info.points_count,
            'status': info.status
        }

    def count_tickets(
        self,
        collection_name: str,
        filter_conditions: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        Count tickets in a collection with optional filters.

        Args:
            collection_name: Name of the collection
            filter_conditions: Filter conditions

        Returns:
            Number of tickets
        """
        query_filter = None
        if filter_conditions:
            must_conditions = []
            for key, value in filter_conditions.items():
                must_conditions.append(
                    FieldCondition(key=key, match=MatchValue(value=value))
                )
            query_filter = Filter(must=must_conditions)

        result = self.client.count(
            collection_name=collection_name,
            count_filter=query_filter,
            exact=True
        )

        return result.count

    def health_check(self) -> bool:
        """
        Check if Qdrant is healthy and accessible.

        Returns:
            True if healthy, False otherwise
        """
        try:
            collections = self.client.get_collections()
            logger.info(f"Qdrant health check passed. Collections: {len(collections.collections)}")
            return True
        except Exception as e:
            logger.error(f"Qdrant health check failed: {e}")
            return False
