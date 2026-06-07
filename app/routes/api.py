"""
app/routes/api.py
API REST - Para futura integracion movil
PostgreSQL
"""

from flask import Blueprint, jsonify, request
from functools import wraps
from app import db
from app.models.usuario import Usuario
from app.models.edificio import Edificio
from app.models.pesaje import Pesaje
from app.models.saldo import Saldo
from app.models.tipo_material import TipoMaterial
from app.models.retribucion import Retribucion
import jwt
from datetime import datetime, timedelta
from config import Config

api_bp = Blueprint('api', __name__)


def token_requerido(f):
    """Decorador para verificar token JWT"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = request.headers.get('Authorization')

        if not token:
            return jsonify({'error': 'Token no proporcionado'}), 401

        try:
            # Quitar 'Bearer ' si esta presente
            if token.startswith('Bearer '):
                token = token[7:]

            datos = jwt.decode(token, Config.SECRET_KEY, algorithms=['HS256'])
            usuario = Usuario.query.get(datos['usuario_id'])

            if not usuario or usuario.estado != 'activo':
                return jsonify({'error': 'Usuario no valido'}), 401

            request.usuario_actual = usuario

        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token expirado'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Token invalido'}), 401

        return f(*args, **kwargs)
    return decorated_function


@api_bp.route('/login', methods=['POST'])
def api_login():
    """Login via API - retorna token JWT"""
    datos = request.get_json()
    correo = datos.get('correo')
    password = datos.get('password')

    usuario = Usuario.query.filter_by(correo=correo).first()

    if not usuario or not usuario.check_password(password):
        return jsonify({'error': 'Credenciales incorrectas'}), 401

    if usuario.estado != 'activo':
        return jsonify({'error': 'Cuenta inactiva'}), 401

    # Generar token JWT
    token = jwt.encode(
        {
            'usuario_id': usuario.id,
            'rol': usuario.rol,
            'exp': datetime.utcnow() + timedelta(hours=24)
        },
        Config.SECRET_KEY,
        algorithm='HS256'
    )

    return jsonify({
        'token': token,
        'usuario': {
            'id': usuario.id,
            'nombre': usuario.nombre,
            'rol': usuario.rol
        }
    })


@api_bp.route('/edificios')
@token_requerido
def api_edificios():
    """Listar edificios"""
    edificios = Edificio.query.filter_by(estado='activo').all()
    return jsonify([{
        'id': e.id,
        'nombre': e.nombre,
        'direccion': e.direccion
    } for e in edificios])


@api_bp.route('/edificios/<int:id>/saldo')
@token_requerido
def api_saldo_edificio(id):
    """Ver saldo de un edificio"""
    saldo = Saldo.query.filter_by(edificio_id=id).first()

    if not saldo:
        return jsonify({'error': 'Saldo no encontrado'}), 404

    return jsonify({
        'edificio_id': id,
        'saldo_actual': float(saldo.saldo_actual),
        'total_acumulado': float(saldo.total_acumulado),
        'total_retribuido': float(saldo.total_retribuido)
    })


@api_bp.route('/pesajes', methods=['POST'])
@token_requerido
def api_registrar_pesaje():
    """Registrar pesaje via API"""
    datos = request.get_json()

    # Validar datos
    edificio_id = datos.get('edificio_id')
    tipo_material_id = datos.get('tipo_material_id')
    peso_kg = datos.get('peso_kg')

    if not all([edificio_id, tipo_material_id, peso_kg]):
        return jsonify({'error': 'Datos incompletos'}), 400

    # Crear pesaje
    pesaje = Pesaje(
        edificio_id=edificio_id,
        tipo_material_id=tipo_material_id,
        peso_kg=peso_kg,
        operador_id=request.usuario_actual.id
    )
    pesaje.calcular_costo()

    db.session.add(pesaje)
    db.session.flush()

    # Actualizar saldo
    saldo = Saldo.query.filter_by(edificio_id=edificio_id).first()
    if saldo:
        saldo.actualizar_saldo(monto_ingreso=pesaje.costo_calculado)

    db.session.commit()

    return jsonify({
        'id': pesaje.id,
        'peso_kg': float(pesaje.peso_kg),
        'costo_calculado': float(pesaje.costo_calculado),
        'fecha_hora': pesaje.fecha_hora.isoformat()
    }), 201


@api_bp.route('/reportes/pesajes')
@token_requerido
def api_reporte_pesajes():
    """Reporte de pesajes por rango de fechas"""
    fecha_inicio = request.args.get('inicio')
    fecha_fin = request.args.get('fin')

    query = Pesaje.query

    if fecha_inicio:
        query = query.filter(db.func.date(Pesaje.fecha_hora) >= fecha_inicio)
    if fecha_fin:
        query = query.filter(db.func.date(Pesaje.fecha_hora) <= fecha_fin)

    pesajes = query.order_by(Pesaje.fecha_hora.desc()).all()

    return jsonify([{
        'id': p.id,
        'edificio': p.edificio.nombre if p.edificio else None,
        'tipo_material': p.tipo_material.nombre if p.tipo_material else None,
        'peso_kg': float(p.peso_kg),
        'costo_calculado': float(p.costo_calculado),
        'fecha_hora': p.fecha_hora.isoformat()
    } for p in pesajes])
