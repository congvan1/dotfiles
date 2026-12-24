#!/usr/bin/env bash
set -o pipefail

section() {
  local title=$1
  shift
  printf '\n== %s ==\n' "$title"
  if ! "$@"; then
    printf 'Unable to collect %s.\n' "$title" >&2
    snapshot_status=1
  fi
}

snapshot_status=0
platform=$(uname -s) || exit 1
case "$platform" in
  Darwin)
    section "Uptime and load" uptime
    section "Logical CPUs" sysctl -n hw.ncpu
    section "Memory pressure" memory_pressure
    section "Swap usage" sysctl vm.swapusage
    section "Virtual memory (second row shows interval activity)" vm_stat -c 2 1
    section "Root filesystem capacity" df -h /
    section "Top CPU processes" bash -o pipefail -c 'ps -Aro pid,pcpu,pmem,comm | sed -n "1,6p"'
    section "Top memory processes" bash -o pipefail -c 'ps -Amo pid,pcpu,pmem,comm | sed -n "1,6p"'
    ;;
  Linux)
    section "Uptime and load" uptime
    section "Logical CPUs" nproc
    section "CPU and swap activity (use second row)" vmstat 1 2
    section "Memory" free -h
    section "Root filesystem capacity" df -h /
    section "Top CPU processes" bash -o pipefail -c 'ps -eo pid,pcpu,pmem,comm --sort=-pcpu | sed -n "1,6p"'
    section "Top memory processes" bash -o pipefail -c 'ps -eo pid,pcpu,pmem,comm --sort=-pmem | sed -n "1,6p"'
    ;;
  *)
    printf 'Unsupported operating system: %s\n' "$platform" >&2
    exit 2
    ;;
esac

exit "$snapshot_status"
