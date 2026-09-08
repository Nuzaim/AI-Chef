import chainlit as cl

from src.chainlit_messages import handle_message
from src.chainlit_persistence import create_data_layer
from src.chainlit_runtime import shutdown as shutdown_runtime
from src.chainlit_runtime import startup as startup_runtime

@cl.data_layer
def get_data_layer():
    return create_data_layer()


@cl.on_app_startup
async def startup():
    await startup_runtime()


@cl.on_app_shutdown
async def shutdown():
    await shutdown_runtime()


@cl.on_message
async def main(message: cl.Message):
    await handle_message(message)
