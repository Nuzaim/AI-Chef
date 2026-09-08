"""Chainlit message handling for the recipe assistant."""

import chainlit as cl
from langchain_core.messages import HumanMessage
from langchain_core.runnables.config import RunnableConfig

from src.chainlit_runtime import get_agent


async def handle_message(message: cl.Message) -> None:
    """Turn a text prompt or first uploaded image into formatted recipes."""
    agent = get_agent()
    if agent is None:
        await cl.Message(
            content="The recipe service is still starting; please retry shortly."
        ).send()
        return

    images = [file for file in message.elements if file.mime and "image" in file.mime]
    if not images and not message.content:
        await cl.Message(content="No inputs or text messages received!!").send()
        return
    if len(images) > 1:
        await cl.Message(content="Only first image is considered!").send()

    user_prompt = message.content
    if images:
        user_prompt = (
            f"The user uploaded an image located at '{images[0].path}'. "
            f"Request details: {message.content}"
        )

    config: RunnableConfig = {
        "configurable": {"thread_id": cl.context.session.thread_id}
    }
    result = await agent.ainvoke({"messages": [HumanMessage(content=user_prompt)]}, config)
    response_message = "\n\n".join(
        recipe.to_text() for recipe in result["structured_response"].recipes
    )
    await cl.Message(response_message).send()
