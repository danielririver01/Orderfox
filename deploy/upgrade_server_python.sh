#!/usr/bin/env bash
# upgrade_server_python.sh — Opción B: alinear Python del server Oracle Cloud
# con CI/local (3.12) para que dnspython==2.9.0 instale y el deploy vuelva a pasar.
#
# Uso (desde tu máquina, una sola vez):
#   ssh -i <deploy_key> -p <port> ubuntu@<host> "bash -s" < deploy/upgrade_server_python.sh
#
# Qué hace:
#   1. Instala Python 3.12 (deadsnakes si el apt nativo no lo trae)
#   2. Respalda el venv actual y recrea /var/www/orderfox/.venv con 3.12
#   3. Reinstala dependencias + gunicorn
#   4. flask db current (verificación, NO migra)
#   5. Reinicia orderfox.service y corre health check
# El .env de producción no se toca (vive fuera de git).
set -euo pipefail

APP_DIR="/var/www/orderfox"
SERVICE="orderfox"
PY="python3.12"

log() { echo -e "\033[1;32m[upgrade-py]\033[0m $*"; }
fail() { echo -e "\033[1;31m[upgrade-py] ERROR:\033[0m $*" >&2; exit 1; }

[ -d "$APP_DIR/.git" ] || fail "No hay repo en $APP_DIR"

# ── 1. Instalar Python 3.12 ──────────────────────────────────────────────
log "Instalando $PY..."
if ! command -v "$PY" >/dev/null 2>&1; then
    if apt-cache show "python3.12-venv" >/dev/null 2>&1; then
        sudo apt install -y "$PY" "$PY-venv" "$PY-distutils"
    else
        log "No está en apt nativo; agregando PPA deadsnakes..."
        sudo apt install -y software-properties-common
        sudo add-apt-repository -y ppa:deadsnakes/ppa
        sudo apt update
        sudo apt install -y "$PY" "$PY-venv" "$PY-distutils"
    fi
fi
"$PY" --version || fail "$PY no quedó instalado"

# ── 2. Parar servicio ANTES de tocar el venv ─────────────────────────────
log "Deteniendo $SERVICE..."
sudo systemctl stop "$SERVICE" || true

# ── 3. Recrear venv ──────────────────────────────────────────────────────
cd "$APP_DIR"
STAMP=$(date +%Y%m%d_%H%M%S)
log "Respaldo del venv actual → .venv_backup_$STAMP ..."
mv .venv ".venv_backup_$STAMP"

log "Creando venv nuevo con $PY..."
sudo -u ubuntu "$PY" -m venv .venv
sudo -u ubuntu .venv/bin/pip install --upgrade pip

# ── 4. Dependencias ──────────────────────────────────────────────────────
log "Instalando dependencias (incluye dnspython==2.9.0)..."
sudo -u ubuntu .venv/bin/pip install -q -r requirements.txt || fail "pip install falló"
sudo -u ubuntu .venv/bin/pip install -q gunicorn

.venv/bin/python --version
.venv/bin/pip show dnspython | grep -E "^(Name|Version)" || fail "dnspython no instaló"

# ── 5. Verificación de BD (sin migrar) ───────────────────────────────────
log "Estado de migraciones (solo lectura):"
.venv/bin/python -m flask db current 2>/dev/null || log "flask db current falló (revisar DATABASE_URL)"

# ── 6. Levantar + health check ───────────────────────────────────────────
log "Iniciando $SERVICE..."
sudo systemctl start "$SERVICE"
sleep 5
sudo systemctl is-active --quiet "$SERVICE" || fail "$SERVICE no arrancó. Ver: journalctl -u $SERVICE -n 50"
log "Servicio activo ✓"

curl -sf -o /dev/null http://127.0.0.1:5000/health && log "health check OK ✓" \
    || fail "health check falló. Ver: journalctl -u $SERVICE -n 50"

log "LISTO. Python del server alineado con CI. El próximo push a main desplegará normal."
log "Si todo queda bien en 24-48h, borra el respaldo: rm -rf $APP_DIR/.venv_backup_$STAMP"
