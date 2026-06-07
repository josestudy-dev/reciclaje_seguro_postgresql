"""
app/routes/operador.py
Rutas de Operador - PostgreSQL
"""

from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from functools import wraps
from datetime import datetime
from app import db
from app.models.usuario import Usuario
from app.models.edificio import Edificio
from app.models.tipo_material import TipoMaterial
from app.models.pesaje import Pesaje
from app.models.saldo import Saldo
from app.models.log_auditoria import LogAuditoria
from config import Config

operador_bp = Blueprint('operador', __name__)


def requiere_operador(f):
    """Decorador para verificar rol de operador"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'usuario_id' not in session:
            return redirect(url_for('auth.login'))

        usuario = Usuario.query.get(session['usuario_id'])
        if not usuario or not usuario.es_operador():
            flash('Acceso no autorizado.', 'error')
            return redirect(url_for('auth.index'))

        return f(*args, **kwargs)
    return decorated_function


@operador_bp.route('/dashboard')
@requiere_operador
def dashboard():
    """Panel del operador"""
    # Estadisticas del operador actual
    pesajes_hoy = Pesaje.query.filter(
        Pesaje.operador_id == session['usuario_id'],
        db.func.date(Pesaje.fecha_hora) == db.func.current_date()
    ).count()

    total_pesajes = Pesaje.query.filter_by(operador_id=session['usuario_id']).count()

    return render_template('operador/dashboard.html', 
                         pesajes_hoy=pesajes_hoy, 
                         total_pesajes=total_pesajes)


@operador_bp.route('/registrar-pesaje', methods=['GET', 'POST'])
@requiere_operador
def registrar_pesaje():
    """Registrar nuevo pesaje"""
    if request.method == 'POST':
        edificio_id = request.form.get('edificio_id', type=int)
        tipo_material_id = request.form.get('tipo_material_id', type=int)
        peso_kg = request.form.get('peso_kg', type=float)
        observaciones = request.form.get('observaciones', '')

        # Validaciones
        edificio = Edificio.query.get(edificio_id)
        tipo_material = TipoMaterial.query.get(tipo_material_id)

        if not edificio or not tipo_material:
            flash('Edificio o tipo de material no valido.', 'error')
            return redirect(url_for('operador.registrar_pesaje'))

        # Crear pesaje
        pesaje = Pesaje(
            edificio_id=edificio_id,
            tipo_material_id=tipo_material_id,
            peso_kg=peso_kg,
            operador_id=session['usuario_id'],
            observaciones=observaciones
        )

        # Calcular costo automaticamente
        pesaje.calcular_costo()

        db.session.add(pesaje)
        db.session.flush()

        # Actualizar saldo del edificio
        saldo = Saldo.query.filter_by(edificio_id=edificio_id).first()
        if saldo:
            saldo.actualizar_saldo(monto_ingreso=pesaje.costo_calculado)

        db.session.commit()

        # Registrar en auditoria
        LogAuditoria.registrar(
            accion='INSERT',
            tabla_afectada='pesajes',
            registro_id=pesaje.id,
            valor_nuevo={
                'edificio_id': edificio_id,
                'tipo_material': tipo_material.nombre,
                'peso_kg': float(peso_kg),
                'costo_calculado': float(pesaje.costo_calculado)
            },
            usuario_id=session['usuario_id'],
            request_obj=request
        )

        flash(f'Pesaje registrado: {peso_kg}kg de {tipo_material.nombre} = ${pesaje.costo_calculado}', 'success')
        return redirect(url_for('operador.mis_pesajes'))

    # GET: Mostrar formulario
    edificios = Edificio.query.filter_by(estado='activo').all()
    tipos_material = TipoMaterial.query.filter_by(estado='activo').all()

    return render_template('operador/registrar_pesaje.html',
                         edificios=edificios,
                         tipos_material=tipos_material)


@operador_bp.route('/mis-pesajes')
@requiere_operador
def mis_pesajes():
    """Ver pesajes registrados por el operador"""
    pesajes = Pesaje.query.filter_by(operador_id=session['usuario_id'])                          .order_by(Pesaje.fecha_hora.desc()).all()
    return render_template('operador/mis_pesajes.html', pesajes=pesajes)


@operador_bp.route('/editar-pesaje/<int:id>', methods=['POST'])
@requiere_operador
def editar_pesaje(id):
    """Editar pesaje propio (dentro de 24 horas)"""
    pesaje = Pesaje.query.get_or_404(id)

    # Verificar que sea del operador actual
    if pesaje.operador_id != session['usuario_id']:
        flash('No puede editar pesajes de otros operadores.', 'error')
        return redirect(url_for('operador.mis_pesajes'))

    # Verificar que no haya pasado 24 horas
    if (datetime.utcnow() - pesaje.fecha_hora).total_seconds() > 86400:
        flash('Solo puede editar pesajes dentro de 24 horas.', 'error')
        return redirect(url_for('operador.mis_pesajes'))

    # Guardar valor anterior para auditoria
    valor_anterior = {
        'peso_kg': float(pesaje.peso_kg),
        'costo_calculado': float(pesaje.costo_calculado),
        'observaciones': pesaje.observaciones
    }

    # Actualizar
    peso_anterior = float(pesaje.peso_kg)
    peso_nuevo = request.form.get('peso_kg', type=float)

    pesaje.peso_kg = peso_nuevo
    pesaje.observaciones = request.form.get('observaciones', '')
    pesaje.justificacion_edicion = request.form.get('justificacion', '')
    pesaje.editado = True

    # Recalcular costo
    pesaje.calcular_costo()

    # Ajustar saldo del edificio
    saldo = Saldo.query.filter_by(edificio_id=pesaje.edificio_id).first()
    if saldo:
        diferencia = float(pesaje.costo_calculado) - (peso_anterior * float(pesaje.tipo_material.precio_por_kg))
        saldo.actualizar_saldo(monto_ingreso=diferencia)

    db.session.commit()

    # Registrar en auditoria
    LogAuditoria.registrar(
        accion='UPDATE',
        tabla_afectada='pesajes',
        registro_id=pesaje.id,
        valor_anterior=valor_anterior,
        valor_nuevo={
            'peso_kg': float(pesaje.peso_kg),
            'costo_calculado': float(pesaje.costo_calculado),
            'justificacion': pesaje.justificacion_edicion
        },
        usuario_id=session['usuario_id'],
        request_obj=request
    )

    flash('Pesaje actualizado correctamente.', 'success')
    return redirect(url_for('operador.mis_pesajes'))
