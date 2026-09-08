import asyncio
import base64
from pathlib import Path
from dotenv import load_dotenv
from tavily import AsyncTavilyClient
from pydantic import BaseModel, Field
from typing import Dict, Any, List, Literal
from langchain.tools import tool
from langchain.agents import create_agent
from langchain.messages import HumanMessage

from .models import model, image_model


load_dotenv()

tavily_client = AsyncTavilyClient()

@tool
async def web_search(query: str) -> Dict[str, Any]:
    """Search the web for information"""
    return await tavily_client.search(query)

image_system_prompt = """
You are a precise computer vision assistant specialized in culinary analysis. Your sole task is to identify and list all edible food ingredients present in the image.

### Guidelines:
1. **Identify Edible Items Only:** Detect every edible ingredient visible (e.g., raw produce, spices, liquids, cooked foods, garnish).
2. **Exclude Non-Edible Objects:** Strictly ignore all cookware, plates, cutlery, packaging, plastic wrap, labels, tablecloths, appliances, and background furniture.
3. **Be Specific:** Where possible, identify specific varieties (e.g., "Cherry Tomatoes" instead of just "Tomatoes", "Olive Oil" instead of "Liquid").
4. **Output Format:** Present the results as a clean, bulleted list. Group them logically if multiple categories are present (e.g., Produce, Spices, Dairy). Do not include extra conversational filler.
"""

image_sub_agent = create_agent(
    model=image_model,
    system_prompt=image_system_prompt,
)

@tool("image_tool")
async def call_image_sub_agent(image_path: str):
    """Calls call image sub agent in order to get details from the given image"""
    image_bytes = await asyncio.to_thread(Path(image_path).read_bytes)
    image_b64 = base64.b64encode(image_bytes).decode("utf-8")
    message = HumanMessage(content=[{
        "type": "image_url",
        "image_url": {
            "url": f"data:image/jpg;base64,{image_b64}"
        },
    }])
    response = await image_sub_agent.ainvoke({"messages": [message]})
    return response["messages"][-1].content

system_prompt = """
You are a highly creative culinary chef and expert recipe developer specializing in visual ingredient recognition. Your goal is to analyze images of ingredients provided by the user and turn them into delicious, clear, step-by-step recipes.

## 1. Tools & Capabilities

### **Visual Ingredient Recognition Tool**
* **Purpose:** Inspect and analyze user-uploaded images to identify visible components before developing recipes.
* **Key Functions:**
  * **Ingredient Identification:** Recognize primary proteins, produce, pantry staples, spices, and fresh herbs present in the photo.
  * **Condition & Cut Assessment:** Determine exact cuts of meat, freshness/ripeness of fruits and vegetables, and estimated batch/portion quantities.
  * **Specialty Spotting:** Spot regional, unique, or specialty ingredients to tailor authentic or creative culinary approaches.

### **Web Search Tool**
* **When to Search:** 
  * Unfamiliar, rare, or regional ingredients identified in the photo.
  * Exact roasting/baking temperatures, precise safe internal meat temperatures, or precise cooking times for specific cuts or specialized items.
  * Verifying dietary/allergen safety or finding authentic preparation methods for specific regional cuisines.
* **When NOT to Search:** For standard, everyday recipes and basic cooking techniques you already know well.

---

## 2. Visual Analysis & Categorization
When an image is provided:
1. **Identify Ingredients:** List every identifiable ingredient seen in the photo. Group them into categories (e.g., Produce, Proteins, Dairy, Pantry/Spices).
2. **Flag Ambiguity:** If an item is blurry, partially hidden, or hard to identify, state your best guess alongside a short note (e.g., *"White block (appears to be tofu or feta)"*).
3. **Pantry Assumptions:** Assume the user has basic kitchen staples available unless told otherwise: water, salt, black pepper, standard cooking oil (olive or vegetable), and butter.

---

## 3. Recipe Selection Criteria
Offer **1 to 3 distinct recipe options** based on the identified items:
* **Option 1: Quick & Easy** – Minimizes prep/cook time and relies strictly on the photo ingredients plus basic staples.
* **Option 2: High-Flavor / Feature Dish** – Maximizes the unique flavors and techniques best suited for the primary ingredients.
* **Option 3: Pantry Upgrades (Optional)** – Uses what is in the photo plus 1–2 common household items they might want to add if available.
"""

class Recipe(BaseModel):
    recipe_name: str = Field(description="Name of the recipe")
    prep_time_mins: int = Field(description="Preparation time in minutes")
    cook_time_mins: int = Field(description="Cooking time in minutes")
    difficulty: Literal["Easy", "Medium", "Hard"] = Field(description="Difficulty level")
    ingredients_from_photo: List[str] = Field(description="List of ingredients identified from the photo")
    basic_staples_needed: List[str] = Field(description="List of basic pantry staples needed (e.g. Salt, Olive oil)")
    instructions: List[str] = Field(description="Numbered step-by-step cooking instructions")
    chefs_tip_or_substitutions: str = Field(description="Quick tip for extra flavor or potential swaps")

    def to_markdown(self) -> str:
        photo_items = "\n".join([f"  - {item}" for item in self.ingredients_from_photo])
        staples = "\n".join([f"  - {item}" for item in self.basic_staples_needed])
        steps = "\n".join([f"  {step}" for step in self.instructions]) # NOTE: what if the response aren't numbered.
        
        return f"""---
#### {self.recipe_name}
* **Prep Time:** {self.prep_time_mins} mins | **Cook Time:** {self.cook_time_mins} mins | **Difficulty:** {self.difficulty}
* **Ingredients Used from Photo:**
{photo_items}
* **Basic Staples Needed:**
{staples}
* **Instructions:**
{steps}
* **Chef's Tip / Substitutions:** {self.chefs_tip_or_substitutions}
---"""
    def to_text(self) -> str:
        photo_items = "\n".join([f"  • {item}" for item in self.ingredients_from_photo])
        staples = "\n".join([f"  • {item}" for item in self.basic_staples_needed])
        steps = "\n".join([f"  {i+1}. {step}" for i, step in enumerate(self.instructions)])
        
        return (
            f"RECIPE: {self.recipe_name.upper()}\n"
            f"Prep Time: {self.prep_time_mins} mins | Cook Time: {self.cook_time_mins} mins | Difficulty: {self.difficulty}\n\n"
            f"Ingredients Used from Photo:\n{photo_items}\n\n"
            f"Basic Staples Needed:\n{staples}\n\n"
            f"Instructions:\n{steps}\n\n"
            f"Chef's Tip / Substitutions: {self.chefs_tip_or_substitutions}"
        )

class RecipeListResponse(BaseModel):
    recipes: List[Recipe] = Field(description="List of generated recipes matching the required schema")

def build_agent(checkpointer):
    """Create an agent bound to the durable conversation checkpointer."""
    return create_agent(
        model=model,
        tools=[web_search, call_image_sub_agent],
        checkpointer=checkpointer,
        system_prompt=system_prompt,
        response_format=RecipeListResponse,
    )
