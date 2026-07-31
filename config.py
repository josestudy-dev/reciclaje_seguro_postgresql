"""
Configuracion del sistema - reciclaje_seguro.py
Migrado de SQLite3 a PostgreSQL
UNEXCA - Sede La Floresta | Ingenieria Informatica
"""

import os
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()


class Config:
    """Configuracion base del sistema"""

    # Flask
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'clave-por-defecto-insegura-cambiar'

    # Base de datos PostgreSQL
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or         'postgresql://{user}:{password}@{host}:{port}/{dbname}'.format(
            user=os.environ.get('DB_USER', 'postgres'),
            password=os.environ.get('DB_PASSWORD', ''),
            host=os.environ.get('DB_HOST', 'localhost'),
            port=os.environ.get('DB_PORT', '5432'),
            dbname=os.environ.get('DB_NAME', 'reciclaje_seguro')
        )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Correo
    MAIL_SERVER = os.environ.get('MAIL_SERVER')
    MAIL_PORT = int(os.environ.get('MAIL_PORT') or 587)
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'True').lower() in ['true', '1', 'yes']
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')

    # Super Usuario (mantenimiento)
    SUPERUSER_USERNAME = os.environ.get('SUPERUSER_USERNAME', 'super_admin')
    SUPERUSER_PASSWORD = os.environ.get('SUPERUSER_PASSWORD', '')
    SUPERUSER_EMAIL = os.environ.get('SUPERUSER_EMAIL', 'super@karicuao.local')

    # Configuracion del sistema
    UMBRAL_RETRIBUCION = float(os.environ.get('UMBRAL_RETRIBUCION', '100.00'))
    SESSION_TIMEOUT_MINUTES = int(os.environ.get('SESSION_TIMEOUT_MINUTES', '30'))

    # Roles del sistema
    ROL_ADMIN = 'administrador'
    ROL_ADMIN_SUPLENTE = 'administrador_suplente'
    ROL_OPERADOR = 'operador'
    ROL_OPERADOR_SUPLENTE = 'operador_suplente'
    ROL_AUDITOR = 'auditor'
    ROL_SUPERUSER = 'super_usuario'

    ROLES_VALIDOS = [
        ROL_ADMIN,
        ROL_ADMIN_SUPLENTE,
        ROL_OPERADOR,
        ROL_OPERADOR_SUPLENTE,
        ROL_AUDITOR,
        ROL_SUPERUSER
    ]


class DevelopmentConfig(Config):
    """Configuracion para desarrollo"""
    DEBUG = True
    FLASK_ENV = 'development'


class ProductionConfig(Config):
    """Configuracion para produccion"""
    DEBUG = False
    FLASK_ENV = 'production'


class TestingConfig(Config):
    """Configuracion para pruebas"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'postgresql://neondb_owner:npg_W2LCizoJqT4h@ep-icy-violet-acoo4z0c-pooler.sa-east-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require'
    WTF_CSRF_ENABLED = False


# Diccionario de configuraciones
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
