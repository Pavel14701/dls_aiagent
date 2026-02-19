from qdrant_client import AsyncQdrantClient

from config import RagConfig


def get_quadrant_pool(config: RagConfig) -> AsyncQdrantClient:
    return AsyncQdrantClient(
            host=config.qdrant_host,
            prefer_grpc=True,
            port=config.qdrant_port,
            grpc_port=config.qdrant_grpc,
            pool_size=config.qdrant_ps,
            timeout=60
    )