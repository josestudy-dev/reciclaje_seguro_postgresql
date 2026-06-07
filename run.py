"""
run.py - Punto de entrada del sistema
reciclaje_seguro.py | PostgreSQL | UNEXCA
"""

import os
from app import create_app, db
from app.models.usuario import Usuario
from app.models.edificio import Edificio
from app.models.tipo_material import TipoMaterial
from app.models.pesaje import Pesaje
from app.models.saldo import Saldo
from app.models.retribucion import Retribucion
from app.models.log_auditoria import LogAuditoria
from config import config

# Crear aplicacion con configuracion por defecto
app = create_app(os.getenv('FLASK_CONFIG') or 'default')


@app.shell_context_processor
def make_shell_context():
    """Contexto para shell de Flask"""
    return {
        'db': db,
        'Usuario': Usuario,
        'Edificio': Edificio,
        'TipoMaterial': TipoMaterial,
        'Pesaje': Pesaje,
        'Saldo': Saldo,
        'Retribucion': Retribucion,
        'LogAuditoria': LogAuditoria
    }


@app.cli.command()
def init_db():
    """Inicializar base de datos con datos de prueba"""
    from scripts.init_db import inicializar_base_datos
    inicializar_base_datos()


@app.cli.command()
def create_superuser():
    """Crear super usuario desde linea de comandos"""
    from scripts.create_superuser import crear_super_usuario
    crear_super_usuario()


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
