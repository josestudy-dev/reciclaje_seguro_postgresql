"""
app/models/log_auditoria.py
Modelo de Logs de Auditoria - PostgreSQL
Tabla INMUTABLE: solo INSERT, nunca UPDATE ni DELETE
"""

from datetime import datetime
from app import db


class LogAuditoria(db.Model):
    """
    Modelo de logs de auditoria del sistema

    Reglas:
    - Solo se insertan registros (nunca se borran)
    - Cada accion queda registrada permanentemente
    - Quien, que, cuando, desde donde
    """

    __tablename__ = 'logs_auditoria'

    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'))
    accion = db.Column(db.String(100), nullable=False)
    # LOGIN_EXITOSO, LOGIN_FALLIDO, INSERT, UPDATE, DELETE_LOGICO, 
    # BACKUP_BD, RESTORE_BD, CONFIG_CHANGE, etc.
    tabla_afectada = db.Column(db.String(50))
    registro_id = db.Column(db.Integer)
    valor_anterior = db.Column(db.JSON)  # PostgreSQL soporta JSON nativo
    valor_nuevo = db.Column(db.JSON)
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.Text)
    fecha_hora = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<LogAuditoria {self.id}: {self.accion} - {self.fecha_hora}>'

    @staticmethod
    def registrar(accion, tabla_afectada=None, registro_id=None, 
                   valor_anterior=None, valor_nuevo=None, 
                   usuario_id=None, request_obj=None):
        """
        Metodo estatico para registrar eventos facilmente

        Uso:
            LogAuditoria.registrar(
                accion='INSERT',
                tabla_afectada='pesajes',
                registro_id=nuevo_pesaje.id,
                valor_nuevo={'peso_kg': 15.5, 'costo': 7.75},
                usuario_id=session.get('usuario_id'),
                request_obj=request
            )
        """
        log = LogAuditoria(
            usuario_id=usuario_id,
            accion=accion,
            tabla_afectada=tabla_afectada,
            registro_id=registro_id,
            valor_anterior=valor_anterior,
            valor_nuevo=valor_nuevo,
            ip_address=request_obj.remote_addr if request_obj else None,
            user_agent=request_obj.user_agent.string if request_obj else None
        )
        db.session.add(log)
        db.session.commit()
        return log
