"""Application lifecycle and durable recipe-agent state."""

from contextlib import AsyncExitStack
from pathlib import Path

from chainlit.data import get_data_layer
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from src.agent import build_agent
from src.chainlit_persistence import CHECKPOINTER_DATABASE_URL


_runtime_resources: AsyncExitStack | None = None
_agent = None
SCHEMA_PATH = Path(__file__).parent.parent / "infra" / "chainlit-schema.sql"


async def startup() -> None:
    """Initialize durable checkpoints, Chainlit storage, and the recipe agent.

    Chainlit owns the registered data layer's close lifecycle. The exit stack
    owns only resources created by this application, across Chainlit's split
    startup and shutdown callbacks.
    """
    global _runtime_resources, _agent

    resources = AsyncExitStack()
    try:
        checkpointer = await resources.enter_async_context(
            AsyncPostgresSaver.from_conn_string(CHECKPOINTER_DATABASE_URL)
        )
        await checkpointer.setup()

        data_layer = get_data_layer()
        if data_layer is not None:
            await data_layer.connect()
            if data_layer.pool is None:
                raise RuntimeError("Chainlit data layer did not create a connection pool")
            async with data_layer.pool.acquire() as connection:
                await connection.execute(SCHEMA_PATH.read_text())

        _agent = build_agent(checkpointer)
    except BaseException:
        await resources.aclose()
        raise

    _runtime_resources = resources


async def shutdown() -> None:
    """Close application-owned resources before Chainlit closes its data layer."""
    global _runtime_resources, _agent

    _agent = None
    if _runtime_resources is not None:
        await _runtime_resources.aclose()
        _runtime_resources = None


def get_agent():
    """Return the initialized agent, or ``None`` while the app is starting."""
    return _agent
