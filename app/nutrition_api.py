import requests
import json
from app.config import Config
from app.models import Recipe
import time
from functools import lru_cache
import logging

class NutritionAPI:
    """Handle nutrition data from external APIs"""

    def __init__(self):
        self.spoonacular_key = Config.SPOONACULAR_API_KEY
        self.base_url = "https://api.spoonacular.com"
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json'
        })

    @lru_cache(maxsize=100)
    def get_ingredient_nutrition(self, ingredient_name, amount=100, unit='grams'):
        """Get nutrition information for a single ingredient"""
        if not self.spoonacular_key:
            return self._get_fallback_nutrition(ingredient_name)

        try:
            url = f"{self.base_url}/food/ingredients/search"
            params = {
                'apiKey': self.spoonacular_key,
                'query': ingredient_name,
                'number': 1
            }

            response = self.session.get(url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if data['results']:
                    ingredient_id = data['results'][0]['id']
                    return self._get_ingredient_nutrition_by_id(ingredient_id, amount, unit)

            return self._get_fallback_nutrition(ingredient_name)

        except Exception as e:
            logging.error(f"Error fetching nutrition for {ingredient_name}: {e}")
            return self._get_fallback_nutrition(ingredient_name)

    def _get_ingredient_nutrition_by_id(self, ingredient_id, amount, unit):
        """Get detailed nutrition for ingredient by ID"""
        try:
            url = f"{self.base_url}/food/ingredients/{ingredient_id}/information"
            params = {
                'apiKey': self.spoonacular_key,
                'amount': amount,
                'unit': unit
            }

            response = self.session.get(url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                return self._parse_spoonacular_nutrition(data.get('nutrition', {}))

        except Exception as e:
            logging.error(f"Error fetching detailed nutrition for ID {ingredient_id}: {e}")

        return None

    def _parse_spoonacular_nutrition(self, nutrition_data):
        """Parse Spoonacular nutrition data into standardized format"""
        nutrients = {n['name'].lower(): n['amount'] for n in nutrition_data.get('nutrients', [])}

        return {
            'calories': nutrients.get('calories', 0),
            'protein': nutrients.get('protein', 0),
            'fat': nutrients.get('fat', 0),
            'carbs': nutrients.get('carbohydrates', 0),
            'fiber': nutrients.get('fiber', 0),
            'sugar': nutrients.get('sugar', 0),
            'sodium': nutrients.get('sodium', 0),
            'vitamin_c': nutrients.get('vitamin c', 0),
            'calcium': nutrients.get('calcium', 0),
            'iron': nutrients.get('iron', 0)
        }

    def _get_fallback_nutrition(self, ingredient_name):
        """Get fallback nutrition data when API is unavailable"""
        # Load from local nutrition database
        try:
            with open('data/nutrition_data.json', 'r') as f:
                nutrition_db = json.load(f)

            # Try exact match first
            if ingredient_name.lower() in nutrition_db:
                return nutrition_db[ingredient_name.lower()]

            # Try partial matches
            for key, value in nutrition_db.items():
                if ingredient_name.lower() in key or key in ingredient_name.lower():
                    return value

            # Return basic default values
            return {
                'calories': 50,
                'protein': 1,
                'fat': 0.5,
                'carbs': 10,
                'fiber': 1,
                'sugar': 2,
                'sodium': 5,
                'vitamin_c': 0,
                'calcium': 10,
                'iron': 0.5
            }

        except Exception as e:
            logging.error(f"Error loading fallback nutrition: {e}")
            return self._get_basic_nutrition()

    def _get_basic_nutrition(self):
        """Return very basic nutrition estimates"""
        return {
            'calories': 50,
            'protein': 1,
            'fat': 0.5,
            'carbs': 10,
            'fiber': 1,
            'sugar': 2,
            'sodium': 5,
            'vitamin_c': 0,
            'calcium': 10,
            'iron': 0.5
        }

    def calculate_recipe_nutrition(self, recipe):
        """Calculate total nutrition for a recipe"""
        if not recipe.get_ingredients():
            return {}

        total_nutrition = {
            'calories': 0,
            'protein': 0,
            'fat': 0,
            'carbs': 0,
            'fiber': 0,
            'sugar': 0,
            'sodium': 0,
            'vitamin_c': 0,
            'calcium': 0,
            'iron': 0
        }

        for ingredient in recipe.get_ingredients():
            # Extract quantity and unit from ingredient string (basic parsing)
            ingredient_nutrition = self.get_ingredient_nutrition(ingredient)
            if ingredient_nutrition:
                for nutrient, value in ingredient_nutrition.items():
                    total_nutrition[nutrient] += value

        # Calculate per-serving values
        servings = recipe.servings or 1
        per_serving_nutrition = {
            nutrient: round(value / servings, 2) 
            for nutrient, value in total_nutrition.items()
        }

        return {
            'total': total_nutrition,
            'per_serving': per_serving_nutrition,
            'servings': servings
        }

    def get_recipe_cost_estimate(self, recipe):
        """Get cost estimate for recipe ingredients"""
        if not recipe.get_ingredients():
            return 0.0

        # This would integrate with grocery price APIs
        # For now, return a basic estimate based on ingredient count
        ingredient_count = len(recipe.get_ingredients())
        base_cost_per_ingredient = 2.50  # Average cost per ingredient

        total_cost = ingredient_count * base_cost_per_ingredient

        # Adjust based on recipe complexity
        if recipe.difficulty == 'Hard':
            total_cost *= 1.3
        elif recipe.difficulty == 'Easy':
            total_cost *= 0.8

        return round(total_cost, 2)

    def update_recipe_nutrition_data(self, recipe_id):
        """Update nutrition data for a specific recipe"""
        recipe = Recipe.query.get(recipe_id)
        if not recipe:
            return False

        try:
            # Calculate nutrition
            nutrition_data = self.calculate_recipe_nutrition(recipe)
            recipe.set_nutrition_data(nutrition_data['per_serving'])

            # Update cost estimate
            cost_estimate = self.get_recipe_cost_estimate(recipe)
            recipe.cost_estimate = cost_estimate
            recipe.update_cost_per_serving()

            return True

        except Exception as e:
            logging.error(f"Error updating nutrition for recipe {recipe_id}: {e}")
            return False

    def bulk_update_recipes_nutrition(self):
        """Update nutrition data for all recipes"""
        recipes = Recipe.query.all()
        updated_count = 0

        for recipe in recipes:
            if self.update_recipe_nutrition_data(recipe.id):
                updated_count += 1
                time.sleep(0.1)  # Rate limiting

        return updated_count

class CostEstimator:
    """Handle cost estimation for ingredients and recipes"""

    def __init__(self):
        self.price_database = self._load_price_database()

    def _load_price_database(self):
        """Load local price database"""
        try:
            with open('data/price_data.json', 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            # Return basic price estimates
            return {
                'vegetables': 2.00,
                'fruits': 3.00,
                'meat': 8.00,
                'dairy': 4.00,
                'grains': 1.50,
                'spices': 0.50,
                'oils': 3.50,
                'default': 2.50
            }

    def estimate_ingredient_cost(self, ingredient_name, quantity=1, unit='pieces'):
        """Estimate cost for a single ingredient"""
        ingredient_lower = ingredient_name.lower()

        # Try to categorize ingredient
        if any(veg in ingredient_lower for veg in ['tomato', 'onion', 'carrot', 'pepper', 'lettuce', 'spinach']):
            base_cost = self.price_database.get('vegetables', 2.00)
        elif any(fruit in ingredient_lower for fruit in ['apple', 'banana', 'orange', 'berry', 'grape']):
            base_cost = self.price_database.get('fruits', 3.00)
        elif any(meat in ingredient_lower for meat in ['chicken', 'beef', 'pork', 'fish', 'turkey']):
            base_cost = self.price_database.get('meat', 8.00)
        elif any(dairy in ingredient_lower for dairy in ['milk', 'cheese', 'yogurt', 'butter']):
            base_cost = self.price_database.get('dairy', 4.00)
        elif any(grain in ingredient_lower for grain in ['rice', 'pasta', 'bread', 'flour', 'oats']):
            base_cost = self.price_database.get('grains', 1.50)
        elif any(spice in ingredient_lower for spice in ['salt', 'pepper', 'garlic', 'herb', 'spice']):
            base_cost = self.price_database.get('spices', 0.50)
        else:
            base_cost = self.price_database.get('default', 2.50)

        # Adjust based on quantity and unit
        if unit in ['kg', 'pounds']:
            multiplier = quantity
        elif unit in ['g', 'oz']:
            multiplier = quantity / 100  # Assume price is per 100g
        elif unit in ['liters', 'quarts']:
            multiplier = quantity
        elif unit in ['ml', 'cups']:
            multiplier = quantity / 250  # Assume price is per 250ml
        else:
            multiplier = quantity / 2  # Default assumption for pieces

        return base_cost * multiplier

# Initialize global instances
nutrition_api = NutritionAPI()
cost_estimator = CostEstimator()
