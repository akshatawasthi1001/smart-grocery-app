from flask import Blueprint, render_template, request, jsonify, redirect, url_for, send_file, flash, session
from flask_login import login_required, current_user, login_user, logout_user
from .models import db, User, InventoryItem, Recipe, ShoppingListItem, MealPlan, Notification
from .nutrition_api import nutrition_api, cost_estimator
from datetime import datetime, date, timedelta
import json
import csv
import tempfile
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
import io

main = Blueprint('main', __name__)

# Authentication routes
@main.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        if request.is_json:
            data = request.get_json()
            email = data.get('email')
            password = data.get('password')
        else:
            email = request.form['email']
            password = request.form['password']

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            login_user(user, remember=True)
            user.last_seen = datetime.utcnow()
            db.session.commit()

            if request.is_json:
                return jsonify({'success': True, 'user': user.to_dict()})
            return redirect(url_for('main.index'))
        else:
            if request.is_json:
                return jsonify({'error': 'Invalid email or password'}), 401
            flash('Invalid email or password', 'error')
            return render_template('login.html')

    return render_template('login.html')

@main.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('main.index'))

# Main page routes
@main.route('/')
def index():
    if current_user.is_authenticated:
        # Get some dashboard stats
        recent_notifications = Notification.query.filter(
            Notification.user_id == current_user.id,
            Notification.is_read == False
        ).order_by(Notification.date_created.desc()).limit(5).all()

        upcoming_meals = MealPlan.query.filter(
            MealPlan.user_id == current_user.id,
            MealPlan.planned_date >= date.today(),
            MealPlan.planned_date <= date.today() + timedelta(days=7)
        ).order_by(MealPlan.planned_date).limit(5).all()

        expiring_items = InventoryItem.query.filter(
            InventoryItem.user_id == current_user.id,
            InventoryItem.expiry_date <= datetime.utcnow() + timedelta(days=3),
            InventoryItem.expiry_date >= datetime.utcnow(),
            InventoryItem.is_available == True
        ).count()

        return render_template('index.html', 
                             notifications=recent_notifications,
                             upcoming_meals=upcoming_meals,
                             expiring_count=expiring_items)

    return render_template('index.html')

@main.route('/inventory')
@login_required
def inventory():
    items = InventoryItem.query.filter_by(user_id=current_user.id).all()
    categories = db.session.query(InventoryItem.category).filter_by(user_id=current_user.id).distinct().all()
    category_list = [cat[0] for cat in categories if cat[0]] + [
        'Vegetables', 'Fruits', 'Dairy', 'Meat', 'Grains', 'Spices', 'Beverages', 'Other'
    ]
    now = datetime.utcnow()
    return render_template('inventory.html', 
                         items=items, 
                         categories=list(set(category_list)),
                         now=now)

@main.route('/recipes')
@login_required
def recipes():
    from .recipe_engine import RecipeRecommendationEngine
    min_match = request.args.get('min_match', 30, type=int)
    recommendations = RecipeRecommendationEngine.get_recipe_recommendations_for_user(current_user.id, min_match)
    all_recipes = Recipe.query.all()
    now = datetime.utcnow()
    return render_template('recipes.html', 
                         recommendations=recommendations, 
                         all_recipes=all_recipes,
                         min_match=min_match,
                         now=now)

@main.route('/shopping')
@login_required
def shopping():
    items = ShoppingListItem.query.filter_by(user_id=current_user.id).all()
    pending = [item for item in items if not item.is_purchased]
    purchased = [item for item in items if item.is_purchased]
    now = datetime.utcnow()
    return render_template('shopping.html', 
                         items=items, 
                         pending=pending, 
                         purchased=purchased,
                         now=now)

@main.route('/meal-plan')
@login_required
def meal_plan():
    # Get current week's meal plans
    today = date.today()
    start_of_week = today - timedelta(days=today.weekday())
    end_of_week = start_of_week + timedelta(days=6)

    meal_plans = MealPlan.query.filter(
        MealPlan.user_id == current_user.id,
        MealPlan.planned_date >= start_of_week,
        MealPlan.planned_date <= end_of_week
    ).all()

    recipes = Recipe.query.all()

    # Calculate weekly stats
    weekly_cost = sum(mp.estimated_cost for mp in meal_plans if mp.estimated_cost)
    weekly_meals = len(meal_plans)

    return render_template('meal_plan.html', 
                         meal_plans=meal_plans,
                         recipes=recipes,
                         start_of_week=start_of_week,
                         end_of_week=end_of_week,
                         weekly_cost=weekly_cost,
                         weekly_meals=weekly_meals)

@main.route('/nutrition')
@login_required
def nutrition():
    # Get nutrition data for current week
    today = date.today()
    week_start = today - timedelta(days=7)

    meal_plans = MealPlan.query.filter(
        MealPlan.user_id == current_user.id,
        MealPlan.planned_date >= week_start,
        MealPlan.planned_date <= today
    ).all()

    # Calculate weekly nutrition totals
    total_nutrition = {
        'calories': 0,
        'protein': 0,
        'fat': 0,
        'carbs': 0,
        'fiber': 0,
        'cost': 0
    }

    daily_nutrition = {}

    for meal_plan in meal_plans:
        day = meal_plan.planned_date.isoformat()
        if day not in daily_nutrition:
            daily_nutrition[day] = {'calories': 0, 'protein': 0, 'fat': 0, 'carbs': 0, 'cost': 0}

        if meal_plan.recipe and meal_plan.recipe.get_nutrition_data():
            nutrition = meal_plan.recipe.get_nutrition_data()
            servings = meal_plan.servings_planned

            for nutrient in ['calories', 'protein', 'fat', 'carbs']:
                value = nutrition.get(nutrient, 0) * servings
                total_nutrition[nutrient] += value
                daily_nutrition[day][nutrient] += value

        if meal_plan.estimated_cost:
            total_nutrition['cost'] += meal_plan.estimated_cost
            daily_nutrition[day]['cost'] += meal_plan.estimated_cost

    return render_template('nutrition.html', 
                         total_nutrition=total_nutrition,
                         daily_nutrition=daily_nutrition,
                         meal_plans=meal_plans,
                         week_start=week_start,
                         today=today)

# API routes for inventory
@main.route('/api/inventory', methods=['GET'])
@login_required
def get_inventory():
    items = InventoryItem.query.filter_by(user_id=current_user.id).all()
    return jsonify([item.to_dict() for item in items])

@main.route('/api/inventory', methods=['POST'])
@login_required
def add_inventory_item():
    try:
        data = request.get_json()
        item = InventoryItem(
            user_id=current_user.id,
            name=data['name'],
            quantity=float(data.get('quantity', 1.0)),
            unit=data.get('unit', 'pieces'),
            category=data.get('category', 'Other'),
            brand=data.get('brand', ''),
            cost_per_unit=float(data.get('cost_per_unit', 0.0)),
            min_quantity=float(data.get('min_quantity', 1.0)),
            notes=data.get('notes', ''),
            expiry_date=datetime.fromisoformat(data['expiry_date']) if data.get('expiry_date') else None
        )
        db.session.add(item)
        db.session.commit()
        return jsonify(item.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

@main.route('/api/inventory/<int:item_id>', methods=['PUT'])
@login_required
def update_inventory_item(item_id):
    try:
        item = InventoryItem.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
        data = request.get_json()

        if 'name' in data: item.name = data['name']
        if 'quantity' in data: item.quantity = float(data['quantity'])
        if 'unit' in data: item.unit = data['unit']
        if 'category' in data: item.category = data['category']
        if 'brand' in data: item.brand = data['brand']
        if 'cost_per_unit' in data: item.cost_per_unit = float(data['cost_per_unit'])
        if 'min_quantity' in data: item.min_quantity = float(data['min_quantity'])
        if 'notes' in data: item.notes = data['notes']
        if 'expiry_date' in data:
            item.expiry_date = datetime.fromisoformat(data['expiry_date']) if data['expiry_date'] else None
        if 'is_available' in data: item.is_available = bool(data['is_available'])

        item.date_updated = datetime.utcnow()
        db.session.commit()
        return jsonify(item.to_dict())
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

@main.route('/api/inventory/<int:item_id>', methods=['DELETE'])
@login_required
def delete_inventory_item(item_id):
    try:
        item = InventoryItem.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
        db.session.delete(item)
        db.session.commit()
        return jsonify({'message': 'Item deleted successfully'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

# API routes for meal planning
@main.route('/api/meal-plans', methods=['GET'])
@login_required
def get_meal_plans():
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    query = MealPlan.query.filter_by(user_id=current_user.id)

    if start_date:
        query = query.filter(MealPlan.planned_date >= datetime.fromisoformat(start_date).date())
    if end_date:
        query = query.filter(MealPlan.planned_date <= datetime.fromisoformat(end_date).date())

    meal_plans = query.all()
    return jsonify([mp.to_dict() for mp in meal_plans])

@main.route('/api/meal-plans', methods=['POST'])
@login_required
def add_meal_plan():
    try:
        data = request.get_json()
        meal_plan = MealPlan(
            user_id=current_user.id,
            recipe_id=data['recipe_id'],
            planned_date=datetime.fromisoformat(data['planned_date']).date(),
            meal_type=data.get('meal_type', 'dinner'),
            servings_planned=int(data.get('servings_planned', 1)),
            notes=data.get('notes', '')
        )

        # Calculate estimated cost
        meal_plan.calculate_estimated_cost()

        db.session.add(meal_plan)
        db.session.commit()
        return jsonify(meal_plan.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

@main.route('/api/meal-plans/<int:meal_plan_id>', methods=['PUT'])
@login_required
def update_meal_plan(meal_plan_id):
    try:
        meal_plan = MealPlan.query.filter_by(id=meal_plan_id, user_id=current_user.id).first_or_404()
        data = request.get_json()

        if 'recipe_id' in data: meal_plan.recipe_id = data['recipe_id']
        if 'planned_date' in data: meal_plan.planned_date = datetime.fromisoformat(data['planned_date']).date()
        if 'meal_type' in data: meal_plan.meal_type = data['meal_type']
        if 'servings_planned' in data: meal_plan.servings_planned = int(data['servings_planned'])
        if 'notes' in data: meal_plan.notes = data['notes']
        if 'is_cooked' in data: 
            meal_plan.is_cooked = bool(data['is_cooked'])
            if meal_plan.is_cooked:
                meal_plan.cooked_date = datetime.utcnow()

        meal_plan.calculate_estimated_cost()
        db.session.commit()
        return jsonify(meal_plan.to_dict())
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

@main.route('/api/meal-plans/<int:meal_plan_id>', methods=['DELETE'])
@login_required
def delete_meal_plan(meal_plan_id):
    try:
        meal_plan = MealPlan.query.filter_by(id=meal_plan_id, user_id=current_user.id).first_or_404()
        db.session.delete(meal_plan)
        db.session.commit()
        return jsonify({'message': 'Meal plan deleted successfully'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

# API routes for shopping list (enhanced)
@main.route('/api/shopping-list', methods=['GET'])
@login_required
def get_shopping_list():
    items = ShoppingListItem.query.filter_by(user_id=current_user.id).all()
    return jsonify([item.to_dict() for item in items])

@main.route('/api/shopping-list', methods=['POST'])
@login_required
def add_shopping_item():
    try:
        data = request.get_json()
        item = ShoppingListItem(
            user_id=current_user.id,
            item_name=data['item_name'],
            quantity=float(data.get('quantity', 1.0)),
            unit=data.get('unit', 'pieces'),
            category=data.get('category', 'Other'),
            estimated_cost=float(data.get('estimated_cost', 0.0)),
            brand_preference=data.get('brand_preference', ''),
            notes=data.get('notes', ''),
            priority=data.get('priority', 'medium'),
            recipe_name=data.get('recipe_name')
        )
        db.session.add(item)
        db.session.commit()
        return jsonify(item.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

@main.route('/api/shopping-list/<int:item_id>/toggle', methods=['PUT'])
@login_required
def toggle_shopping_item(item_id):
    try:
        item = ShoppingListItem.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
        item.is_purchased = not item.is_purchased
        if item.is_purchased:
            item.date_purchased = datetime.utcnow()
        else:
            item.date_purchased = None
        db.session.commit()
        return jsonify(item.to_dict())
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

@main.route('/api/shopping-list/<int:item_id>', methods=['DELETE'])
@login_required
def delete_shopping_item(item_id):
    try:
        item = ShoppingListItem.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
        db.session.delete(item)
        db.session.commit()
        return jsonify({'message': 'Item deleted successfully'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

@main.route('/api/shopping-list/from-meal-plan/<int:meal_plan_id>', methods=['POST'])
@login_required
def add_meal_plan_to_shopping_list(meal_plan_id):
    try:
        meal_plan = MealPlan.query.filter_by(id=meal_plan_id, user_id=current_user.id).first_or_404()

        if not meal_plan.recipe:
            return jsonify({'error': 'Recipe not found'}), 404

        from .recipe_engine import RecipeRecommendationEngine
        available_ingredients = RecipeRecommendationEngine.get_available_ingredients_for_user(current_user.id)
        match_info = RecipeRecommendationEngine.calculate_recipe_match(meal_plan.recipe, available_ingredients)

        added_items = []
        for ingredient in match_info['missing_ingredients']:
            # Check if item already exists in shopping list
            existing = ShoppingListItem.query.filter(
                ShoppingListItem.user_id == current_user.id,
                ShoppingListItem.item_name.ilike(f'%{ingredient}%'),
                ShoppingListItem.is_purchased == False
            ).first()

            if not existing:
                # Estimate cost for this ingredient
                estimated_cost = cost_estimator.estimate_ingredient_cost(ingredient)

                item = ShoppingListItem(
                    user_id=current_user.id,
                    item_name=ingredient,
                    quantity=1.0,
                    unit='pieces',
                    category='Recipe Ingredient',
                    estimated_cost=estimated_cost,
                    recipe_name=meal_plan.recipe.name,
                    meal_plan_id=meal_plan.id,
                    auto_generated=True
                )
                db.session.add(item)
                added_items.append(ingredient)

        db.session.commit()
        return jsonify({
            'message': f'Added {len(added_items)} items to shopping list',
            'added_items': added_items
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

# API routes for notifications
@main.route('/api/notifications', methods=['GET'])
@login_required
def get_notifications():
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.date_created.desc()).limit(20).all()
    return jsonify([n.to_dict() for n in notifications])

@main.route('/api/notifications/<int:notification_id>/mark-read', methods=['PUT'])
@login_required
def mark_notification_read(notification_id):
    try:
        notification = Notification.query.filter_by(id=notification_id, user_id=current_user.id).first_or_404()
        notification.mark_as_read()
        db.session.commit()
        return jsonify(notification.to_dict())
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400

# API routes for recipes with nutrition
@main.route('/api/recipes', methods=['GET'])
def get_recipes():
    recipes = Recipe.query.all()
    return jsonify([recipe.to_dict() for recipe in recipes])

@main.route('/api/recipes/<int:recipe_id>/nutrition', methods=['GET'])
def get_recipe_nutrition(recipe_id):
    recipe = Recipe.query.get_or_404(recipe_id)

    # Calculate nutrition if not already stored
    if not recipe.get_nutrition_data():
        nutrition_data = nutrition_api.calculate_recipe_nutrition(recipe)
        recipe.set_nutrition_data(nutrition_data.get('per_serving', {}))
        db.session.commit()

    return jsonify({
        'recipe_id': recipe.id,
        'nutrition': recipe.get_nutrition_data(),
        'cost_estimate': recipe.cost_estimate,
        'cost_per_serving': recipe.cost_per_serving
    })

# Export routes
@main.route('/api/shopping-list/export/pdf')
@login_required
def export_shopping_list_pdf():
    try:
        items = ShoppingListItem.query.filter(
            ShoppingListItem.user_id == current_user.id,
            ShoppingListItem.is_purchased == False
        ).all()

        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
        c = canvas.Canvas(temp_file.name, pagesize=letter)
        width, height = letter

        c.setFont("Helvetica-Bold", 20)
        c.drawString(50, height - 50, "Smart Grocery Shopping List")

        c.setFont("Helvetica", 12)
        c.drawString(50, height - 80, f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        c.drawString(50, height - 100, f"Total Items: {len(items)}")

        total_cost = sum(item.estimated_cost for item in items if item.estimated_cost)
        if total_cost > 0:
            c.drawString(50, height - 120, f"Estimated Total: ${total_cost:.2f}")

        y_position = height - 160
        c.setFont("Helvetica", 11)

        # Group by category
        categories = {}
        for item in items:
            cat = item.category or 'Other'
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(item)

        for category, cat_items in categories.items():
            if y_position < 100:
                c.showPage()
                y_position = height - 50

            c.setFont("Helvetica-Bold", 12)
            c.drawString(50, y_position, f"{category}:")
            y_position -= 25

            c.setFont("Helvetica", 11)
            for item in cat_items:
                if y_position < 50:
                    c.showPage()
                    y_position = height - 50

                text = f"☐ {item.item_name} - {item.quantity} {item.unit}"
                if item.estimated_cost > 0:
                    text += f" (${item.estimated_cost:.2f})"
                if item.priority == 'high':
                    text += " ⭐"

                c.drawString(70, y_position, text)
                y_position -= 20

            y_position -= 10

        c.save()
        temp_file.close()

        return send_file(temp_file.name, as_attachment=True, download_name='shopping_list.pdf')
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Dashboard API
@main.route('/api/dashboard')
@login_required
def dashboard_data():
    today = date.today()
    week_ago = today - timedelta(days=7)

    # Get stats
    total_items = InventoryItem.query.filter_by(user_id=current_user.id, is_available=True).count()
    expiring_soon = InventoryItem.query.filter(
        InventoryItem.user_id == current_user.id,
        InventoryItem.expiry_date <= datetime.utcnow() + timedelta(days=3),
        InventoryItem.expiry_date >= datetime.utcnow(),
        InventoryItem.is_available == True
    ).count()

    meals_this_week = MealPlan.query.filter(
        MealPlan.user_id == current_user.id,
        MealPlan.planned_date >= week_ago,
        MealPlan.planned_date <= today
    ).count()

    weekly_cost = db.session.query(db.func.sum(MealPlan.estimated_cost)).filter(
        MealPlan.user_id == current_user.id,
        MealPlan.planned_date >= week_ago,
        MealPlan.planned_date <= today
    ).scalar() or 0

    return jsonify({
        'total_inventory_items': total_items,
        'expiring_soon': expiring_soon,
        'meals_this_week': meals_this_week,
        'weekly_cost': float(weekly_cost),
        'unread_notifications': Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    })
