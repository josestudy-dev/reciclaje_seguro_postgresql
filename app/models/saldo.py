"""
app/models/saldo.py
Modelo de Saldos por Edificio - PostgreSQL
"""

from datetime import datetime
from app import db


class Saldo(db.Model):
    """Modelo de saldos acumulados por edificio"""

    __tablename__ = 'saldos'

    id = db.Column(db.Integer, primary_key=True)
    edificio_id = db.Column(db.Integer, db.ForeignKey('edificios.id'), unique=True, nullable=False)
    saldo_actual = db.Column(db.Numeric(10, 2), default=0.00)
    total_acumulado = db.Column(db.Numeric(10, 2), default=0.00)
    total_retribuido = db.Column(db.Numeric(10, 2), default=0.00)
    actualizado_en = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def actualizar_saldo(self, monto_ingreso=0, monto_retribucion=0):
        """Actualizar saldo tras pesaje o retribucion"""
        self.saldo_actual = float(self.saldo_actual) + float(monto_ingreso) - float(monto_retribucion)
        if monto_ingreso > 0:
            self.total_acumulado = float(self.total_acumulado) + float(monto_ingreso)
        if monto_retribucion > 0:
            self.total_retribuido = float(self.total_retribuido) + float(monto_retribucion)
        self.actualizado_en = datetime.utcnow()
        return self.saldo_actual

    def __repr__(self):
        return f'<Saldo Edificio {self.edificio_id}: ${self.saldo_actual}>'
