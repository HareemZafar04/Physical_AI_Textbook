import os
from qdrant_client import QdrantClient
from qdrant_client.http import models
from typing import List, Dict, Optional
from dotenv import load_dotenv
from embeddings import embedding_provider
import uuid

load_dotenv()

class MockVectorStore:
    def __init__(self):
        self.collection_name = os.getenv("QDRANT_COLLECTION_NAME", "documents")
        self.points = []  # Store points in memory for development
        print(f"Using mock vector store for development - collection: {self.collection_name}")

    def _get_vector_size(self) -> int:
        """
        Determine vector size based on the embedding provider
        """
        # Check which provider is configured and return appropriate size
        if os.getenv("GEMINI_API_KEY"):
            return 768  # Google's embedding-001 returns 768-dimensional vectors
        elif os.getenv("OPENAI_API_KEY"):
            return 1536  # OpenAI's text-embedding-ada-002 returns 1536-dimensional vectors
        else:
            return 768  # Default fallback

    def _create_collection(self):
        """
        Mock collection creation
        """
        print(f"Mock collection {self.collection_name} initialized in memory")

    async def upsert_vectors(self, chunks: List[Dict]) -> int:
        """
        Upsert document chunks to mock vector store
        """
        if not chunks:
            return 0

        # Extract texts to embed
        texts = [chunk['text'] for chunk in chunks]

        # Generate embeddings
        embeddings = await embedding_provider.embed_text(texts)

        # Prepare points for upsert
        for i, chunk in enumerate(chunks):
            point = {
                'id': str(len(self.points)),  # Using index as ID
                'vector': embeddings[i],
                'payload': {
                    'text': chunk['text'],
                    'metadata': chunk['metadata']
                }
            }
            self.points.append(point)

        return len(chunks)

    async def search(self, query: str, top_k: int = 5, context_ids: Optional[List[str]] = None) -> List[Dict]:
        """
        Search for similar documents in mock vector store using simple cosine similarity
        """
        import math

        if not self.points:
            return []

        # Generate embedding for the query
        query_embedding = await embedding_provider.embed_text([query])
        query_vector = query_embedding[0]

        # Calculate cosine similarity between query and all stored vectors
        similarities = []
        for point in self.points:
            # Calculate cosine similarity
            dot_product = sum(a * b for a, b in zip(query_vector, point['vector']))
            magnitude_a = math.sqrt(sum(a * a for a in query_vector))
            magnitude_b = math.sqrt(sum(b * b for b in point['vector']))

            if magnitude_a == 0 or magnitude_b == 0:
                similarity = 0
            else:
                similarity = dot_product / (magnitude_a * magnitude_b)

            similarities.append((similarity, point))

        # Sort by similarity (descending)
        similarities.sort(key=lambda x: x[0], reverse=True)

        # Get top_k results
        top_results = similarities[:top_k]

        # Format results
        formatted_results = []
        for similarity, point in top_results:
            formatted_results.append({
                'id': point['id'],
                'text': point['payload']['text'],
                'metadata': point['payload']['metadata'],
                'score': similarity
            })

        return formatted_results

    def delete_collection(self):
        """
        Delete the entire collection (use with caution)
        """
        self.points = []
        print(f"Mock collection {self.collection_name} cleared")

class QdrantVectorStore:
    def __init__(self):
        self.url = os.getenv("QDRANT_URL")

        # Use mock implementation if no QDRANT_URL is provided
        if not self.url:
            print("No QDRANT_URL provided, using mock vector store for development")
            self.mock_store = MockVectorStore()
            self.use_mock = True
        else:
            self.use_mock = False  # Set this before calling _create_collection
            self.api_key = os.getenv("QDRANT_API_KEY")
            self.collection_name = os.getenv("QDRANT_COLLECTION_NAME", "documents")

            # Initialize Qdrant client
            if self.api_key:
                self.client = QdrantClient(url=self.url, api_key=self.api_key)
            else:
                self.client = QdrantClient(url=self.url)

            # Create collection if it doesn't exist
            self._create_collection()

    def _get_vector_size(self) -> int:
        """
        Determine vector size based on the embedding provider
        This method is synchronous and determines vector size based on environment variables
        """
        # Check which provider is configured and return appropriate size
        if os.getenv("GEMINI_API_KEY"):
            return 768  # Google's embedding-001 returns 768-dimensional vectors
        elif os.getenv("OPENAI_API_KEY"):
            return 1536  # OpenAI's text-embedding-ada-002 returns 1536-dimensional vectors
        else:
            return 768  # Default fallback

    def _create_collection(self):
        """
        Create the collection in Qdrant if it doesn't exist
        """
        if self.use_mock:
            return self.mock_store._create_collection()

        try:
            # Try to get collection info to check if it exists
            collection_info = self.client.get_collection(self.collection_name)
            print(f"Collection {self.collection_name} already exists")
        except:
            # Collection doesn't exist, create it
            vector_size = self._get_vector_size()
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(
                    size=vector_size,
                    distance=models.Distance.COSINE
                )
            )
            print(f"Created collection {self.collection_name} with vector size {vector_size}")

    async def upsert_vectors(self, chunks: List[Dict]) -> int:
        """
        Upsert document chunks to Qdrant or mock store
        """
        if self.use_mock:
            return await self.mock_store.upsert_vectors(chunks)

        if not chunks:
            return 0

        # Extract texts to embed
        texts = [chunk['text'] for chunk in chunks]

        # Generate embeddings
        embeddings = await embedding_provider.embed_text(texts)

        # Prepare points for upsert
        points = []
        for i, chunk in enumerate(chunks):
            points.append(
                models.PointStruct(
                    id=i,  # Using index as ID - in production, use a proper UUID
                    vector=embeddings[i],
                    payload={
                        'text': chunk['text'],
                        'metadata': chunk['metadata']
                    }
                )
            )

        # Upsert to Qdrant
        self.client.upsert(
            collection_name=self.collection_name,
            points=points
        )

        return len(chunks)

    async def search(self, query: str, top_k: int = 5, context_ids: Optional[List[str]] = None) -> List[Dict]:
        """
        Search for similar documents in Qdrant or mock store
        """
        if self.use_mock:
            return await self.mock_store.search(query, top_k, context_ids)

        # Generate embedding for the query
        query_embedding = await embedding_provider.embed_text([query])
        query_vector = query_embedding[0]

        # Prepare filters if context_ids are provided
        if context_ids:
            # Filter to only include specific document IDs
            filter_condition = models.Filter(
                must=[
                    models.HasIdCondition(
                        has_id=[int(id_str) for id_str in context_ids if id_str.isdigit()]
                    )
                ]
            )
            # Handle potential API differences in qdrant-client versions
            try:
                results = self.client.search(
                    collection_name=self.collection_name,
                    query_vector=query_vector,
                    query_filter=filter_condition,
                    limit=top_k
                )
            except AttributeError:
                # Fallback for different qdrant-client API versions
                results = self.client.search_points(
                    collection_name=self.collection_name,
                    query=query_vector,
                    query_filter=filter_condition,
                    limit=top_k
                )
        else:
            # Handle potential API differences in qdrant-client versions
            try:
                results = self.client.search(
                    collection_name=self.collection_name,
                    query_vector=query_vector,
                    limit=top_k
                )
            except AttributeError:
                # Fallback for different qdrant-client API versions
                results = self.client.search_points(
                    collection_name=self.collection_name,
                    query=query_vector,
                    limit=top_k
                )

        # Format results
        formatted_results = []
        for result in results:
            formatted_results.append({
                'id': str(result.id),
                'text': result.payload.get('text', ''),
                'metadata': result.payload.get('metadata', {}),
                'score': result.score
            })

        return formatted_results

    def delete_collection(self):
        """
        Delete the entire collection (use with caution)
        """
        if self.use_mock:
            self.mock_store.delete_collection()
        else:
            self.client.delete_collection(self.collection_name)