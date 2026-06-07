"""
app/__init__.py - Inicializacion de la aplicacion Flask
reciclaje_seguro.py | PostgreSQL
"""

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from config import config

# Inicializar extensiones
db = SQLAlchemy()
migrate = Migrate()


def create_app(config_name='default'):
    """Factory pattern para crear la aplicacion"""

    app = Flask(__name__, 
                template_folder='templates',
                static_folder='static')

    # Cargar configuracion
    app.config.from_object(config[config_name])

    # Inicializar extensiones
    db.init_app(app)
    migrate.init_app(app, db)

    # Registrar blueprints (rutas)
    from app.routes.auth import auth_bp
    from app.routes.admin import admin_bp
    from app.routes.operador import operador_bp
    from app.routes.superuser import superuser_bp
    from app.routes.auditor import auditor_bp
    from app.routes.api import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(operador_bp, url_prefix='/operador')
    app.register_blueprint(superuser_bp, url_prefix='/superusuario')
    app.register_blueprint(auditor_bp, url_prefix='/auditor')
    app.register_blueprint(api_bp, url_prefix='/api')

    # Crear tablas si no existen (solo en desarrollo)
    with app.app_context():
        db.create_all()

    return app
