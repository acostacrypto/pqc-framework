#!/bin/sh
# Accept the known enabled form or enable the known disabled form; reject drift.
set -eu

file=$1
disabled='{65042, 128, -1, 0, -1, 0, 1},'
enabled='{65042, 128, TLS1_3_VERSION, 0, DTLS1_3_VERSION, 0, 1},'
disabled_count=$(grep -cF -- "$disabled" "$file" || true)
enabled_count=$(grep -cF -- "$enabled" "$file" || true)

if [ "$disabled_count" = 1 ] && [ "$enabled_count" = 0 ]; then
    sh "$(dirname "$0")/enable-x25519-bikel1.sh" "$file"
elif [ "$disabled_count" = 0 ] && [ "$enabled_count" = 1 ]; then
    printf '%s\n' 'x25519_bikel1 already enabled in provider source'
else
    printf '%s\n' "Unexpected x25519_bikel1 entries: disabled=$disabled_count enabled=$enabled_count" >&2
    exit 1
fi
