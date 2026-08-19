import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models.usuario import Usuario

app = create_app()

with app.app_context():
    u = Usuario.query.filter_by(correo='super@karicuao.local').first()
    if u:
        print(f"Rol actual: '{u.rol}'")
        u.rol = 'super_usuario'  # <-- con guión bajo, como espera el modelo
        db.session.commit()
        print("✅ Rol actualizado a 'super_usuario'")
    else:
        print("Usuario no encontrado")