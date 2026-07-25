from langchain_nvidia_ai_endpoints import ChatNVIDIA

# Nemotron 3 Ultra - frontier reasoning and agentic workflows
model = ChatNVIDIA(model="nvidia/nemotron-3-ultra-550b-a55b")
image_model = ChatNVIDIA(model="nvidia/nemotron-nano-12b-v2-vl")
