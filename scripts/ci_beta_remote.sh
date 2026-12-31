#!/usr/bin/env bash
# This script makes real remote changes. Never invoke it during a local audit.
set -euo pipefail
mode="${1:-}"
[[ "$mode" = deploy || "$mode" = backup || "$mode" = check ]] || { echo 'Expected deploy, backup or check' >&2; exit 2; }
: "${KEY:?Missing SSH key}" "${KNOWN_HOSTS:?Missing independently verified known_hosts}" "${HOST:?Missing explicit host}" "${LOGIN:?Missing explicit login}" "${RUNNER_TEMP:?Missing private runner temp root}"
PORT="${PORT:-22}"
[[ "$HOST" =~ ^[a-zA-Z0-9][a-zA-Z0-9.:-]*$ ]] || exit 2
[[ "$LOGIN" =~ ^[a-z_][a-z0-9_-]*$ ]] || exit 2
[[ "$PORT" =~ ^[0-9]{1,5}$ ]] && (( 10#$PORT >= 1 && 10#$PORT <= 65535 )) || exit 2
umask 077
sshdir="$(mktemp -d "$RUNNER_TEMP/bezshpor-ssh.XXXXXX")"
trap 'rm -rf -- "$sshdir"' EXIT
printf '%s\n' "$KEY" > "$sshdir/key"
printf '%s\n' "$KNOWN_HOSTS" > "$sshdir/known_hosts"
unset KEY KNOWN_HOSTS
host_key_name="$HOST"
if (( 10#$PORT != 22 )); then host_key_name="[$HOST]:$((10#$PORT))"; fi
ssh-keygen -F "$host_key_name" -f "$sshdir/known_hosts" >/dev/null || {
  echo "No pinned host entry for configured host and port" >&2
  exit 2
}
ssh-keygen -y -P '' -f "$sshdir/key" >/dev/null 2>&1 || {
  echo "Cannot load DEPLOY_SSH_KEY for unattended use" >&2
  exit 2
}
if [[ "$mode" = check ]]; then
  echo "Local configuration checked. No server connection or backup attempted."
  exit 0
fi
remote=(ssh -F /dev/null -o GlobalKnownHostsFile=/dev/null -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o "UserKnownHostsFile=$sshdir/known_hosts" -o ConnectTimeout=20 -i "$sshdir/key" -p "$PORT" "$LOGIN@$HOST")
if [[ "$mode" = backup ]]; then
  "${remote[@]}" 'cd "$HOME/ege-beta/current" && BACKUP_DIR="$HOME/ege-beta/backups" BETA_DB_USER=ege_beta BETA_DB_NAME=ege_beta bash scripts/beta_backup.sh'
  exit 0
fi
: "${GITHUB_SHA:?}" "${GITHUB_RUN_ID:?}" "${GITHUB_RUN_ATTEMPT:?}"
[[ "$GITHUB_SHA" =~ ^[a-f0-9]{40,64}$ && "$GITHUB_RUN_ID" =~ ^[0-9]+$ && "$GITHUB_RUN_ATTEMPT" =~ ^[0-9]+$ ]] || exit 2
rev="$GITHUB_SHA-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT"
dir="ege-beta/releases/$rev"
test -f "$RUNNER_TEMP/beta.tgz"
"${remote[@]}" "umask 077; mkdir -p ege-beta/releases && mkdir '$dir' && tar xzf - -C '$dir' && chmod -R a+rX '$dir/build/beta-site' && chmod 644 '$dir/deploy/nginx/beta-private.conf'" < "$RUNNER_TEMP/beta.tgz"
"${remote[@]}" "bash '$dir/scripts/beta_private.sh' '$rev'"
counts="$("${remote[@]}" "cat 'ege-beta/reports/$rev.counts'")"
[[ "$counts" =~ ^([0-9]+\ ){7}[a-f0-9]{64}$ ]] || exit 1
printf 'Private beta bank: %s\n' "$counts" >> "$GITHUB_STEP_SUMMARY"
