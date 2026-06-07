"""
app/models/retribucion.py
Modelo de Retribuciones - PostgreSQL
"""

from datetime import datetime
from app import db


class Retribucion(db.Model):
    """Modelo de retribuciones comunitarias"""

    __tablename__ = 'retribuciones'

    id = db.Column(db.Integer, primary_key=True)
    edificio_id = db.Column(db.Integer, db.ForeignKey('edificios.id'), nullable=False)
    monto = db.Column(db.Numeric(10, 2), nullable=False)
    tipo_servicio = db.Column(db.String(50), nullable=False)
    # parque_ecologico, limpieza_comunitaria, capacitacion, materiales
    descripcion = db.Column(db.Text)
    estado = db.Column(db.String(20), default='solicitada')
    # solicitada, aprobada, rechazada, ejecutada
    solicitada_por = db.Column(db.Integer, db.ForeignKey('usuarios.id'))
    aprobada_por = db.Column(db.Integer, db.ForeignKey('usuarios.id'))
    fecha_solicitud = db.Column(db.DateTime, default=datetime.utcnow)
    fecha_aprobacion = db.Column(db.DateTime)
    comprobante_pdf = db.Column(db.String(255))  # Ruta del archivo

    def __repr__(self):
        return f'<Retribucion {self.id}: ${self.monto} - {self.estado}>'
