from flask import Flask
from flask_cors import CORS
from flask_login import LoginManager
from .config import Config
from .models import db, User, load_sample_recipes, create_sample_user
import os

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Initialize extensions
    CORS(app)
    db.init_app(app)

    # Initialize Flask-Login
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Register blueprints
    from .routes import main
    app.register_blueprint(main)

    # Create database tables and load sample data
    with app.app_context():
        # Create upload folder
        os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)

        # Create tables
        db.create_all()

        # Load sample data
        load_sample_recipes()
        create_sample_user()

        # Initialize Celery integration
        try:
            from .celery_config.celery_app import celery
            # Configure Celery with Flask app
            class ContextTask(celery.Task):
                def __call__(self, *args, **kwargs):
                    with app.app_context():
                        return self.run(*args, **kwargs)

            celery.Task = ContextTask
            print("Celery integration configured")
        except Exception as e:
            print(f"Celery not available: {e}")

    # Add template context processors
    @app.context_processor
    def inject_user():
        from flask_login import current_user
        return dict(current_user=current_user)

    @app.context_processor
    def inject_now():
        from datetime import datetime
        return dict(now=datetime.utcnow())

    return app
