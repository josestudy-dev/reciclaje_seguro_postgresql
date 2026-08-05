"""
app/models/usuario.py
Modelo de Usuarios con roles - PostgreSQL
"""

from datetime import datetime
from app import db
from werkzeug.security import generate_password_hash, check_password_hash


class Usuario(db.Model):
    """Modelo de usuarios del sistema"""

    __tablename__ = 'usuarios'

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    correo = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    rol = db.Column(db.String(50), nullable=False)
    estado = db.Column(db.String(20), default='activo')  # activo, inactivo, bloqueado
    ultimo_acceso = db.Column(db.DateTime)
    intentos_fallidos = db.Column(db.Integer, default=0)
    creado_en = db.Column(db.DateTime, default=datetime.utcnow)
    actualizado_en = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relaciones
    pesajes_registrados = db.relationship('Pesaje', backref='operador', lazy='dynamic')
    retribuciones_aprobadas = db.relationship(
    'Retribucion',
    foreign_keys='Retribucion.aprobada_por',
    backref='aprobador',
    lazy='dynamic'
)
    logs = db.relationship('LogAuditoria', backref='usuario', lazy='dynamic')

    def set_password(self, password):
        """Generar hash de contrasena con bcrypt"""
        self.password_hash = generate_password_hash(password, method='pbkdf2:sha256', salt_length=16)

    def check_password(self, password):
        """Verificar contrasena"""
        return check_password_hash(self.password_hash, password)

    def es_admin(self):
        """Verificar si es administrador o suplente"""
        return self.rol in ['administrador', 'administrador_suplente']

    def es_operador(self):
        """Verificar si es operador o suplente"""
        return self.rol in ['operador', 'operador_suplente']

    def es_auditor(self):
        """Verificar si es auditor"""
        return self.rol == 'auditor'

    def es_superuser(self):
        """Verificar si es super usuario"""
        return self.rol == 'super_usuario'

    def puede_ver_codigo(self):
        """Verificar si puede ver codigo fuente"""
        return self.rol in ['auditor', 'super_usuario']

    def puede_editar(self):
        """Verificar si puede editar registros"""
        return self.rol in ['administrador', 'administrador_suplente', 'super_usuario']

    def __repr__(self):
        return f'<Usuario {self.nombre} ({self.rol})>'
