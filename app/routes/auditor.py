"""
app/routes/auditor.py
Rutas de Auditor - Solo lectura, puede ver codigo y logs
PostgreSQL
"""

from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from functools import wraps
from app import db
from app.models.usuario import Usuario
from app.models.edificio import Edificio
from app.models.pesaje import Pesaje
from app.models.saldo import Saldo
from app.models.retribucion import Retribucion
from app.models.log_auditoria import LogAuditoria
from config import Config
import os

auditor_bp = Blueprint('auditor', __name__)


def requiere_auditor(f):
    """Decorador para verificar rol de auditor"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'usuario_id' not in session:
            return redirect(url_for('auth.login'))

        usuario = Usuario.query.get(session['usuario_id'])
        if not usuario or not usuario.es_auditor():
            flash('Acceso exclusivo para Auditor.', 'error')
            return redirect(url_for('auth.index'))

        return f(*args, **kwargs)
    return decorated_function


@auditor_bp.route('/panel')
@requiere_auditor
def panel():
    """Panel del auditor - solo lectura"""
    stats = {
        'total_usuarios': Usuario.query.count(),
        'total_edificios': Edificio.query.count(),
        'total_pesajes': Pesaje.query.count(),
        'saldo_total': db.session.query(db.func.sum(Saldo.saldo_actual)).scalar() or 0,
        'total_retribuciones': Retribucion.query.count(),
        'logs_hoy': LogAuditoria.query.filter(
            db.func.date(LogAuditoria.fecha_hora) == db.func.current_date()
        ).count()
    }
    return render_template('auditor/panel.html', stats=stats)


@auditor_bp.route('/logs')
@requiere_auditor
def ver_logs():
    """Ver logs de auditoria - SOLO LECTURA"""
    # Filtros
    accion_filtro = request.args.get('accion', '')
    fecha_desde = request.args.get('fecha_desde', '')
    fecha_hasta = request.args.get('fecha_hasta', '')

    query = LogAuditoria.query

    if accion_filtro:
        query = query.filter(LogAuditoria.accion == accion_filtro)
    if fecha_desde:
        query = query.filter(db.func.date(LogAuditoria.fecha_hora) >= fecha_desde)
    if fecha_hasta:
        query = query.filter(db.func.date(LogAuditoria.fecha_hora) <= fecha_hasta)

    logs = query.order_by(LogAuditoria.fecha_hora.desc()).limit(500).all()

    # Acciones unicas para filtro
    acciones = db.session.query(LogAuditoria.accion).distinct().all()
    acciones = [a[0] for a in acciones if a[0]]

    return render_template('auditor/logs.html',
                         logs=logs,
                         acciones=acciones,
                         accion_filtro=accion_filtro,
                         fecha_desde=fecha_desde,
                         fecha_hasta=fecha_hasta)


@auditor_bp.route('/reportes')
@requiere_auditor
def reportes():
    """Ver reportes del sistema - SOLO LECTURA"""
    # Reporte de pesajes por rango de fechas
    fecha_inicio = request.args.get('inicio', '')
    fecha_fin = request.args.get('fin', '')

    if fecha_inicio and fecha_fin:
        pesajes = Pesaje.query.filter(
            db.func.date(Pesaje.fecha_hora) >= fecha_inicio,
            db.func.date(Pesaje.fecha_hora) <= fecha_fin
        ).order_by(Pesaje.fecha_hora.desc()).all()
    else:
        pesajes = []

    return render_template('auditor/reportes.html',
                         pesajes=pesajes,
                         fecha_inicio=fecha_inicio,
                         fecha_fin=fecha_fin)


@auditor_bp.route('/ver-codigo')
@requiere_auditor
def ver_codigo():
    """Ver codigo fuente - SOLO LECTURA"""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    proyecto_dir = os.path.join(base_dir, '..', '..')

    archivos = []
    for root, dirs, files in os.walk(proyecto_dir):
        dirs[:] = [d for d in dirs if d not in ['__pycache__', 'venv', 'node_modules', '.git', 'backups', 'migrations']]

        for file in files:
            if file.endswith(('.py', '.html', '.css', '.js', '.sql', '.md')):
                ruta = os.path.join(root, file)
                ruta_relativa = os.path.relpath(ruta, proyecto_dir)
                archivos.append({
                    'ruta': ruta_relativa,
                    'tamano': os.path.getsize(ruta)
                })

    archivos = sorted(archivos, key=lambda x: x['ruta'])

    return render_template('auditor/ver_codigo.html', archivos=archivos)


@auditor_bp.route('/ver-archivo/<path:ruta>')
@requiere_auditor
def ver_archivo_auditor(ruta):
    """Ver contenido de archivo - SOLO LECTURA"""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    proyecto_dir = os.path.join(base_dir, '..', '..')
    archivo_path = os.path.join(proyecto_dir, ruta)

    # Seguridad: verificar que no salga del proyecto
    if not os.path.abspath(archivo_path).startswith(os.path.abspath(proyecto_dir)):
        flash('Acceso no autorizado.', 'error')
        return redirect(url_for('auditor.ver_codigo'))

    try:
        with open(archivo_path, 'r', encoding='utf-8') as f:
            contenido = f.read()
    except Exception as e:
        contenido = f"Error al leer archivo: {str(e)}"

    return render_template('auditor/ver_archivo.html',
                         ruta=ruta,
                         contenido=contenido)


@auditor_bp.route('/usuarios')
@requiere_auditor
def ver_usuarios():
    """Ver usuarios del sistema - SOLO LECTURA, no puede crear/editar/eliminar"""
    usuarios = Usuario.query.all()
    return render_template('auditor/usuarios.html', usuarios=usuarios)

