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
    inputs = {"messages": [HumanMessage(content=message.content)]}
    config: RunnableConfig = {
        "configurable": {"thread_id": cl.context.session.thread_id}
    }

    # Filter out image files using MIME type
    images = [file for file in message.elements if "image" in file.mime]

    if not images and not message.content:
        await cl.Message(content="No inputs or text messages received!!").send()
        return
    if images:
        if len(images)>1:
            await cl.Message(content="Only first image is considered.").send()
        image = images[0]
        # Access image metadata and file path
        image_path = image.path
        image_name = image.name

        # You can add the image path to the inputs if your agent can handle it
        # inputs["image_path"] = image_path
        # TODO: handle image_paths in the agent.

        with open(image_path, "rb") as img_file:
            image_bytes = img_file.read()
            image_b64 = base64.b64encode(image_bytes).decode("utf-8")

        inputs["messages"].append(
            HumanMessage(content=[
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{image_b64}"
                    },
                },
            ])
        )

    # Call the tool
    res = agent.invoke(inputs, config)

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
