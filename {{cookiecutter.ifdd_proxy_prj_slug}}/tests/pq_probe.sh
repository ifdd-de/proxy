#!/bin/sh
# Offers one TLS group per handshake and prints "<group> <negotiated group>",
# or "<group> FAILED" when the handshake fails. Used by tests/smoke.sh inside
# a client container; runs with any POSIX sh.
#
#   pq_probe.sh <address> <port> <server name> <group>...
#
# Needs the openssl command line of OpenSSL 3.5 or later (ML-KEM); exits 3
# with an older one, so a missing hybrid group never passes for a refusal.
set -eu
address=$1 port=$2 name=$3
shift 3

version=$(openssl version | cut -d' ' -f2)
case $version in
  [0-2].*|3.[0-4].*)
    echo "OpenSSL $version has no ML-KEM; 3.5 or later is needed" >&2
    exit 3 ;;
esac
echo "client: OpenSSL $version" >&2

for group in "$@"; do
  # OpenSSL 3.5 names a hybrid group in "Negotiated TLS1.3 group: <name>",
  # a classical one in "Peer Temp Key: <name>, <bits> bits" (seen with 3.5.10).
  got=$(openssl s_client -brief -connect "$address:$port" -servername "$name" \
          -groups "$group" </dev/null 2>&1 |
        sed -n -e 's/^Negotiated TLS1\.3 group: //p' -e 's/^Peer Temp Key: \([^,]*\),.*/\1/p')
  echo "$group ${got:-FAILED}"
done
