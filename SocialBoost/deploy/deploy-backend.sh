
#!/usr/bin/env bash
set -Eeuo pipefail

# SocialBoost blue-green backend deployment
# Usage: deploy-backend.sh <ECR_IMAGE_URI>

readonly DOMAIN="api-socialboost.pntr.dev"
readonly REGION="eu-west-2"
readonly ACCOUNT_ID="858676732012"
readonly ECR_REGISTRY="${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com"
readonly CADDYFILE="/opt/socialboost/caddy/Caddyfile"
readonly CADDY_CONTAINER="socialboost-caddy"
readonly LOCK_FILE="/var/lock/socialboost-deploy.lock"

log() {
    echo "[$(date -u '+%Y-%m-%d %H:%M:%S UTC')] $*"
}

fail() {
    log "ERROR: $*"
    exit 1
}

[[ $# -eq 1 ]] || fail "Usage: $0 <ECR_IMAGE_URI>"

IMAGE_URI="$1"

[[ "$IMAGE_URI" == "${ECR_REGISTRY}/socialboost-backend:"* ]] \
    || fail "Image URI does not match the approved ECR repository."

command -v docker >/dev/null || fail "Docker is not installed."
command -v aws >/dev/null || fail "AWS CLI is not installed."
command -v curl >/dev/null || fail "curl is not installed."

[[ -f "$CADDYFILE" ]] || fail "Caddyfile not found."
docker inspect "$CADDY_CONTAINER" >/dev/null 2>&1 \
    || fail "Caddy container is not available."

exec 9>"$LOCK_FILE"
flock -n 9 || fail "Another deployment is already running."

CURRENT_UPSTREAM="$(grep -E '^[[:space:]]*reverse_proxy 127\.0\.0\.1:[0-9]+' "$CADDYFILE" | tail -n 1 || true)"

[[ -n "$CURRENT_UPSTREAM" ]] || fail "Could not identify current Caddy upstream."

CURRENT_PORT="$(echo "$CURRENT_UPSTREAM" | grep -oE '[0-9]+$')"

case "$CURRENT_PORT" in
    8000) NEW_PORT=8001 ;;
    8001) NEW_PORT=8002 ;;
    8002) NEW_PORT=8001 ;;
    *) fail "Unexpected current upstream port: $CURRENT_PORT" ;;
esac

NEW_CONTAINER="socialboost-backend-${NEW_PORT}"

log "Current backend port: $CURRENT_PORT"
log "New backend port: $NEW_PORT"
log "Image: $IMAGE_URI"

log "Authenticating with Amazon ECR..."
aws ecr get-login-password --region "$REGION" \
    | docker login --username AWS --password-stdin "$ECR_REGISTRY"

log "Pulling new backend image..."
docker pull "$IMAGE_URI"

log "Running database migrations..."
docker run --rm "$IMAGE_URI" python -m app.startup migrate

log "Starting candidate backend..."
docker rm -f "$NEW_CONTAINER" >/dev/null 2>&1 || true

docker run -d \
    --name "$NEW_CONTAINER" \
    --restart unless-stopped \
    -p "127.0.0.1:${NEW_PORT}:8000" \
    "$IMAGE_URI"

rollback() {
    log "Deployment failed. Restoring previous Caddy configuration."
    cp "${CADDYFILE}.backup" "$CADDYFILE"
    docker exec "$CADDY_CONTAINER" \
        caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile \
        || log "WARNING: Caddy reload failed during rollback."
    docker rm -f "$NEW_CONTAINER" >/dev/null 2>&1 || true
}

log "Checking candidate backend health..."

HEALTHY=0

for attempt in $(seq 1 30); do
    if curl -fsS --max-time 3 \
        "http://127.0.0.1:${NEW_PORT}/health" >/dev/null; then
        HEALTHY=1
        break
    fi
    sleep 2
done

if [[ "$HEALTHY" -ne 1 ]]; then
    docker logs --tail 60 "$NEW_CONTAINER" || true
    docker rm -f "$NEW_CONTAINER" >/dev/null 2>&1 || true
    fail "Candidate backend failed its health check."
fi

log "Candidate backend is healthy."

BACKUP_FILE="${CADDYFILE}.backup"
cp "$CADDYFILE" "$BACKUP_FILE"

TEMP_FILE="$(mktemp)"
sed -E \
    "s#reverse_proxy 127\\.0\\.0\\.1:[0-9]+#reverse_proxy 127.0.0.1:${NEW_PORT}#" \
    "$CADDYFILE" > "$TEMP_FILE"

if ! grep -q "reverse_proxy 127.0.0.1:${NEW_PORT}" "$TEMP_FILE"; then
    rm -f "$TEMP_FILE"
    fail "Could not prepare updated Caddy configuration."
fi

cp "$TEMP_FILE" "$CADDYFILE"
rm -f "$TEMP_FILE"

if ! docker exec "$CADDY_CONTAINER" \
    caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile; then
    rollback
    fail "Caddy reload failed."
fi

log "Checking HTTPS through local Caddy..."

if ! curl -fsS --max-time 15 \
    --resolve "${DOMAIN}:443:127.0.0.1" \
    "https://${DOMAIN}/health"; then
    rollback
    fail "HTTPS health check failed. Previous backend restored."
fi

log "Deployment successful."
log "Active backend: ${NEW_CONTAINER}"
log "Active port: ${NEW_PORT}"
log "Previous backend remains available on port ${CURRENT_PORT}."
log "The previous container has not been deleted."
