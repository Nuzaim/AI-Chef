import base64
import chainlit as cl
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.runnables.config import RunnableConfig

from src.agent import agent


load_dotenv()

@cl.on_message
async def main(message: cl.Message):
    """
    This function is called every time a user inputs a message in the UI.
    It sends back an intermediate response from the tool, followed by the final answer.

    Args:
        message: The user's message.

    Returns:
        None.
    """
    config: RunnableConfig = {
        "configurable": {"thread_id": cl.context.session.thread_id}
    }
    images = [file for file in message.elements if "image" in file.mime]
    if not images and not message.content:
        await cl.Message(content="No inputs or text messages received!!").send()
        return
    if len(images)>1:
        await cl.Message(content="Only first image is considered!").send()
    if images:
        local_path = images[0].path
        user_prompt = f"The user uploaded an image located at '{local_path}'. Request details: {message.content}"
    else:
        user_prompt = message.content

    inputs = {"messages": [HumanMessage(content=user_prompt)]}
    res = await agent.ainvoke(inputs, config)

    recipes = res["structured_response"].recipes
    response_message = "\n\n".join([r.to_text() for r in recipes])

    await cl.Message(response_message).send()

# @cl.on_message
# async def main(msg: cl.Message):
#     # Check if any files were attached
#     if not msg.elements:
#         await cl.Message(content="You sent a message without an image!").send()
#         return
#
#     # Filter out image files using MIME type
#     images = [file for file in msg.elements if "image" in file.mime]
#
#     if images:
#         # Access image metadata and file path
#         first_image = images[0]
#         
#         # You can access path or content bytes
#         image_path = first_image.path
#         image_name = first_image.name
#
#         # Echo the image back to the user
#         response_element = cl.Image(path=image_path, name=image_name, display="inline")
#         
#         await cl.Message(
#             content=f"Received your photo: `{image_name}`!",
#             elements=[response_element]
#         ).send()
