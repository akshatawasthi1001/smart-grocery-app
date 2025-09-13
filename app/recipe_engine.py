import json
import re
from app.models import Recipe, InventoryItem

class RecipeRecommendationEngine:
    @staticmethod
    def normalize_ingredient_name(ingredient):
        """Normalize ingredient names for better matching"""
        ingredient = ingredient.lower().strip()

        # Remove common cooking terms and measurements
        remove_words = ['fresh', 'dried', 'chopped', 'minced', 'sliced', 'diced', 
                       'cup', 'cups', 'tablespoon', 'tablespoons', 'teaspoon', 'teaspoons',
                       'pound', 'pounds', 'ounce', 'ounces', 'gram', 'grams', 'kg',
                       'large', 'small', 'medium', 'whole', 'half', 'quarter',
                       'clove', 'cloves', 'bunch', 'head', 'piece', 'pieces']

        for word in remove_words:
            ingredient = re.sub(r'\b' + word + r'\b', '', ingredient)

        # Remove numbers and special characters
        ingredient = re.sub(r'[0-9]+', '', ingredient)
        ingredient = re.sub(r'[^a-zA-Z\s]', '', ingredient)
        ingredient = ' '.join(ingredient.split())

        return ingredient.strip()

    @staticmethod
    def get_available_ingredients_for_user(user_id):
        """Get list of available ingredients from user's inventory"""
        items = InventoryItem.query.filter(
            InventoryItem.user_id == user_id,
            InventoryItem.is_available == True,
            InventoryItem.quantity > 0
        ).all()
        return [item.name.lower().strip() for item in items]

    @staticmethod
    def calculate_recipe_match(recipe, available_ingredients):
        """Calculate how many ingredients of a recipe are available"""
        recipe_ingredients = recipe.get_ingredients()
        normalized_available = [
            RecipeRecommendationEngine.normalize_ingredient_name(ing) 
            for ing in available_ingredients
        ]

        available_count = 0
        missing_ingredients = []

        for recipe_ingredient in recipe_ingredients:
            normalized_recipe_ing = RecipeRecommendationEngine.normalize_ingredient_name(recipe_ingredient)

            found = False
            for available_ing in normalized_available:
                normalized_available_ing = RecipeRecommendationEngine.normalize_ingredient_name(available_ing)

                if (normalized_recipe_ing in normalized_available_ing or 
                    normalized_available_ing in normalized_recipe_ing or
                    any(word in normalized_available_ing.split() 
                        for word in normalized_recipe_ing.split() 
                        if len(word) > 3)):
                    found = True
                    break

            if found:
                available_count += 1
            else:
                missing_ingredients.append(recipe_ingredient)

        total_ingredients = len(recipe_ingredients)
        match_percentage = (available_count / total_ingredients * 100) if total_ingredients > 0 else 0

        return {
            'available_count': available_count,
            'total_ingredients': total_ingredients,
            'match_percentage': round(match_percentage, 1),
            'missing_ingredients': missing_ingredients
        }

    @staticmethod
    def get_recipe_recommendations_for_user(user_id, min_match_percentage=30):
        """Get recipe recommendations based on user's available ingredients"""
        available_ingredients = RecipeRecommendationEngine.get_available_ingredients_for_user(user_id)
        all_recipes = Recipe.query.all()

        recommendations = []

        for recipe in all_recipes:
            match_info = RecipeRecommendationEngine.calculate_recipe_match(recipe, available_ingredients)

            if match_info['match_percentage'] >= min_match_percentage:
                recipe_dict = recipe.to_dict()
                recipe_dict['match_info'] = match_info
                recommendations.append(recipe_dict)

        # Sort by match percentage (highest first), then by rating
        recommendations.sort(
            key=lambda x: (x['match_info']['match_percentage'], x.get('rating', 0)), 
            reverse=True
        )

        return recommendations
