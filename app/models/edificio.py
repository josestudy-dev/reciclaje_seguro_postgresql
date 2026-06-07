"""
app/models/edificio.py
Modelo de Edificios - PostgreSQL
"""

from datetime import datetime
from app import db


class Edificio(db.Model):
    """Modelo de edificios de la comunidad"""

    __tablename__ = 'edificios'

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    direccion = db.Column(db.String(255))
    estado = db.Column(db.String(20), default='activo')
    creado_en = db.Column(db.DateTime, default=datetime.utcnow)

    # Relaciones
    lideres = db.relationship('Lider', backref='edificio', lazy='dynamic', cascade='all, delete-orphan')
    pesajes = db.relationship('Pesaje', backref='edificio', lazy='dynamic')
    saldo = db.relationship('Saldo', backref='edificio', uselist=False)
    retribuciones = db.relationship('Retribucion', backref='edificio', lazy='dynamic')

    def __repr__(self):
        return f'<Edificio {self.nombre}>'


class Lider(db.Model):
    """Modelo de lideres de consejo comunal por edificio"""

    __tablename__ = 'lideres'

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    telefono = db.Column(db.String(20))
    correo = db.Column(db.String(100))
    tipo = db.Column(db.String(20), nullable=False)  # lider_1, lider_2
    edificio_id = db.Column(db.Integer, db.ForeignKey('edificios.id'), nullable=False)
    creado_en = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Lider {self.nombre} ({self.tipo})>'
