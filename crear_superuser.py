import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models.usuario import Usuario
from werkzeug.security import generate_password_hash

app = create_app()

with app.app_context():
    existente = Usuario.query.filter_by(rol='superuser').first()
    if existente:
        print(f"Ya existe superusuario: {existente.correo}")
    else:
        nuevo = Usuario(
            nombre='Super Usuario',
            correo='super@karicuao.local',
            rol='superuser',
            estado='activo',
            password_hash=generate_password_hash('Super123!')
        )
        db.session.add(nuevo)
        db.session.commit()
        print("✅ Superusuario creado:")
        print("   Email: super@karicuao.local")
        print("   Clave: Super123!")