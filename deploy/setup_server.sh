#!/bin/bash
# One-time setup on a fresh Ubuntu 24.04 server. Run as root from /opt/clickbait after the bundle is copied:
#     bash /opt/clickbait/deploy/setup_server.sh
# Serves the site over HTTPS at https://<ip-with-dashes>.sslip.io (or $DOMAIN if set).
set -euo pipefail
cd /opt/clickbait
IP=$(curl -4 -s https://api.ipify.org || hostname -I | awk '{print $1}')
DOMAIN=${DOMAIN:-${IP//./-}.sslip.io}

# 1 GB swap as a safety margin on 1 GB-RAM plans
if ! swapon --show | grep -q /swapfile; then
  fallocate -l 1G /swapfile && chmod 600 /swapfile && mkswap /swapfile >/dev/null && swapon /swapfile
  grep -q /swapfile /etc/fstab || echo "/swapfile none swap sw 0 0" >> /etc/fstab
fi

apt-get update -q
DEBIAN_FRONTEND=noninteractive apt-get install -y -q python3-venv caddy ufw

id clickbait >/dev/null 2>&1 || useradd --system --home /opt/clickbait --shell /usr/sbin/nologin clickbait
python3 -m venv venv
venv/bin/pip install -q -r deploy/requirements.txt
mkdir -p backups
chown -R clickbait:clickbait /opt/clickbait

if [ ! -f /etc/clickbait.env ]; then
  echo "ADMIN_TOKEN=$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')" > /etc/clickbait.env
  echo "LABEL_DB=/opt/clickbait/labeling_site/labels.sqlite3" >> /etc/clickbait.env
  chmod 600 /etc/clickbait.env
fi
cp deploy/clickbait.service /etc/systemd/system/clickbait.service
systemctl daemon-reload
systemctl enable --now clickbait
systemctl restart clickbait

cat > /etc/caddy/Caddyfile <<CADDY
$DOMAIN {
    encode gzip
    reverse_proxy 127.0.0.1:8000
}
CADDY
systemctl reload caddy || systemctl restart caddy

ufw allow OpenSSH >/dev/null; ufw allow 80/tcp >/dev/null; ufw allow 443/tcp >/dev/null; ufw --force enable >/dev/null

echo "0 * * * * clickbait /opt/clickbait/venv/bin/python /opt/clickbait/deploy/backup.py" > /etc/cron.d/clickbait-backup

source /etc/clickbait.env
echo
echo "Site:  https://$DOMAIN/"
echo "Admin: https://$DOMAIN/admin?token=$ADMIN_TOKEN"
