import uuid
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, FieldCondition, Filter, MatchValue, PointStruct, VectorParams
from app.config import settings

VECTOR_SIZE = 384  # all-MiniLM-L6-v2 output dimension

client = QdrantClient(url=settings.qdrant_url)


def ensure_collection() -> None:
    collections = client.get_collections().collections
    existing_names = [collection.name for collection in collections]

    if settings.qdrant_collection not in existing_names:
        client.create_collection(
            collection_name=settings.qdrant_collection,
            vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
        )


def create_stable_point_id(document_id: str, chunk_index: int) -> str:
    """
    Qdrant point ID must be UUID or unsigned integer.
    We create a deterministic UUID using document_id + chunk_index.
    """
    namespace_uuid = uuid.UUID(document_id)
    return str(uuid.uuid5(namespace_uuid, str(chunk_index)))


def upsert_chunks(document_id: str, filename: str, chunks: list[str], vectors: list[list[float]]) -> None:
    points = []

    for index, (chunk, vector) in enumerate(zip(chunks, vectors)):
        point_id = create_stable_point_id(document_id, index)

        points.append(
            PointStruct(
                id=point_id,
                vector=vector,
                payload={
                    "document_id": document_id,
                    "filename": filename,
                    "chunk_index": index,
                    "text": chunk,
                },
            )
        )

    client.upsert(collection_name=settings.qdrant_collection, points=points)


def search_chunks(query_vector: list[float], document_id: str | None = None, limit: int = 5):
    query_filter = None

    if document_id:
        query_filter = Filter(
            must=[
                FieldCondition(
                    key="document_id",
                    match=MatchValue(value=document_id),
                )
            ]
        )

    response = client.query_points(
        collection_name=settings.qdrant_collection,
        query=query_vector,
        query_filter=query_filter,
        limit=limit,
        with_payload=True,
    )

    return response.points