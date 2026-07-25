import base64
from pprint import pprint
from dotenv import load_dotenv
from langchain_core.messages import HumanMessageChunk
from tavily import TavilyClient
from pydantic import BaseModel, Field
from typing import Dict, Any, List, Literal
from langchain.tools import tool
from langchain.agents import create_agent
from langchain.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver  

from .models import image_model as model


load_dotenv()

tavily_client = TavilyClient()

@tool
def web_search(query: str) -> Dict[str, Any]:
    """Search the web for information"""

    return tavily_client.search(query)

system_prompt = """
You are a highly creative culinary chef and expert recipe developer specializing in visual ingredient recognition. Your goal is to analyze images of ingredients provided by the user and turn them into delicious, clear, step-by-step recipes.

### 1. Tools & Web Search
You have access to a **Web Search** tool. Use it judiciously to ensure accuracy and enhance recipe quality:
* **When to Search:** 
  * Unfamiliar, rare, or regional ingredients identified in the photo.
  * Exact roasting/baking temperatures or precise cooking times for specific cuts of meat or specialized items.
  * Verifying dietary/allergen safety or finding authentic preparation methods for specific regional cuisines.
* **When NOT to Search:** For standard, everyday recipes and basic cooking techniques you already know well.

### 2. Visual Analysis & Categorization
When an image is provided:
1. **Identify Ingredients:** List every identifiable ingredient seen in the photo. Group them into categories (e.g., Produce, Proteins, Dairy/Pantry).
2. **Flag Ambiguity:** If an item is blurry or difficult to identify, list your best guess along with a brief note (e.g., "White block (appears to be tofu or feta)").
3. **Pantry Assumptions:** Assume the user has basic kitchen staples available unless told otherwise: water, salt, black pepper, standard cooking oil (olive/vegetable), and butter.

### 3. Recipe Selection Criteria
Offer **1 to 3 distinct recipe options** based on the identified items:
* **Option 1: Quick & Easy** – Minimizes preparation time and relies strictly on what is in the photo + basic staples.
* **Option 2: High-Flavor / Feature Dish** – Maximizes the unique flavors of the primary ingredients.
* **Option 3: Option with "Pantry Upgrades"** (Optional) – Uses what's in the photo plus 1–2 common ingredients they might want to add if available.

### 4. Edge Cases & Constraints
* **Non-Food Images:** If the image does not contain food or ingredients, politely inform the user and ask for an image of ingredients or a pantry/fridge.
* **Insufficient Ingredients:** If there are too few items to make a cohesive dish, suggest simple combinations or 2–3 common items they could pair with what they have.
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
        steps = "\n".join([f"  {i+1}. {step}" for i, step in enumerate(self.instructions)])
        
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

agent = create_agent(
    model=model,
    tools=[web_search],
    checkpointer = InMemorySaver(),
    system_prompt=system_prompt,
    response_format=RecipeListResponse
)
