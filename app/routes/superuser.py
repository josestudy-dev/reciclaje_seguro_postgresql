"""
app/routes/superuser.py
Rutas de Super Usuario - Mantenimiento del Sistema - PostgreSQL
"""

from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from functools import wraps
from datetime import datetime, timedelta
import subprocess
import os
from app import db
from app.models.usuario import Usuario
from app.models.edificio import Edificio
from app.models.pesaje import Pesaje
from app.models.saldo import Saldo
from app.models.retribucion import Retribucion
from app.models.log_auditoria import LogAuditoria
from config import Config

superuser_bp = Blueprint('superuser', __name__)


def requiere_superuser(f):
    """Decorador para verificar super usuario"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'usuario_id' not in session:
            return redirect(url_for('auth.login'))

        usuario = Usuario.query.get(session['usuario_id'])
        if not usuario or not usuario.es_superuser():
            flash('Acceso exclusivo para Super Usuario.', 'error')
            LogAuditoria.registrar(
                accion='ACCESO_DENEGADO_SUPERUSER',
                usuario_id=session.get('usuario_id'),
                request_obj=request
            )
            return redirect(url_for('auth.index'))

        return f(*args, **kwargs)
    return decorated_function


@superuser_bp.route('/panel')
@requiere_superuser
def panel():
    """Panel principal de super usuario"""
    stats = {
        'total_usuarios': Usuario.query.count(),
        'usuarios_activos': Usuario.query.filter_by(estado='activo').count(),
        'usuarios_bloqueados': Usuario.query.filter_by(estado='bloqueado').count(),
        'total_edificios': Edificio.query.count(),
        'pesajes_hoy': Pesaje.query.filter(
            db.func.date(Pesaje.fecha_hora) == db.func.current_date()
        ).count(),
        'saldo_total': db.session.query(db.func.sum(Saldo.saldo_actual)).scalar() or 0,
        'total_retribuciones': Retribucion.query.count(),
        'retribuciones_pendientes': Retribucion.query.filter_by(estado='solicitada').count(),
        'logs_hoy': LogAuditoria.query.filter(
            db.func.date(LogAuditoria.fecha_hora) == db.func.current_date()
        ).count(),
        'intentos_fallidos_24h': LogAuditoria.query.filter(
            LogAuditoria.accion == 'LOGIN_FALLIDO',
            LogAuditoria.fecha_hora >= datetime.utcnow() - timedelta(hours=24)
        ).count()
    }

    return render_template('superuser/panel.html', stats=stats)


@superuser_bp.route('/gestion-usuarios')
@requiere_superuser
def gestion_usuarios():
    """Gestion completa de usuarios (crear, editar, eliminar, roles)"""
    usuarios = Usuario.query.all()
    return render_template('superuser/gestion_usuarios.html', 
                         usuarios=usuarios,
                         roles=Config.ROLES_VALIDOS)


@superuser_bp.route('/usuarios/crear', methods=['POST'])
@requiere_superuser
def crear_usuario_superuser():
    """Crear usuario con cualquier rol (privilegio exclusivo)"""
    nombre = request.form.get('nombre')
    correo = request.form.get('correo')
    password = request.form.get('password')
    rol = request.form.get('rol')

    if rol not in Config.ROLES_VALIDOS:
        flash('Rol no valido.', 'error')
        return redirect(url_for('superuser.gestion_usuarios'))

    if Usuario.query.filter_by(correo=correo).first():
        flash('Correo ya registrado.', 'error')
        return redirect(url_for('superuser.gestion_usuarios'))

    nuevo = Usuario(nombre=nombre, correo=correo, rol=rol)
    nuevo.set_password(password)
    db.session.add(nuevo)
    db.session.commit()

    LogAuditoria.registrar(
        accion='SUPERUSER_CREAR_USUARIO',
        tabla_afectada='usuarios',
        registro_id=nuevo.id,
        valor_nuevo={'nombre': nombre, 'correo': correo, 'rol': rol},
        usuario_id=session['usuario_id'],
        request_obj=request
    )

    flash(f'Usuario {nombre} creado con rol {rol} por super usuario.', 'success')
    return redirect(url_for('superuser.gestion_usuarios'))


@superuser_bp.route('/usuarios/cambiar-rol/<int:id>', methods=['POST'])
@requiere_superuser
def cambiar_rol(id):
    """Cambiar rol de cualquier usuario"""
    usuario = Usuario.query.get_or_404(id)
    nuevo_rol = request.form.get('nuevo_rol')

    if nuevo_rol not in Config.ROLES_VALIDOS:
        flash('Rol no valido.', 'error')
        return redirect(url_for('superuser.gestion_usuarios'))

    rol_anterior = usuario.rol
    usuario.rol = nuevo_rol
    db.session.commit()

    LogAuditoria.registrar(
        accion='SUPERUSER_CAMBIAR_ROL',
        tabla_afectada='usuarios',
        registro_id=usuario.id,
        valor_anterior={'rol': rol_anterior},
        valor_nuevo={'rol': nuevo_rol},
        usuario_id=session['usuario_id'],
        request_obj=request
    )

    flash(f'Rol de {usuario.nombre} cambiado de {rol_anterior} a {nuevo_rol}.', 'success')
    return redirect(url_for('superuser.gestion_usuarios'))


@superuser_bp.route('/usuarios/activar-desactivar/<int:id>', methods=['POST'])
@requiere_superuser
def activar_desactivar_usuario(id):
    """Activar o desactivar usuario"""
    usuario = Usuario.query.get_or_404(id)

    # No permitir desactivar al super usuario actual
    if usuario.id == session['usuario_id'] and usuario.estado == 'activo':
        flash('No puede desactivar su propia cuenta de super usuario.', 'error')
        return redirect(url_for('superuser.gestion_usuarios'))

    estado_anterior = usuario.estado
    usuario.estado = 'inactivo' if usuario.estado == 'activo' else 'activo'
    db.session.commit()

    LogAuditoria.registrar(
        accion='SUPERUSER_ACTIVAR_DESACTIVAR',
        tabla_afectada='usuarios',
        registro_id=usuario.id,
        valor_anterior={'estado': estado_anterior},
        valor_nuevo={'estado': usuario.estado},
        usuario_id=session['usuario_id'],
        request_obj=request
    )

    flash(f'Usuario {usuario.nombre} ahora esta {usuario.estado}.', 'success')
    return redirect(url_for('superuser.gestion_usuarios'))


@superuser_bp.route('/backup-bd', methods=['GET', 'POST'])
@requiere_superuser
def backup_bd():
    """Crear respaldo de base de datos PostgreSQL"""
    mensaje = None
    backup_path = None

    if request.method == 'POST':
        try:
            # Configuracion de base de datos desde variables de entorno
            db_name = os.environ.get('DB_NAME', 'reciclaje_seguro')
            db_user = os.environ.get('DB_USER', 'postgres')
            db_password = os.environ.get('DB_PASSWORD', '')

            # Crear directorio de backups si no existe
            backup_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'backups')
            os.makedirs(backup_dir, exist_ok=True)

            # Nombre del archivo con timestamp
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_filename = f"backup_{db_name}_{timestamp}.sql"
            backup_path = os.path.join(backup_dir, backup_filename)

            # Ejecutar pg_dump
            env = os.environ.copy()
            env['PGPASSWORD'] = db_password

            comando = [
                'pg_dump',
                '-h', os.environ.get('DB_HOST', 'localhost'),
                '-p', os.environ.get('DB_PORT', '5432'),
                '-U', db_user,
                '-F', 'p',  # Formato plain SQL
                '-f', backup_path,
                db_name
            ]

            resultado = subprocess.run(comando, env=env, capture_output=True, text=True)

            if resultado.returncode == 0:
                # Verificar que el archivo se creo
                if os.path.exists(backup_path):
                    tamano = os.path.getsize(backup_path) / 1024  # KB
                    mensaje = f"Respaldo creado exitosamente: {backup_filename} ({tamano:.2f} KB)"

                    LogAuditoria.registrar(
                        accion='BACKUP_BD_EXITOSO',
                        tabla_afectada='database',
                        valor_nuevo={
                            'archivo': backup_filename,
                            'tamano_kb': tamano,
                            'ruta': backup_path
                        },
                        usuario_id=session['usuario_id'],
                        request_obj=request
                    )
                else:
                    mensaje = "Error: El archivo de respaldo no se creo"
            else:
                mensaje = f"Error en pg_dump: {resultado.stderr}"

        except Exception as e:
            mensaje = f"Error al crear respaldo: {str(e)}"

            LogAuditoria.registrar(
                accion='BACKUP_BD_FALLIDO',
                tabla_afectada='database',
                valor_nuevo={'error': str(e)},
                usuario_id=session['usuario_id'],
                request_obj=request
            )

    # Listar backups existentes
    backups = []
    backup_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'backups')
    if os.path.exists(backup_dir):
        for f in sorted(os.listdir(backup_dir), reverse=True):
            if f.startswith('backup_') and f.endswith('.sql'):
                ruta = os.path.join(backup_dir, f)
                tamano = os.path.getsize(ruta) / 1024
                fecha = datetime.fromtimestamp(os.path.getmtime(ruta))
                backups.append({
                    'nombre': f,
                    'tamano_kb': f"{tamano:.2f}",
                    'fecha': fecha.strftime('%Y-%m-%d %H:%M:%S')
                })

    return render_template('superuser/backup_bd.html', 
                         mensaje=mensaje, 
                         backups=backups)


@superuser_bp.route('/logs-auditoria')
@requiere_superuser
def logs_auditoria():
    """Ver todos los logs de auditoria del sistema"""
    # Filtros
    accion_filtro = request.args.get('accion', '')
    tabla_filtro = request.args.get('tabla', '')
    usuario_filtro = request.args.get('usuario', '')
    fecha_desde = request.args.get('fecha_desde', (datetime.utcnow() - timedelta(days=7)).strftime('%Y-%m-%d'))
    fecha_hasta = request.args.get('fecha_hasta', datetime.utcnow().strftime('%Y-%m-%d'))

    # Construir query
    query = LogAuditoria.query

    if accion_filtro:
        query = query.filter(LogAuditoria.accion == accion_filtro)
    if tabla_filtro:
        query = query.filter(LogAuditoria.tabla_afectada == tabla_filtro)
    if fecha_desde:
        query = query.filter(db.func.date(LogAuditoria.fecha_hora) >= fecha_desde)
    if fecha_hasta:
        query = query.filter(db.func.date(LogAuditoria.fecha_hora) <= fecha_hasta)

    # Ordenar por fecha descendente, limitar a 1000 registros
    logs = query.order_by(LogAuditoria.fecha_hora.desc()).limit(1000).all()

    # Estadisticas
    stats = {
        'total_logs': LogAuditoria.query.count(),
        'logs_hoy': LogAuditoria.query.filter(
            db.func.date(LogAuditoria.fecha_hora) == db.func.current_date()
        ).count(),
        'login_exitosos_hoy': LogAuditoria.query.filter(
            LogAuditoria.accion == 'LOGIN_EXITOSO',
            db.func.date(LogAuditoria.fecha_hora) == db.func.current_date()
        ).count(),
        'login_fallidos_hoy': LogAuditoria.query.filter(
            LogAuditoria.accion == 'LOGIN_FALLIDO',
            db.func.date(LogAuditoria.fecha_hora) == db.func.current_date()
        ).count()
    }

    # Acciones unicas para el filtro
    acciones = db.session.query(LogAuditoria.accion).distinct().all()
    acciones = [a[0] for a in acciones if a[0]]

    tablas = db.session.query(LogAuditoria.tabla_afectada).distinct().all()
    tablas = [t[0] for t in tablas if t[0]]

    return render_template('superuser/logs_auditoria.html',
                         logs=logs,
                         stats=stats,
                         acciones=acciones,
                         tablas=tablas,
                         accion_filtro=accion_filtro,
                         tabla_filtro=tabla_filtro,
                         fecha_desde=fecha_desde,
                         fecha_hasta=fecha_hasta)


@superuser_bp.route('/ver-codigo-fuente')
@requiere_superuser
def ver_codigo_fuente():
    """Ver codigo fuente del sistema (solo super usuario)"""
    # Listar archivos del proyecto
    base_dir = os.path.dirname(os.path.abspath(__file__))
    proyecto_dir = os.path.join(base_dir, '..', '..')

    archivos = []
    for root, dirs, files in os.walk(proyecto_dir):
        # Excluir directorios no relevantes
        dirs[:] = [d for d in dirs if d not in ['__pycache__', 'venv', 'node_modules', '.git', 'backups']]

        for file in files:
            if file.endswith(('.py', '.html', '.css', '.js', '.sql', '.md', '.txt')):
                ruta = os.path.join(root, file)
                ruta_relativa = os.path.relpath(ruta, proyecto_dir)
                archivos.append({
                    'ruta': ruta_relativa,
                    'tamano': os.path.getsize(ruta)
                })

    archivos = sorted(archivos, key=lambda x: x['ruta'])

    return render_template('superuser/ver_codigo_fuente.html', archivos=archivos)


@superuser_bp.route('/ver-archivo/<path:ruta>')
@requiere_superuser
def ver_archivo(ruta):
    """Ver contenido de un archivo de codigo fuente"""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    proyecto_dir = os.path.join(base_dir, '..', '..')
    archivo_path = os.path.join(proyecto_dir, ruta)

    # Verificar que no sea un archivo fuera del proyecto (seguridad)
    if not os.path.abspath(archivo_path).startswith(os.path.abspath(proyecto_dir)):
        flash('Acceso no autorizado.', 'error')
        return redirect(url_for('superuser.ver_codigo_fuente'))

    try:
        with open(archivo_path, 'r', encoding='utf-8') as f:
            contenido = f.read()
    except Exception as e:
        contenido = f"Error al leer archivo: {str(e)}"

    return render_template('superuser/ver_archivo.html',
                         ruta=ruta,
                         contenido=contenido)
