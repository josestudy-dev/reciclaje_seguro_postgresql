"""
app/routes/admin.py
Rutas de Administrador - PostgreSQL
"""

from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from functools import wraps
from datetime import datetime, timedelta
from sqlalchemy import func
from app import db
from app.models.usuario import Usuario
from app.models.edificio import Edificio, Lider
from app.models.tipo_material import TipoMaterial
from app.models.pesaje import Pesaje
from app.models.saldo import Saldo
from app.models.retribucion import Retribucion
from app.models.log_auditoria import LogAuditoria
from config import Config

admin_bp = Blueprint('admin', __name__)


def requiere_admin(f):
    """Decorador para verificar rol de administrador"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'usuario_id' not in session:
            return redirect(url_for('auth.login'))

        usuario = Usuario.query.get(session['usuario_id'])
        if not usuario or not usuario.es_admin():
            flash('Acceso exclusivo para Administradores.', 'error')
            return redirect(url_for('auth.index'))

        return f(*args, **kwargs)
    return decorated_function


@admin_bp.route('/dashboard')
@requiere_admin
def dashboard():
    """Panel de administrador"""
    stats = {
        'total_edificios': Edificio.query.count(),
        'total_usuarios': Usuario.query.count(),
        'pesajes_hoy': Pesaje.query.filter(
            func.date(Pesaje.fecha_hora) == func.current_date()
        ).count(),
        'pesajes_mes': Pesaje.query.filter(
            Pesaje.fecha_hora >= datetime.utcnow() - timedelta(days=30)
        ).count(),
        'saldo_total': db.session.query(func.sum(Saldo.saldo_actual)).scalar() or 0,
        'retribuciones_pendientes': Retribucion.query.filter_by(estado='solicitada').count(),
        'total_operadores': Usuario.query.filter(Usuario.rol.in_(['operador', 'operador_suplente'])).count()
    }
    return render_template('admin/dashboard.html', stats=stats)


# ==================== GESTIÓN DE USUARIOS ====================

@admin_bp.route('/usuarios')
@requiere_admin
def gestion_usuarios():
    """Listar y gestionar usuarios operativos"""
    usuarios = Usuario.query.all()
    return render_template('admin/gestion_usuarios.html', 
                         usuarios=usuarios,
                         roles=Config.ROLES_VALIDOS)


@admin_bp.route('/usuarios/crear', methods=['POST'])
@requiere_admin
def crear_usuario():
    """Crear usuario operativo (no superuser)"""
    nombre = request.form.get('nombre')
    correo = request.form.get('correo')
    password = request.form.get('password')
    rol = request.form.get('rol')

    if rol not in Config.ROLES_VALIDOS or rol == 'super_usuario':
        flash('Rol no válido.', 'error')
        return redirect(url_for('admin.gestion_usuarios'))

    if Usuario.query.filter_by(correo=correo).first():
        flash('Correo ya registrado.', 'error')
        return redirect(url_for('admin.gestion_usuarios'))

    nuevo = Usuario(nombre=nombre, correo=correo, rol=rol)
    nuevo.set_password(password)
    db.session.add(nuevo)
    db.session.commit()

    LogAuditoria.registrar(
        accion='ADMIN_CREAR_USUARIO',
        tabla_afectada='usuarios',
        registro_id=nuevo.id,
        valor_nuevo={'nombre': nombre, 'correo': correo, 'rol': rol},
        usuario_id=session['usuario_id'],
        request_obj=request
    )

    flash(f'Usuario {nombre} creado exitosamente.', 'success')
    return redirect(url_for('admin.gestion_usuarios'))


@admin_bp.route('/usuarios/toggle/<int:id>', methods=['POST'])
@requiere_admin
def toggle_usuario(id):
    """Activar/Desactivar usuario"""
    usuario = Usuario.query.get_or_404(id)

    if usuario.rol == 'super_usuario':
        flash('No puede desactivar al super usuario.', 'error')
        return redirect(url_for('admin.gestion_usuarios'))

    estado_anterior = usuario.estado
    usuario.estado = 'inactivo' if usuario.estado == 'activo' else 'activo'
    db.session.commit()

    LogAuditoria.registrar(
        accion='ADMIN_TOGGLE_USUARIO',
        tabla_afectada='usuarios',
        registro_id=usuario.id,
        valor_anterior={'estado': estado_anterior},
        valor_nuevo={'estado': usuario.estado},
        usuario_id=session['usuario_id'],
        request_obj=request
    )

    flash(f'Usuario {usuario.nombre} ahora está {usuario.estado}.', 'success')
    return redirect(url_for('admin.gestion_usuarios'))


# ==================== GESTIÓN DE EDIFICIOS ====================

@admin_bp.route('/edificios')
@requiere_admin
def gestion_edificios():
    """Listar edificios"""
    edificios = Edificio.query.all()
    return render_template('admin/gestion_edificios.html', edificios=edificios)


@admin_bp.route('/edificios/crear', methods=['POST'])
@requiere_admin
def crear_edificio():
    """Crear nuevo edificio con saldo inicial"""
    nombre = request.form.get('nombre')
    direccion = request.form.get('direccion', '')

    if Edificio.query.filter_by(nombre=nombre).first():
        flash('Edificio ya existe.', 'error')
        return redirect(url_for('admin.gestion_edificios'))

    edificio = Edificio(nombre=nombre, direccion=direccion)
    db.session.add(edificio)
    db.session.flush()

    saldo = Saldo(edificio_id=edificio.id, saldo_actual=0, total_acumulado=0, total_retribuido=0)
    db.session.add(saldo)
    db.session.commit()

    flash(f'Edificio {nombre} creado con saldo inicial.', 'success')
    return redirect(url_for('admin.gestion_edificios'))

@admin_bp.route('/edificios/editar/<int:id>', methods=['POST'])
@requiere_admin
def editar_edificio(id):
    """Editar datos de un edificio"""
    edificio = Edificio.query.get_or_404(id)
    
    nombre_anterior = edificio.nombre
    direccion_anterior = edificio.direccion
    estado_anterior = edificio.estado
    
    edificio.nombre = request.form.get('nombre')
    edificio.direccion = request.form.get('direccion')
    edificio.estado = request.form.get('estado', 'activo')
    
    db.session.commit()
    
    LogAuditoria.registrar(
        accion='UPDATE',
        tabla_afectada='edificios',
        registro_id=edificio.id,
        valor_anterior={'nombre': nombre_anterior, 'direccion': direccion_anterior, 'estado': estado_anterior},
        valor_nuevo={'nombre': edificio.nombre, 'direccion': edificio.direccion, 'estado': edificio.estado},
        usuario_id=session['usuario_id'],
        request_obj=request
    )
    
    flash(f'Edificio {edificio.nombre} actualizado correctamente.', 'success')
    return redirect(url_for('admin.gestion_edificios'))


@admin_bp.route('/edificios/desactivar/<int:id>', methods=['POST'])
@requiere_admin
def desactivar_edificio(id):
    """Desactivar edificio"""
    edificio = Edificio.query.get_or_404(id)
    edificio.estado = 'inactivo'
    db.session.commit()
    
    LogAuditoria.registrar(
        accion='DELETE_LOGICO',
        tabla_afectada='edificios',
        registro_id=edificio.id,
        valor_anterior={'estado': 'activo'},
        valor_nuevo={'estado': 'inactivo'},
        usuario_id=session['usuario_id'],
        request_obj=request
    )
    
    flash(f'Edificio {edificio.nombre} desactivado.', 'warning')
    return redirect(url_for('admin.gestion_edificios'))


@admin_bp.route('/edificios/activar/<int:id>', methods=['POST'])
@requiere_admin
def activar_edificio(id):
    """Reactivar edificio"""
    edificio = Edificio.query.get_or_404(id)
    edificio.estado = 'activo'
    db.session.commit()
    
    LogAuditoria.registrar(
        accion='UPDATE',
        tabla_afectada='edificios',
        registro_id=edificio.id,
        valor_anterior={'estado': 'inactivo'},
        valor_nuevo={'estado': 'activo'},
        usuario_id=session['usuario_id'],
        request_obj=request
    )
    
    flash(f'Edificio {edificio.nombre} reactivado.', 'success')
    return redirect(url_for('admin.gestion_edificios'))


@admin_bp.route('/edificios/<int:id>/lideres', methods=['POST'])
@requiere_admin
def agregar_lider(id):
    """Agregar lider a un edificio"""
    edificio = Edificio.query.get_or_404(id)
    
    lider = Lider(
        nombre=request.form.get('nombre'),
        telefono=request.form.get('telefono'),
        correo=request.form.get('correo'),
        tipo=request.form.get('tipo'),
        edificio_id=id
    )
    
    db.session.add(lider)
    db.session.commit()
    
    LogAuditoria.registrar(
        accion='INSERT',
        tabla_afectada='lideres',
        registro_id=lider.id,
        valor_nuevo={
            'nombre': lider.nombre,
            'tipo': lider.tipo,
            'edificio_id': id
        },
        usuario_id=session['usuario_id'],
        request_obj=request
    )
    
    flash(f'Lider {lider.nombre} agregado al {edificio.nombre}.', 'success')
    return redirect(url_for('admin.gestion_edificios'))


# ==================== GESTIÓN DE TIPOS DE MATERIAL ====================

@admin_bp.route('/tipos-material')
@requiere_admin
def gestion_tipos_material():
    """Listar tipos de material"""
    tipos = TipoMaterial.query.all()
    return render_template('admin/gestion_tipos_material.html', tipos=tipos)


@admin_bp.route('/tipos-material/crear', methods=['POST'])
@requiere_admin
def crear_tipo_material():
    """Crear tipo de material"""
    nombre = request.form.get('nombre')
    precio = request.form.get('precio_por_kg', type=float)

    if TipoMaterial.query.filter_by(nombre=nombre).first():
        flash('Tipo de material ya existe.', 'error')
        return redirect(url_for('admin.gestion_tipos_material'))

    tm = TipoMaterial(nombre=nombre, precio_por_kg=precio)
    db.session.add(tm)
    db.session.commit()
    flash(f'Tipo {nombre} creado (${precio}/kg).', 'success')
    return redirect(url_for('admin.gestion_tipos_material'))


@admin_bp.route('/tipos-material/editar/<int:id>', methods=['POST'])
@requiere_admin
def editar_tipo_material(id):
    """Editar precio de material"""
    tm = TipoMaterial.query.get_or_404(id)
    tm.precio_por_kg = request.form.get('precio_por_kg', type=float)
    db.session.commit()
    flash(f'Precio de {tm.nombre} actualizado.', 'success')
    return redirect(url_for('admin.gestion_tipos_material'))


# ==================== RETRIBUCIONES ====================

@admin_bp.route('/retribuciones')
@requiere_admin
def gestion_retribuciones():
    """Gestionar retribuciones comunitarias"""
    estado_filtro = request.args.get('estado', '')
    
    query = Retribucion.query
    if estado_filtro:
        query = query.filter_by(estado=estado_filtro)
    
    retribuciones = query.order_by(Retribucion.fecha_solicitud.desc()).all()
    return render_template('admin/gestion_retribuciones.html', 
                         retribuciones=retribuciones,
                         estado_filtro=estado_filtro)


@admin_bp.route('/retribuciones/aprobar/<int:id>', methods=['POST'])
@requiere_admin
def aprobar_retribucion(id):
    """Aprobar retribución"""
    ret = Retribucion.query.get_or_404(id)
    
    if ret.estado != 'solicitada':
        flash('Solo se pueden aprobar retribuciones solicitadas.', 'error')
        return redirect(url_for('admin.gestion_retribuciones'))

    saldo = Saldo.query.filter_by(edificio_id=ret.edificio_id).first()
    if not saldo or float(saldo.saldo_actual) < float(ret.monto):
        flash('Saldo insuficiente en el edificio.', 'error')
        return redirect(url_for('admin.gestion_retribuciones'))

    ret.estado = 'aprobada'
    ret.aprobada_por = session['usuario_id']
    ret.fecha_aprobacion = datetime.utcnow()
    db.session.commit()

    LogAuditoria.registrar(
        accion='RETRIBUCION_APROBADA',
        tabla_afectada='retribuciones',
        registro_id=ret.id,
        valor_nuevo={'estado': 'aprobada', 'monto': float(ret.monto)},
        usuario_id=session['usuario_id'],
        request_obj=request
    )

    flash(f'Retribución aprobada por ${ret.monto}.', 'success')
    return redirect(url_for('admin.gestion_retribuciones'))


@admin_bp.route('/retribuciones/rechazar/<int:id>', methods=['POST'])
@requiere_admin
def rechazar_retribucion(id):
    """Rechazar retribución"""
    ret = Retribucion.query.get_or_404(id)
    ret.estado = 'rechazada'
    db.session.commit()
    flash('Retribución rechazada.', 'info')
    return redirect(url_for('admin.gestion_retribuciones'))


@admin_bp.route('/retribuciones/ejecutar/<int:id>', methods=['POST'])
@requiere_admin
def ejecutar_retribucion(id):
    """Ejecutar retribución aprobada (descontar saldo)"""
    ret = Retribucion.query.get_or_404(id)
    
    if ret.estado != 'aprobada':
        flash('Debe aprobarse antes de ejecutar.', 'error')
        return redirect(url_for('admin.gestion_retribuciones'))

    saldo = Saldo.query.filter_by(edificio_id=ret.edificio_id).first()
    if saldo:
        saldo.actualizar_saldo(monto_retribucion=ret.monto)

    ret.estado = 'ejecutada'
    db.session.commit()

    LogAuditoria.registrar(
        accion='RETRIBUCION_EJECUTADA',
        tabla_afectada='retribuciones',
        registro_id=ret.id,
        valor_nuevo={'estado': 'ejecutada', 'saldo_restante': float(saldo.saldo_actual)},
        usuario_id=session['usuario_id'],
        request_obj=request
    )

    flash(f'Retribución ejecutada. Saldo actualizado.', 'success')
    return redirect(url_for('admin.gestion_retribuciones'))


# ==================== REPORTES Y PESAJES ====================

@admin_bp.route('/pesajes')
@requiere_admin
def ver_pesajes():
    """Ver todos los pesajes del sistema"""
    fecha_inicio = request.args.get('inicio', '')
    fecha_fin = request.args.get('fin', '')
    edificio_id = request.args.get('edificio_id', type=int)

    query = Pesaje.query

    if fecha_inicio:
        query = query.filter(func.date(Pesaje.fecha_hora) >= fecha_inicio)
    if fecha_fin:
        query = query.filter(func.date(Pesaje.fecha_hora) <= fecha_fin)
    if edificio_id:
        query = query.filter_by(edificio_id=edificio_id)

    pesajes = query.order_by(Pesaje.fecha_hora.desc()).limit(500).all()
    edificios = Edificio.query.all()

    return render_template('admin/pesajes.html', 
                         pesajes=pesajes, 
                         edificios=edificios,
                         fecha_inicio=fecha_inicio,
                         fecha_fin=fecha_fin)


@admin_bp.route('/reportes')
@requiere_admin
def reportes():
    """Reportes estadísticos"""
    
    # Top 5 edificios por costo
    top_edificios = db.session.query(
        Edificio.nombre,
        func.sum(Pesaje.peso_kg).label('total_kg'),
        func.sum(Pesaje.costo_calculado).label('total_bs')
    ).join(Pesaje).group_by(Edificio.id)\
     .order_by(func.sum(Pesaje.costo_calculado).desc()).limit(5).all()

    # Distribución por material
    por_material = db.session.query(
        TipoMaterial.nombre,
        func.sum(Pesaje.peso_kg).label('total_kg')
    ).join(Pesaje).group_by(TipoMaterial.id).all()

    # Totales generales
    total_pesajes = db.session.query(func.count(Pesaje.id)).scalar() or 0
    total_kg = db.session.query(func.sum(Pesaje.peso_kg)).scalar() or 0
    total_costo = db.session.query(func.sum(Pesaje.costo_calculado)).scalar() or 0

    # Últimos 5 pesajes
    ultimos_pesajes = Pesaje.query.order_by(
        Pesaje.fecha_hora.desc()).limit(5).all()

    return render_template('admin/reportes.html',
                           top_edificios=top_edificios,
                           por_material=por_material,
                           total_pesajes=total_pesajes,
                           total_kg=total_kg,
                           total_costo=total_costo,
                           ultimos_pesajes=ultimos_pesajes)