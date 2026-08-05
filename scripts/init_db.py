"""
scripts/init_db.py
Inicializar base de datos con datos de prueba
PostgreSQL
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import db, create_app
from app.models.usuario import Usuario
from app.models.edificio import Edificio, Lider
from app.models.tipo_material import TipoMaterial
from app.models.saldo import Saldo
from config import Config
from datetime import datetime

def inicializar_base_datos():
    """Crear tablas e insertar datos iniciales"""

    app = create_app()

    with app.app_context():
        # Crear todas las tablas
        db.create_all()

        print("Creando tipos de material...")
        tipos = [
            ('Plastico', 0.50),
            ('Papel', 0.30),
            ('Vidrio', 0.20),
            ('Metal', 1.00),
            ('Carton', 0.25),
            ('Organico', 0.10)
        ]

        for nombre, precio in tipos:
            if not TipoMaterial.query.filter_by(nombre=nombre).first():
                tm = TipoMaterial(nombre=nombre, precio_por_kg=precio)
                db.session.add(tm)

        db.session.commit()
        print(f"  {len(tipos)} tipos de material creados")

        print("Creando edificios...")
        # Crear 16 edificios
        for i in range(1, 17):
            nombre = f'Edificio {i:02d}'
            if not Edificio.query.filter_by(nombre=nombre).first():
                edificio = Edificio(
                    nombre=nombre,
                    direccion=f'Calle Principal, Edificio {i:02d}, Comunidad Karicuao'
                )
                db.session.add(edificio)
                db.session.flush()

                # Crear 2 lideres por edificio
                for j in range(1, 3):
                    lider = Lider(
                        nombre=f'Lider {j} - Edificio {i:02d}',
                        telefono=f'0414-123456{j}',
                        correo=f'lider{j}.edif{i:02d}@karicuao.local',
                        tipo=f'lider_{j}',
                        edificio_id=edificio.id
                    )
                    db.session.add(lider)

                # Crear saldo inicial
                saldo = Saldo(
                    edificio_id=edificio.id,
                    saldo_actual=0,
                    total_acumulado=0,
                    total_retribuido=0
                )
                db.session.add(saldo)

        db.session.commit()
        print(f"  16 edificios, 32 lideres y 16 saldos creados")

        print("Creando usuarios iniciales...")

        # Usuarios de Karicuao Karibe (roles operativos)
        usuarios_karicuao = [
            ('Admin Principal', 'admin@karicuao.local', 'administrador'),
            ('Admin Suplente', 'admin.suplente@karicuao.local', 'administrador_suplente'),
            ('Operador Principal', 'operador@karicuao.local', 'operador'),
            ('Operador Suplente', 'operador.suplente@karicuao.local', 'operador_suplente'),
            ('Auditor Interno', 'auditor@karicuao.local', 'auditor'),
        ]

        for nombre, correo, rol in usuarios_karicuao:
            if not Usuario.query.filter_by(correo=correo).first():
                u = Usuario(nombre=nombre, correo=correo, rol=rol)
                u.set_password('Karicuao2026!')  # Clave temporal, deben cambiarla
                db.session.add(u)

        db.session.commit()
        print(f"  {len(usuarios_karicuao)} usuarios de Karicuao creados")

        print("Base de datos inicializada exitosamente!")
        print("\nIMPORTANTE: Cambiar las contrasenas de los usuarios iniciales")
        print("Super Usuario debe crearse con: python run.py create_superuser")


if __name__ == '__main__':
    inicializar_base_datos()
