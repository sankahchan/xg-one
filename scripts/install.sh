#!/usr/bin/env bash
set -euo pipefail

REPO_URL="${XG_ONE_REPO_URL:-https://github.com/sankahchan/xg-one.git}"
BRANCH="${XG_ONE_BRANCH:-main}"
INSTALL_DIR="${XG_ONE_INSTALL_DIR:-/opt/xg-one}"
START_NODE_STACK="${XG_ONE_START_NODE_STACK:-false}"
INSTALL_ENV_FILE="${XG_ONE_ENV_FILE:-${INSTALL_DIR}/.install.env}"
INSTALL_ADMIN_USERNAME=""
INSTALL_ADMIN_PASSWORD=""

if [[ "${EUID}" -eq 0 ]]; then
  SUDO=""
else
  SUDO="sudo"
fi

log() {
  printf '[xg-one-install] %s\n' "$1"
}

random_alnum() {
  local length="${1:-16}"
  local alphabet='abcdefghijklmnopqrstuvwxyz0123456789'
  local max="${#alphabet}"
  local output=""
  while ((${#output} < length)); do
    local byte
    byte="$(od -An -N1 -tu1 /dev/urandom)"
    byte="${byte//[[:space:]]/}"
    if [[ -z "${byte}" ]]; then
      continue
    fi
    if ((byte < 252)); then
      output+="${alphabet:byte % max:1}"
    fi
  done
  printf '%s' "${output}"
}

read_env_value() {
  local key="$1"
  local file="$2"
  if [[ -n "${SUDO}" ]]; then
    ${SUDO} sh -c "grep -E '^${key}=' '${file}' 2>/dev/null | tail -n 1 | cut -d= -f2-" || true
    return
  fi
  grep -E "^${key}=" "${file}" 2>/dev/null | tail -n 1 | cut -d= -f2- || true
}

run_docker() {
  if docker info >/dev/null 2>&1; then
    docker "$@"
    return
  fi
  ${SUDO} docker "$@"
}

install_docker_if_missing() {
  if command -v docker >/dev/null 2>&1; then
    log "docker already installed"
    return
  fi

  if ! command -v apt-get >/dev/null 2>&1; then
    log "unsupported OS: automatic Docker install currently supports apt-based Linux only"
    exit 1
  fi

  log "installing Docker engine + compose plugin"
  ${SUDO} apt-get update
  ${SUDO} apt-get install -y ca-certificates curl gnupg lsb-release
  ${SUDO} install -m 0755 -d /etc/apt/keyrings

  . /etc/os-release
  curl -fsSL "https://download.docker.com/linux/${ID}/gpg" | ${SUDO} gpg --dearmor -o /etc/apt/keyrings/docker.gpg
  ${SUDO} chmod a+r /etc/apt/keyrings/docker.gpg

  local codename="${VERSION_CODENAME:-}"
  if [[ -z "${codename}" ]]; then
    codename="$(lsb_release -cs)"
  fi

  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/${ID} ${codename} stable" \
    | ${SUDO} tee /etc/apt/sources.list.d/docker.list >/dev/null

  ${SUDO} apt-get update
  ${SUDO} apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
  ${SUDO} systemctl enable --now docker
}

install_git_if_missing() {
  if command -v git >/dev/null 2>&1; then
    return
  fi
  if ! command -v apt-get >/dev/null 2>&1; then
    log "git not installed and apt-get unavailable"
    exit 1
  fi
  log "installing git"
  ${SUDO} apt-get update
  ${SUDO} apt-get install -y git
}

clone_or_update_repo() {
  local parent_dir
  parent_dir="$(dirname "${INSTALL_DIR}")"
  ${SUDO} mkdir -p "${parent_dir}"

  if [[ -d "${INSTALL_DIR}/.git" ]]; then
    log "updating existing repo in ${INSTALL_DIR}"
    ${SUDO} git -C "${INSTALL_DIR}" fetch origin "${BRANCH}"
    ${SUDO} git -C "${INSTALL_DIR}" checkout "${BRANCH}"
    ${SUDO} git -C "${INSTALL_DIR}" reset --hard "origin/${BRANCH}"
  else
    log "cloning ${REPO_URL} into ${INSTALL_DIR}"
    ${SUDO} git clone --branch "${BRANCH}" --depth 1 "${REPO_URL}" "${INSTALL_DIR}"
  fi
}

prepare_runtime_env() {
  local env_dir
  env_dir="$(dirname "${INSTALL_ENV_FILE}")"
  ${SUDO} mkdir -p "${env_dir}"

  INSTALL_ADMIN_USERNAME="$(read_env_value "XG_ONE_ADMIN_USERNAME" "${INSTALL_ENV_FILE}")"
  INSTALL_ADMIN_PASSWORD="$(read_env_value "XG_ONE_ADMIN_PASSWORD" "${INSTALL_ENV_FILE}")"

  if [[ -z "${INSTALL_ADMIN_USERNAME}" ]]; then
    INSTALL_ADMIN_USERNAME="xgadmin-$(random_alnum 6)"
  fi
  if [[ -z "${INSTALL_ADMIN_PASSWORD}" ]]; then
    INSTALL_ADMIN_PASSWORD="$(random_alnum 20)"
  fi

  cat <<EOF | ${SUDO} tee "${INSTALL_ENV_FILE}" >/dev/null
XG_ONE_ADMIN_USERNAME=${INSTALL_ADMIN_USERNAME}
XG_ONE_ADMIN_PASSWORD=${INSTALL_ADMIN_PASSWORD}
XG_ONE_WEB_API_BASE_URL=/api/v1
EOF
  ${SUDO} chmod 600 "${INSTALL_ENV_FILE}"
}

start_control_plane() {
  log "starting control-plane stack"
  run_docker compose --env-file "${INSTALL_ENV_FILE}" -f "${INSTALL_DIR}/deploy/compose/control-plane.yml" up -d --build
}

start_node_stack_if_enabled() {
  if [[ "${START_NODE_STACK}" != "true" ]]; then
    return
  fi
  log "starting node stack"
  run_docker compose -f "${INSTALL_DIR}/deploy/compose/node.yml" up -d --build
}

print_summary() {
  local host_ip
  host_ip="$(hostname -I 2>/dev/null | awk '{print $1}')"
  if [[ -z "${host_ip}" ]]; then
    host_ip="YOUR_SERVER_IP"
  fi

  cat <<EOF

XG-One install complete.

Admin Web:   http://${host_ip}:3000
Control API: http://${host_ip}:8000/api/v1/health
Username:    ${INSTALL_ADMIN_USERNAME}
Password:    ${INSTALL_ADMIN_PASSWORD}

Install path: ${INSTALL_DIR}
Branch:       ${BRANCH}
Env file:     ${INSTALL_ENV_FILE}
EOF
}

main() {
  log "starting one-command install"
  install_git_if_missing
  install_docker_if_missing
  clone_or_update_repo
  prepare_runtime_env
  start_control_plane
  start_node_stack_if_enabled
  print_summary
}

main "$@"
