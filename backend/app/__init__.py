from flask import Flask
from .config import Config
from .extensions import db, jwt, cors, neo4j_driver
from .routes import auth, main, chat, kg, users

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)
    jwt.init_app(app)
    cors.init_app(app)

    # JWT Error Handlers
    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        print(f"JWT Invalid Token: {error}")
        return {"msg": f"Invalid token: {error}"}, 422

    @jwt.unauthorized_loader
    def missing_token_callback(error):
        print(f"JWT Missing Token: {error}")
        return {"msg": f"Missing token: {error}"}, 401

    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        print(f"JWT Expired Token: {jwt_payload}")
        return {"msg": "Token has expired"}, 401

    neo4j_driver.init_driver(
        app.config['NEO4J_URI'], 
        app.config['NEO4J_USER'], 
        app.config['NEO4J_PASSWORD']
    )

    # Register blueprints
    app.register_blueprint(auth.bp)
    app.register_blueprint(main.bp)
    app.register_blueprint(chat.bp)
    app.register_blueprint(kg.bp)
    app.register_blueprint(users.bp)
    
    # Create DB tables
    with app.app_context():
        db.create_all()
        # Create default admin if not exists
        from .models import User
        if not User.query.filter_by(username='admin').first():
            admin = User(username='admin', role='admin')
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            print("Admin user created: admin/admin123")

    return app
