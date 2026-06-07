"""
scripts/verificacion_diaria.py
Verificacion automatica diaria del sistema
PostgreSQL
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import db, create_app
from app.models.pesaje import Pesaje
from app.models.saldo import Saldo
from app.models.edificio import Edificio
from app.models.log_auditoria import LogAuditoria
from app.models.usuario import Usuario
from datetime import datetime, timedelta
from sqlalchemy import func


def verificacion_diaria():
    """Ejecutar verificaciones diarias del sistema"""

    app = create_app()

    with app.app_context():
        print(f"=== Verificacion Diaria - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ===
")

        alertas = []

        # 1. Verificar pesajes sin costo calculado
        print("1. Verificando pesajes sin costo...")
        pesajes_sin_costo = Pesaje.query.filter(
            (Pesaje.costo_calculado == 0) | (Pesaje.costo_calculado.is_(None))
        ).count()

        if pesajes_sin_costo > 0:
            alertas.append(f"ALERTA: {pesajes_sin_costo} pesajes sin costo calculado")
            print(f"   ⚠️  {pesajes_sin_costo} pesajes sin costo")
        else:
            print(f"   ✅ Todos los pesajes tienen costo calculado")

        # 2. Verificar edificios sin saldo
        print("
2. Verificando edificios sin saldo...")
        edificios_sin_saldo = db.session.query(Edificio).outerjoin(
            Saldo, Edificio.id == Saldo.edificio_id
        ).filter(Saldo.id.is_(None)).count()

        if edificios_sin_saldo > 0:
            alertas.append(f"ALERTA: {edificios_sin_saldo} edificios sin saldo")
            print(f"   ⚠️  {edificios_sin_saldo} edificios sin saldo")
        else:
            print(f"   ✅ Todos los edificios tienen saldo")

        # 3. Verificar intentos de login fallidos (ultimas 24h)
        print("
3. Verificando intentos de login fallidos (ultimas 24h)...")
        ayer = datetime.utcnow() - timedelta(hours=24)
        intentos_fallidos = LogAuditoria.query.filter(
            LogAuditoria.accion == 'LOGIN_FALLIDO',
            LogAuditoria.fecha_hora >= ayer
        ).count()

        if intentos_fallidos > 5:
            alertas.append(f"ALERTA: {intentos_fallidos} intentos de login fallidos en 24h")
            print(f"   ⚠️  {intentos_fallidos} intentos fallidos (posible ataque)")
        else:
            print(f"   ✅ {intentos_fallidos} intentos fallidos (normal)")

        # 4. Verificar usuarios bloqueados
        print("
4. Verificando usuarios bloqueados...")
        usuarios_bloqueados = Usuario.query.filter_by(estado='bloqueado').count()

        if usuarios_bloqueados > 0:
            alertas.append(f"INFO: {usuarios_bloqueados} usuarios bloqueados")
            print(f"   ℹ️  {usuarios_bloqueados} usuarios bloqueados")
        else:
            print(f"   ✅ Ningun usuario bloqueado")

        # 5. Verificar usuarios inactivos (90+ dias sin acceso)
        print("
5. Verificando usuarios inactivos (90+ dias)...")
        hace_90_dias = datetime.utcnow() - timedelta(days=90)
        usuarios_inactivos = Usuario.query.filter(
            (Usuario.ultimo_acceso.is_(None)) |
            (Usuario.ultimo_acceso < hace_90_dias)
        ).filter(Usuario.estado == 'activo').count()

        if usuarios_inactivos > 0:
            alertas.append(f"INFO: {usuarios_inactivos} usuarios sin actividad en 90 dias")
            print(f"   ℹ️  {usuarios_inactivos} usuarios inactivos")
        else:
            print(f"   ✅ Todos los usuarios activos recientemente")

        # 6. Estadisticas generales
        print("
6. Estadisticas del sistema:")
        print(f"   - Total edificios: {Edificio.query.count()}")
        print(f"   - Total usuarios: {Usuario.query.count()}")
        print(f"   - Pesajes hoy: {Pesaje.query.filter(func.date(Pesaje.fecha_hora) == func.current_date()).count()}")
        print(f"   - Saldo total acumulado: ${db.session.query(func.sum(Saldo.saldo_actual)).scalar() or 0:.2f}")

        # Resumen
        print(f"
=== RESUMEN ===")
        if alertas:
            print(f"Alertas encontradas: {len(alertas)}")
            for alerta in alertas:
                print(f"  - {alerta}")
        else:
            print("✅ Sistema estable. Sin alertas.")

        # Registrar verificacion en auditoria
        LogAuditoria.registrar(
            accion='VERIFICACION_DIARIA',
            tabla_afectada='system',
            valor_nuevo={
                'alertas': len(alertas),
                'detalles': alertas,
                'fecha_verificacion': datetime.utcnow().isoformat()
            }
        )

        print(f"
Verificacion registrada en auditoria.")


if __name__ == '__main__':
    verificacion_diaria()
