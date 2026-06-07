"""
app/models/tipo_material.py
Modelo de Tipos de Material - PostgreSQL
"""

from datetime import datetime
from app import db


class TipoMaterial(db.Model):
    """Modelo de tipos de material reciclable"""

    __tablename__ = 'tipos_material'

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(50), nullable=False)
    precio_por_kg = db.Column(db.Numeric(10, 2), nullable=False)
    estado = db.Column(db.String(20), default='activo')
    creado_en = db.Column(db.DateTime, default=datetime.utcnow)

    # Relaciones
    pesajes = db.relationship('Pesaje', backref='tipo_material', lazy='dynamic')

    def __repr__(self):
        return f'<TipoMaterial {self.nombre} (${self.precio_por_kg}/kg)>'
