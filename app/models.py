from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date
import json
import os

db = SQLAlchemy()

# User Model for Authentication
class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    first_name = db.Column(db.String(50))
    last_name = db.Column(db.String(50))

    # Preferences
    dietary_restrictions = db.Column(db.Text)  # JSON string
    notification_enabled = db.Column(db.Boolean, default=True)
    expiry_warning_days = db.Column(db.Integer, default=3)

    # Timestamps
    date_joined = db.Column(db.DateTime, default=datetime.utcnow)
    last_seen = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    inventory_items = db.relationship('InventoryItem', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    meal_plans = db.relationship('MealPlan', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    shopping_items = db.relationship('ShoppingListItem', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    notifications = db.relationship('Notification', backref='user', lazy='dynamic', cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def get_dietary_restrictions(self):
        if self.dietary_restrictions:
            return json.loads(self.dietary_restrictions)
        return []

    def set_dietary_restrictions(self, restrictions):
        self.dietary_restrictions = json.dumps(restrictions)

    def to_dict(self):
        return {
            'id': self.id,
            'email': self.email,
            'username': self.username,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'dietary_restrictions': self.get_dietary_restrictions(),
            'notification_enabled': self.notification_enabled,
            'expiry_warning_days': self.expiry_warning_days
        }

# Enhanced Inventory Model
class InventoryItem(db.Model):
    __tablename__ = 'inventory_items'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    quantity = db.Column(db.Float, default=1.0)
    unit = db.Column(db.String(20), default='pieces')
    category = db.Column(db.String(50))
    brand = db.Column(db.String(100))

    # Enhanced fields
    purchase_date = db.Column(db.DateTime, default=datetime.utcnow)
    expiry_date = db.Column(db.DateTime, nullable=True)
    cost_per_unit = db.Column(db.Float, default=0.0)
    barcode = db.Column(db.String(50))
    notes = db.Column(db.Text)

    # Status fields
    date_added = db.Column(db.DateTime, default=datetime.utcnow)
    date_updated = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_available = db.Column(db.Boolean, default=True)
    is_running_low = db.Column(db.Boolean, default=False)
    min_quantity = db.Column(db.Float, default=1.0)

    def days_until_expiry(self):
        if not self.expiry_date:
            return None
        return (self.expiry_date - datetime.utcnow()).days

    def is_expired(self):
        if not self.expiry_date:
            return False
        return self.expiry_date < datetime.utcnow()

    def is_expiring_soon(self, days=3):
        if not self.expiry_date:
            return False
        return 0 <= self.days_until_expiry() <= days

    def total_cost(self):
        return self.quantity * self.cost_per_unit

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'name': self.name,
            'quantity': self.quantity,
            'unit': self.unit,
            'category': self.category,
            'brand': self.brand,
            'purchase_date': self.purchase_date.isoformat() if self.purchase_date else None,
            'expiry_date': self.expiry_date.isoformat() if self.expiry_date else None,
            'cost_per_unit': self.cost_per_unit,
            'total_cost': self.total_cost(),
            'barcode': self.barcode,
            'notes': self.notes,
            'date_added': self.date_added.isoformat(),
            'is_available': self.is_available,
            'is_running_low': self.is_running_low,
            'days_until_expiry': self.days_until_expiry(),
            'is_expired': self.is_expired(),
            'is_expiring_soon': self.is_expiring_soon()
        }

# Enhanced Recipe Model with Nutrition
class Recipe(db.Model):
    __tablename__ = 'recipes'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    ingredients = db.Column(db.Text)  # JSON string
    instructions = db.Column(db.Text)

    # Time and serving info
    prep_time = db.Column(db.Integer, default=0)
    cook_time = db.Column(db.Integer, default=0)
    servings = db.Column(db.Integer, default=1)
    difficulty = db.Column(db.String(20), default='Easy')
    cuisine = db.Column(db.String(50), default='International')

    # Enhanced nutrition and cost data
    nutrition_data = db.Column(db.Text)  # JSON: calories, protein, fat, carbs, etc.
    cost_estimate = db.Column(db.Float, default=0.0)
    cost_per_serving = db.Column(db.Float, default=0.0)

    # Recipe metadata
    image_url = db.Column(db.String(500))
    source_url = db.Column(db.String(500))
    tags = db.Column(db.Text)  # JSON array of tags
    dietary_info = db.Column(db.Text)  # JSON: vegetarian, vegan, gluten-free, etc.

    # Statistics
    times_cooked = db.Column(db.Integer, default=0)
    rating = db.Column(db.Float, default=0.0)
    date_added = db.Column(db.DateTime, default=datetime.utcnow)
    date_updated = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    meal_plans = db.relationship('MealPlan', backref='recipe', lazy='dynamic')

    def get_ingredients(self):
        if self.ingredients:
            return json.loads(self.ingredients)
        return []

    def set_ingredients(self, ingredients_list):
        self.ingredients = json.dumps(ingredients_list)

    def get_nutrition_data(self):
        if self.nutrition_data:
            return json.loads(self.nutrition_data)
        return {}

    def set_nutrition_data(self, nutrition_dict):
        self.nutrition_data = json.dumps(nutrition_dict)

    def get_tags(self):
        if self.tags:
            return json.loads(self.tags)
        return []

    def set_tags(self, tags_list):
        self.tags = json.dumps(tags_list)

    def get_dietary_info(self):
        if self.dietary_info:
            return json.loads(self.dietary_info)
        return {}

    def set_dietary_info(self, dietary_dict):
        self.dietary_info = json.dumps(dietary_dict)

    def total_time(self):
        return (self.prep_time or 0) + (self.cook_time or 0)

    def update_cost_per_serving(self):
        if self.cost_estimate > 0 and self.servings > 0:
            self.cost_per_serving = self.cost_estimate / self.servings

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'ingredients': self.get_ingredients(),
            'instructions': self.instructions,
            'prep_time': self.prep_time,
            'cook_time': self.cook_time,
            'total_time': self.total_time(),
            'servings': self.servings,
            'difficulty': self.difficulty,
            'cuisine': self.cuisine,
            'nutrition_data': self.get_nutrition_data(),
            'cost_estimate': self.cost_estimate,
            'cost_per_serving': self.cost_per_serving,
            'image_url': self.image_url,
            'tags': self.get_tags(),
            'dietary_info': self.get_dietary_info(),
            'times_cooked': self.times_cooked,
            'rating': self.rating,
            'date_added': self.date_added.isoformat()
        }

# Meal Planning Model
class MealPlan(db.Model):
    __tablename__ = 'meal_plans'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    recipe_id = db.Column(db.Integer, db.ForeignKey('recipes.id'), nullable=False)

    planned_date = db.Column(db.Date, nullable=False)
    meal_type = db.Column(db.String(20), default='dinner')  # breakfast, lunch, dinner, snack
    servings_planned = db.Column(db.Integer, default=1)

    # Status
    is_cooked = db.Column(db.Boolean, default=False)
    cooked_date = db.Column(db.DateTime)
    notes = db.Column(db.Text)

    # Auto-calculated fields
    date_created = db.Column(db.DateTime, default=datetime.utcnow)
    estimated_cost = db.Column(db.Float, default=0.0)

    def calculate_estimated_cost(self):
        if self.recipe and self.recipe.cost_per_serving:
            self.estimated_cost = self.recipe.cost_per_serving * self.servings_planned

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'recipe_id': self.recipe_id,
            'recipe_name': self.recipe.name if self.recipe else '',
            'planned_date': self.planned_date.isoformat(),
            'meal_type': self.meal_type,
            'servings_planned': self.servings_planned,
            'is_cooked': self.is_cooked,
            'cooked_date': self.cooked_date.isoformat() if self.cooked_date else None,
            'notes': self.notes,
            'estimated_cost': self.estimated_cost,
            'date_created': self.date_created.isoformat()
        }

# Enhanced Shopping List Model
class ShoppingListItem(db.Model):
    __tablename__ = 'shopping_list_items'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    item_name = db.Column(db.String(100), nullable=False)
    quantity = db.Column(db.Float, default=1.0)
    unit = db.Column(db.String(20), default='pieces')
    category = db.Column(db.String(50))

    # Enhanced fields
    estimated_cost = db.Column(db.Float, default=0.0)
    actual_cost = db.Column(db.Float)
    brand_preference = db.Column(db.String(100))
    notes = db.Column(db.Text)
    priority = db.Column(db.String(10), default='medium')  # low, medium, high, urgent

    # Status and tracking
    is_purchased = db.Column(db.Boolean, default=False)
    date_added = db.Column(db.DateTime, default=datetime.utcnow)
    date_purchased = db.Column(db.DateTime)
    recipe_name = db.Column(db.String(200), nullable=True)
    meal_plan_id = db.Column(db.Integer, db.ForeignKey('meal_plans.id'))

    # Auto-generated from meal plans
    auto_generated = db.Column(db.Boolean, default=False)

    def mark_purchased(self, cost=None):
        self.is_purchased = True
        self.date_purchased = datetime.utcnow()
        if cost:
            self.actual_cost = cost

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'item_name': self.item_name,
            'quantity': self.quantity,
            'unit': self.unit,
            'category': self.category,
            'estimated_cost': self.estimated_cost,
            'actual_cost': self.actual_cost,
            'brand_preference': self.brand_preference,
            'notes': self.notes,
            'priority': self.priority,
            'is_purchased': self.is_purchased,
            'date_added': self.date_added.isoformat(),
            'date_purchased': self.date_purchased.isoformat() if self.date_purchased else None,
            'recipe_name': self.recipe_name,
            'auto_generated': self.auto_generated
        }

# Notification Model for Expiry Alerts
class Notification(db.Model):
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    # Notification content
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    notification_type = db.Column(db.String(50), default='expiry')  # expiry, low_stock, meal_reminder

    # Related item references
    inventory_item_id = db.Column(db.Integer, db.ForeignKey('inventory_items.id'))
    meal_plan_id = db.Column(db.Integer, db.ForeignKey('meal_plans.id'))

    # Status
    is_read = db.Column(db.Boolean, default=False)
    is_sent = db.Column(db.Boolean, default=False)
    date_created = db.Column(db.DateTime, default=datetime.utcnow)
    date_sent = db.Column(db.DateTime)
    date_read = db.Column(db.DateTime)

    def mark_as_read(self):
        self.is_read = True
        self.date_read = datetime.utcnow()

    def mark_as_sent(self):
        self.is_sent = True
        self.date_sent = datetime.utcnow()

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'title': self.title,
            'message': self.message,
            'notification_type': self.notification_type,
            'inventory_item_id': self.inventory_item_id,
            'meal_plan_id': self.meal_plan_id,
            'is_read': self.is_read,
            'is_sent': self.is_sent,
            'date_created': self.date_created.isoformat(),
            'date_sent': self.date_sent.isoformat() if self.date_sent else None
        }

def load_sample_recipes():
    """Load sample recipes with enhanced nutrition data if none exist"""
    if Recipe.query.count() == 0:
        try:
            with open('data/sample_recipes.json', 'r') as f:
                recipes_data = json.load(f)

            for recipe_data in recipes_data:
                recipe = Recipe(
                    name=recipe_data['name'],
                    description=recipe_data['description'],
                    prep_time=recipe_data.get('prep_time', 0),
                    cook_time=recipe_data.get('cook_time', 0),
                    servings=recipe_data.get('servings', 1),
                    difficulty=recipe_data.get('difficulty', 'Easy'),
                    cuisine=recipe_data.get('cuisine', 'International'),
                    cost_estimate=recipe_data.get('cost_estimate', 0.0)
                )
                recipe.set_ingredients(recipe_data['ingredients'])
                recipe.instructions = recipe_data['instructions']

                # Add nutrition data if available
                if 'nutrition_data' in recipe_data:
                    recipe.set_nutrition_data(recipe_data['nutrition_data'])

                # Add dietary info if available
                if 'dietary_info' in recipe_data:
                    recipe.set_dietary_info(recipe_data['dietary_info'])

                # Add tags if available
                if 'tags' in recipe_data:
                    recipe.set_tags(recipe_data['tags'])

                recipe.update_cost_per_serving()
                db.session.add(recipe)

            db.session.commit()
            print(f"Loaded {len(recipes_data)} enhanced recipes with nutrition data")
        except Exception as e:
            print(f"Could not load sample recipes: {e}")

def create_sample_user():
    """Create a sample user for testing"""
    if User.query.count() == 0:
        user = User(
            email='demo@smartgrocery.com',
            username='demo_user',
            first_name='Demo',
            last_name='User'
        )
        user.set_password('demo123')
        user.set_dietary_restrictions(['vegetarian'])

        db.session.add(user)
        db.session.commit()
        print("Created demo user: demo@smartgrocery.com (password: demo123)")
        return user
    return User.query.first()
