"""
app/routes/auth.py
Rutas de Autenticacion - PostgreSQL
"""

from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from app import db
from app.models.usuario import Usuario
from app.models.log_auditoria import LogAuditoria
from config import Config
from datetime import datetime

auth_bp = Blueprint('auth', __name__, template_folder='../templates')


@auth_bp.route('/')
def index():
    """Pagina principal - redirige segun rol"""
    if 'usuario_id' not in session:
        return redirect(url_for('auth.login'))

    rol = session.get('rol')
    if rol == Config.ROL_SUPERUSER:
        return redirect(url_for('superuser.panel'))
    elif rol in [Config.ROL_ADMIN, Config.ROL_ADMIN_SUPLENTE]:
        return redirect(url_for('admin.dashboard'))
    elif rol in [Config.ROL_OPERADOR, Config.ROL_OPERADOR_SUPLENTE]:
        return redirect(url_for('operador.dashboard'))
    elif rol == Config.ROL_AUDITOR:
        return redirect(url_for('auditor.panel'))

    return redirect(url_for('auth.login'))


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Inicio de sesion"""
    if request.method == 'POST':
        correo = request.form.get('correo', '').strip()
        password = request.form.get('password', '')

        usuario = Usuario.query.filter_by(correo=correo).first()

        if usuario and usuario.check_password(password):
            # Verificar estado
            if usuario.estado != 'activo':
                flash('Cuenta bloqueada o inactiva. Contacte al administrador.', 'error')
                LogAuditoria.registrar(
                    accion='LOGIN_FALLIDO_BLOQUEADO',
                    usuario_id=usuario.id,
                    request_obj=request
                )
                return render_template('auth/login.html')

            # Verificar intentos fallidos
            if usuario.intentos_fallidos >= 5:
                flash('Cuenta bloqueada por intentos fallidos. Contacte al super usuario.', 'error')
                LogAuditoria.registrar(
                    accion='LOGIN_FALLIDO_BLOQUEADO',
                    usuario_id=usuario.id,
                    request_obj=request
                )
                return render_template('auth/login.html')

            # Login exitoso
            session['usuario_id'] = usuario.id
            session['nombre'] = usuario.nombre
            session['rol'] = usuario.rol
            session['ultima_actividad'] = datetime.utcnow().isoformat()

            # Resetear intentos fallidos
            usuario.intentos_fallidos = 0
            usuario.ultimo_acceso = datetime.utcnow()
            db.session.commit()

            # Registrar en auditoria
            LogAuditoria.registrar(
                accion='LOGIN_EXITOSO',
                usuario_id=usuario.id,
                request_obj=request
            )

            flash(f'Bienvenido, {usuario.nombre}!', 'success')
            return redirect(url_for('auth.index'))

        else:
            # Login fallido
            if usuario:
                usuario.intentos_fallidos += 1
                db.session.commit()

                LogAuditoria.registrar(
                    accion='LOGIN_FALLIDO',
                    usuario_id=usuario.id,
                    request_obj=request
                )
            else:
                LogAuditoria.registrar(
                    accion='LOGIN_FALLIDO_USUARIO_NO_EXISTE',
                    valor_nuevo={'correo_intentado': correo},
                    request_obj=request
                )

            flash('Credenciales incorrectas.', 'error')

    return render_template('auth/login.html')


@auth_bp.route('/logout')
def logout():
    """Cierre de sesion"""
    if 'usuario_id' in session:
        LogAuditoria.registrar(
            accion='LOGOUT',
            usuario_id=session['usuario_id'],
            request_obj=request
        )
        session.clear()

    flash('Sesion cerrada correctamente.', 'info')
    return redirect(url_for('auth.login'))


