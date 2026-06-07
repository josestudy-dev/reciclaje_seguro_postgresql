"""
app/models/pesaje.py
Modelo de Pesajes - PostgreSQL
"""

from datetime import datetime
from app import db


class Pesaje(db.Model):
    """Modelo de registro de pesajes"""

    __tablename__ = 'pesajes'

    id = db.Column(db.Integer, primary_key=True)
    edificio_id = db.Column(db.Integer, db.ForeignKey('edificios.id'), nullable=False)
    tipo_material_id = db.Column(db.Integer, db.ForeignKey('tipos_material.id'), nullable=False)
    peso_kg = db.Column(db.Numeric(10, 2), nullable=False)
    costo_calculado = db.Column(db.Numeric(10, 2), nullable=False)
    operador_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=False)
    fecha_hora = db.Column(db.DateTime, default=datetime.utcnow)
    observaciones = db.Column(db.Text)
    editado = db.Column(db.Boolean, default=False)
    justificacion_edicion = db.Column(db.Text)
    estado = db.Column(db.String(20), default='activo')  # activo, eliminado_logico

    def calcular_costo(self):
        """Calcular costo basado en precio del material"""
        if self.tipo_material:
            self.costo_calculado = float(self.peso_kg) * float(self.tipo_material.precio_por_kg)
        return self.costo_calculado

    def __repr__(self):
        return f'<Pesaje {self.id}: {self.peso_kg}kg - ${self.costo_calculado}>'
