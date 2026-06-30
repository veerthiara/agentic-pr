#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

usage() {
  cat <<EOF
run-opencode.sh: Docker wrapper for OpenCode CLI

This script runs the OpenCode CLI in a container without requiring a global
OpenCode installation on the host.

Required runtime environment:
  docker
  OPENCODE_MODEL (e.g., provider/model)
  OPENCODE_API_KEY (if required by provider)

Example:
  run-opencode.sh run --model nvidia/qwen3-coder:30b --agent build "Add tests"
EOF
}

if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
  usage
  exit 0
fi

if [[ "${1:-}" == "--version" || "${1:-}" == "-v" ]]; then
  docker info >/dev/null
  docker run --rm opencode/opencode:latest --version
  exit 0
fi

if ! command -v docker >/dev/null 2>&1; then
  echo "docker command not found" >&2
  exit 127
fi

IMAGE="${OPENCODE_DOCKER_IMAGE:-opencode/opencode:latest}"

if ! docker image inspect "${IMAGE}" >/dev/null 2>&1; then
  docker pull "${IMAGE}" >/dev/null
fi

CONTAINER_NAME="${OPENCODE_CONTAINER_NAME:-agentic-pr-opencode-cli}"
PERSISTENCE_DIR="${OPENCODE_PERSISTENCE_DIR:-$HOME/.opencode-agentic-pr}"
REPO_PATH="${OPENCODE_REPO_PATH:-$PWD}"
REPO_PATH="$(cd "$REPO_PATH" && pwd)"
MODEL="${OPENCODE_MODEL:-}"
AGENT="${OPENCODE_AGENT:-build}"
EXTRA_ARGS="${OPENCODE_EXTRA_ARGS:-}"

mkdir -p "${PERSISTENCE_DIR}"

command_string="run"
if [[ -n "${MODEL}" ]]; then
  command_string+=" --model ${MODEL}"
fi
if [[ -n "${AGENT}" ]]; then
  command_string+=" --agent ${AGENT}"
fi
if [[ -n "${EXTRA_ARGS}" ]]; then
  command_string+=" ${EXTRA_ARGS}"
fi

# Add remaining arguments
for arg in "$@"; do
  command_string+=" $(printf '%q' "${arg}")"
fi

docker_cmd=(docker run --rm -i)
docker_cmd+=(
  --name "${CONTAINER_NAME}"
  --label com.agentic-pr.role=opencode-cli
  --label com.agentic-pr.managed=true
  -e OPENCODE_MODEL="${MODEL}"
  -e OPENCODE_AGENT="${AGENT}"
  -v /var/run/docker.sock:/var/run/docker.sock
  -v "${PERSISTENCE_DIR}:/.opencode"
  -v "${REPO_PATH}:/workspace"
  --workdir /workspace
  "${IMAGE}" ${command_string}
)

exec "${docker_cmd[@]}"