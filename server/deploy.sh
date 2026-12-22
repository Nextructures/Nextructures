#!/usr/bin/env bash
# ==============================================================================
# Nextructures 2026 Turnkey Deployment Script (Zero Port Conflicts)
# Seamlessly integrates with existing Cassillia Nginx Docker environment
# ==============================================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "============================================================"
echo "  Deploying Nextructures 2026 Server Stack"
echo "============================================================"

# 1. Load .env file if present
if [ -f .env ]; then
    echo ">>> Loading environment configuration from .env"
    export $(grep -v '^#' .env | xargs)
fi

UPDATE_PORT="${UPDATE_PORT:-8095}"
API_PORT="${API_PORT:-${DASHBOARD_PORT:-8096}}"
SERVER_DOMAIN="${SERVER_DOMAIN:-your-domain.example.com}"
RELEASES_DIR="${RELEASES_DIR:-$SCRIPT_DIR/releases}"
DATA_DIR="${DATA_DIR:-$SCRIPT_DIR/data}"

echo ">>> Target Configuration:"
echo "    Domain:         $SERVER_DOMAIN"
echo "    Update Server:  127.0.0.1:$UPDATE_PORT (Internal Loopback)"
echo "    API/Dashboard:  127.0.0.1:$API_PORT (Internal Loopback)"
echo "    Releases Dir:   $RELEASES_DIR"
echo "    Data Dir:       $DATA_DIR"

# 2. Check if Docker and Compose are installed
if ! command -v docker >/dev/null 2>&1; then
    echo "❌ Error: Docker is not installed on this server. Please install Docker first."
    exit 1
fi

if docker compose version >/dev/null 2>&1; then
    COMPOSE_CMD="docker compose"
elif command -v docker-compose >/dev/null 2>&1; then
    COMPOSE_CMD="docker-compose"
else
    echo "❌ Error: Neither 'docker compose' nor 'docker-compose' was found."
    exit 1
fi
echo ">>> Detected Compose Engine: $COMPOSE_CMD"

# 3. Ensure Shared Docker Network exists (guarantees zero conflict with Cassillia)
echo ">>> Ensuring Docker shared networks exist..."
docker network inspect cassilia_net >/dev/null 2>&1 || docker network create cassilia_net

# 4. Create Host Storage Directories
echo ">>> Ensuring storage directories exist..."
mkdir -p "$RELEASES_DIR"
mkdir -p "$DATA_DIR/leads"
chmod 755 "$RELEASES_DIR"
chmod 755 "$DATA_DIR"

# 5. Initialize starter policy.json if not present
if [ ! -f "$DATA_DIR/policy.json" ]; then
    echo ">>> Initializing default policy (COMMUNITY_FREE)..."
    cat <<EOF > "$DATA_DIR/policy.json"
{
  "policy_mode": "COMMUNITY_FREE",
  "updated_at": $(date +%s),
  "domain": "$SERVER_DOMAIN"
}
EOF
fi

# 6. Initialize starter latest.json manifest if not present
if [ ! -f "$RELEASES_DIR/latest.json" ]; then
    echo ">>> Generating initial latest.json release manifest..."
    cat <<EOF > "$RELEASES_DIR/latest.json"
{
  "version": "2026.1.0",
  "release_date": "$(date +%Y-%m-%d)",
  "title": "Nextructures 2026 Official First Release",
  "release_notes": "- Nextructures 2026 Official First Production Release\n- Dynamic Licensing & Commercial Quote Dispatch\n- In-App Auto-Update System\n- Isolated Conflict-Free Server Deployment",
  "download_url": "https://$SERVER_DOMAIN/releases/Nextructures_2026_Setup.exe",
  "sha256": "",
  "file_size": 0,
  "mandatory": false,
  "installer_args": ["/SILENT", "/CLOSEAPPLICATIONS", "/RESTARTAPPLICATIONS"],
  "min_supported_version": "2026.1.0"
}
EOF
fi

# 7. Sync SSL Certificates to Cassillia Nginx SSL directory (if present)
CASSILLIA_SSL_DIR="$HOME/CassilliaClothing/nginx/ssl"
LETSENCRYPT_DIR="/etc/letsencrypt/live/$SERVER_DOMAIN"

if [ -d "$CASSILLIA_SSL_DIR" ] && [ -d "$LETSENCRYPT_DIR" ]; then
    echo ">>> Syncing Nextructures SSL certificates to Cassillia Nginx ($CASSILLIA_SSL_DIR)..."
    cp -L "$LETSENCRYPT_DIR/fullchain.pem" "$CASSILLIA_SSL_DIR/nextructures.crt" 2>/dev/null || sudo cp -L "$LETSENCRYPT_DIR/fullchain.pem" "$CASSILLIA_SSL_DIR/nextructures.crt"
    cp -L "$LETSENCRYPT_DIR/privkey.pem" "$CASSILLIA_SSL_DIR/nextructures.key" 2>/dev/null || sudo cp -L "$LETSENCRYPT_DIR/privkey.pem" "$CASSILLIA_SSL_DIR/nextructures.key"
    chmod 644 "$CASSILLIA_SSL_DIR/nextructures.crt" 2>/dev/null || sudo chmod 644 "$CASSILLIA_SSL_DIR/nextructures.crt"
    chmod 644 "$CASSILLIA_SSL_DIR/nextructures.key" 2>/dev/null || sudo chmod 644 "$CASSILLIA_SSL_DIR/nextructures.key"
fi

# 8. Auto-configure Cassillia Nginx reverse proxy
CASSILLIA_CONF_DIR="$HOME/CassilliaClothing/nginx/conf.d"
if [ -d "$CASSILLIA_CONF_DIR" ]; then
    echo ">>> Found Cassillia Nginx configuration directory: $CASSILLIA_CONF_DIR"
    echo ">>> Installing Nextructures virtual host configuration..."
    cp -f "$SCRIPT_DIR/cassilia_nginx_nextructures.conf" "$CASSILLIA_CONF_DIR/nextructures.conf"
    
    if docker ps --format '{{.Names}}' | grep -q "^cassilia_nginx$"; then
        echo ">>> Reloading Cassillia Nginx container dynamically..."
        docker exec cassilia_nginx nginx -s reload || true
    fi
fi

# 9. Launch Docker Compose Stack for Nextructures
echo ">>> Building & starting isolated Nextructures docker containers..."
$COMPOSE_CMD down || true
$COMPOSE_CMD build
$COMPOSE_CMD up -d --remove-orphans

# 10. Test Endpoints
echo ">>> Testing local endpoint responses..."
sleep 3

# Test Internal Website Root
if curl -s -f -I "http://127.0.0.1:$UPDATE_PORT/" | grep -q "200 OK"; then
    echo "✅ Nextructures Website is serving internally on 127.0.0.1:$UPDATE_PORT."
else
    echo "⚠️ Notice: Website test did not return 200 OK. Check logs: docker logs nextructures_update_server"
fi

# Test Internal Release Manifest
if curl -s -f -I "http://127.0.0.1:$UPDATE_PORT/latest.json" | grep -q "200 OK"; then
    echo "✅ Update Releases Server is responding on 127.0.0.1:$UPDATE_PORT."
else
    echo "⚠️ Notice: Update server test did not return 200 OK. Check logs: docker logs nextructures_update_server"
fi

# Test Internal API Server
if curl -s -f "http://127.0.0.1:$API_PORT/api/v1/health" | grep -q '"status": "healthy"'; then
    echo "✅ API & Dashboard Server is responding on 127.0.0.1:$API_PORT."
else
    echo "⚠️ Notice: API server test did not return healthy. Check logs: docker logs nextructures_api_server"
fi

# Test Public HTTPS Domain through Cassillia Nginx
echo ">>> Testing public routing through Cassillia Nginx (https://$SERVER_DOMAIN)..."
if curl -s -k -f -I "https://$SERVER_DOMAIN/" 2>/dev/null | grep -q "200 OK"; then
    echo "✅ Public HTTPS access is live at https://$SERVER_DOMAIN/ !"
elif curl -s -f -I "http://$SERVER_DOMAIN/" 2>/dev/null | grep -q "301 Moved"; then
    echo "✅ HTTP to HTTPS redirect is working properly at http://$SERVER_DOMAIN/ !"
else
    echo "ℹ️ External domain check finished. You can test in your browser: https://$SERVER_DOMAIN/"
fi

echo ""
echo "============================================================"
echo "  NEXTRUCTURES DEPLOYMENT COMPLETE (ZERO CONFLICTS)"
echo "============================================================"
echo "Nextructures runs inside Docker on the shared 'cassilia_net'."
echo "Cassillia Nginx handles ports 80 & 443 with SSL for both domains."
echo ""
echo "Live URLs:"
echo "  - Landing Website:  https://$SERVER_DOMAIN/"
echo "  - Download Center:  https://$SERVER_DOMAIN/download.html"
echo "  - Features Matrix:  https://$SERVER_DOMAIN/features.html"
echo "  - Documentation:    https://$SERVER_DOMAIN/documentation.html"
echo "  - Comparison Tekla: https://$SERVER_DOMAIN/compare/tekla-structures.html"
echo "  - Comparison CAD:   https://$SERVER_DOMAIN/compare/autocad.html"
echo "  - Web Dashboard:    https://$SERVER_DOMAIN/dashboard"
echo "  - Auto-Updates:     https://$SERVER_DOMAIN/latest.json"
echo "============================================================"
