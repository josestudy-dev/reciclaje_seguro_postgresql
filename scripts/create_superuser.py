"""
scripts/create_superuser.py
Crear super usuario desde linea de comandos
PostgreSQL
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import db, create_app
from app.models.usuario import Usuario
from config import Config


def crear_super_usuario():
    """Crear super usuario desde linea de comandos"""

    app = create_app()

    with app.app_context():
        # Verificar si ya existe super usuario
        superuser = Usuario.query.filter_by(rol='super_usuario').first()

        if superuser:
            print(f"Super usuario ya existe: {superuser.nombre} ({superuser.correo})")
            respuesta = input("Desea recrearlo? (s/n): ").lower()
            if respuesta != 's':
                print("Operacion cancelada.")
                return

            # Eliminar super usuario existente
            db.session.delete(superuser)
            db.session.commit()
            print("Super usuario anterior eliminado.")

        # Obtener datos del super usuario desde .env o solicitar
        nombre = os.environ.get('SUPERUSER_USERNAME', 'Super Admin')
        correo = os.environ.get('SUPERUSER_EMAIL', 'super@karicuao.local')
        password = os.environ.get('SUPERUSER_PASSWORD')

        if not password:
            print("
--- Crear Super Usuario ---")
            nombre = input(f"Nombre [{nombre}]: ").strip() or nombre
            correo = input(f"Correo [{correo}]: ").strip() or correo
            password = input("Contrasena (minimo 16 caracteres): ").strip()

            if len(password) < 16:
                print("ERROR: La contrasena debe tener al menos 16 caracteres")
                return

            confirmar = input("Confirmar contrasena: ").strip()
            if password != confirmar:
                print("ERROR: Las contrasenas no coinciden")
                return

        # Crear super usuario
        superuser = Usuario(
            nombre=nombre,
            correo=correo,
            rol='super_usuario',
            estado='activo'
        )
        superuser.set_password(password)

        db.session.add(superuser)
        db.session.commit()

        print(f"
Super usuario creado exitosamente!")
        print(f"  Nombre: {nombre}")
        print(f"  Correo: {correo}")
        print(f"  Rol: super_usuario")
        print(f"
IMPORTANTE: Guarde estas credenciales de forma segura.")
        print("El super usuario es para mantenimiento del sistema por los desarrolladores.")


if __name__ == '__main__':
    crear_super_usuario()
