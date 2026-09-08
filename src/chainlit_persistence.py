"""Chainlit persistence and S3 attachment storage configuration."""

import os

from chainlit.data.chainlit_data_layer import ChainlitDataLayer
from chainlit.data.storage_clients.s3 import S3StorageClient
from dotenv import load_dotenv


load_dotenv()
CHAINLIT_DATABASE_URL = os.getenv(
    "CHAINLIT_DATABASE_URL", "postgresql://ai_chef:ai_chef@localhost:5432/ai_chef"
)
CHECKPOINTER_DATABASE_URL = os.getenv(
    "CHECKPOINTER_DATABASE_URL",
    "postgresql://ai_chef:ai_chef@localhost:5432/ai_chef",
)
S3_PREFIX = os.getenv("S3_PREFIX", "chat-uploads/")


class PrefixedStorage:
    """Store Chainlit attachments below the configured S3 prefix."""

    def __init__(self, storage: S3StorageClient) -> None:
        self.storage = storage

    def _object_key(self, object_key: str) -> str:
        return (
            object_key if object_key.startswith(S3_PREFIX) else S3_PREFIX + object_key
        )

    async def upload_file(self, object_key: str, *args, **kwargs):
        result = await self.storage.upload_file(
            self._object_key(object_key), *args, **kwargs
        )
        if result.get("object_key"):
            result["object_key"] = self._object_key(result["object_key"])
        return result

    async def get_read_url(self, object_key: str):
        return await self.storage.get_read_url(self._object_key(object_key))

    async def delete_file(self, object_key: str):
        return await self.storage.delete_file(self._object_key(object_key))

    async def close(self):
        # Chainlit 2.11.1 incorrectly awaits boto3's synchronous ``close``.
        # Do not delegate to that implementation, which raises ``TypeError``
        # on shutdown.
        close = getattr(self.storage.client, "close", None)
        if close is not None:
            close()


def create_data_layer() -> ChainlitDataLayer:
    """Create the PostgreSQL-backed Chainlit data layer and optional S3 storage."""
    bucket = os.getenv("S3_BUCKET")
    if not bucket:
        return ChainlitDataLayer(database_url=CHAINLIT_DATABASE_URL)

    storage = S3StorageClient(
        bucket=bucket,
        region_name=os.getenv("AWS_REGION", "us-east-1"),
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
        endpoint_url=os.getenv("S3_ENDPOINT_URL"),
    )
    return ChainlitDataLayer(
        database_url=CHAINLIT_DATABASE_URL, storage_client=PrefixedStorage(storage)
    )
