#!/usr/bin/env bash
# Creates a local certificate authority and, signed by it, the default
# certificate of this proxy. Meant for hosts without certificates of their own,
# such as test machines with short host names. Whoever has real certificates
# puts them into certs/ instead and never runs this script.
#
#   ./adm_01_certs.sh
#
# Writes, and never overwrites any of them:
#
#   certs/ca.crt    CA certificate: trust it in browsers or the operating
#                   system, and copy it into certs/ of every service that
#                   calls another one through this proxy (e.g. be)
#   certs/ca.key    CA private key
#   certs/{{ cookiecutter.ifdd_proxy_default_cert_file }}, certs/{{ cookiecutter.ifdd_proxy_default_key_file }}
#                   default certificate, signed by the CA, and its key
#
# The certificate covers the host names in INTERNAL_HOSTS
# (ifdd_proxy_internal_hosts) and the dashboard host from .env. To cover a
# different set of names, or to renew it, delete the default certificate and its
# key and run the script again: it signs the new one with the CA that is there,
# so nobody has to trust another CA. Delete all four files for a new CA.
# Needs openssl.
set -euo pipefail
cd "$(dirname "$0")"

INTERNAL_HOSTS="{{ cookiecutter.ifdd_proxy_internal_hosts.split(",") | map("trim") | reject("equalto", "") | join(" ") }}"
CERT=certs/{{ cookiecutter.ifdd_proxy_default_cert_file }}
KEY=certs/{{ cookiecutter.ifdd_proxy_default_key_file }}
CA_CERT=certs/ca.crt
CA_KEY=certs/ca.key
# 1825 days (5 years): a shorter life for the trust anchor; renew it in time.
CA_DAYS=1825
# 825 days: the longest validity Apple platforms accept for TLS server
# certificates, also from a locally trusted CA.
CERT_DAYS=825

die() { echo "ERROR: $*" >&2; exit 1; }

command -v openssl >/dev/null || die "openssl not found"
[ -f .env ] || die ".env not found (it holds IFDD_PROXY_DASHBOARD_HOST)"

for file in "$CERT" "$KEY"; do
  [ -e "$file" ] && die "$file exists; nothing was changed. Delete $CERT and $KEY for a new certificate from the same CA."
done
if [ -e "$CA_CERT" ] && [ -e "$CA_KEY" ]; then
  NEW_CA=n
elif [ -e "$CA_CERT" ] || [ -e "$CA_KEY" ]; then
  die "only one of $CA_CERT and $CA_KEY exists; nothing was changed. Restore the other one, or delete it for a new CA."
else
  NEW_CA=y
fi

DASHBOARD_HOST=$(sed -n 's/^IFDD_PROXY_DASHBOARD_HOST=//p' .env | tail -1 | tr -d "\"'")

# Host names, without duplicates, in the order given.
HOSTS=""
for host in $INTERNAL_HOSTS $DASHBOARD_HOST; do
  case " $HOSTS " in *" $host "*) ;; *) HOSTS="$HOSTS $host" ;; esac
done
HOSTS=${HOSTS# }
[ -n "$HOSTS" ] || die "no host names: set ifdd_proxy_internal_hosts or IFDD_PROXY_DASHBOARD_HOST"
FIRST_HOST=${HOSTS%% *}
SAN="DNS:$(echo "$HOSTS" | sed 's/ /,DNS:/g')"

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

# Private keys are created readable by the owner only.
umask 077
mkdir -p certs

cat > "$WORK/ca.cnf" <<EOF
[req]
distinguished_name = dn
prompt = no
[dn]
CN = IFDD local CA ($(hostname))
[ca]
basicConstraints = critical, CA:TRUE, pathlen:0
keyUsage = critical, keyCertSign, cRLSign
subjectKeyIdentifier = hash
EOF

cat > "$WORK/server.ext" <<EOF
basicConstraints = critical, CA:FALSE
keyUsage = critical, digitalSignature
extendedKeyUsage = serverAuth
subjectAltName = $SAN
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid
EOF

# EC P-384 keys; the CA signs with SHA-384. P-384 follows BSI TR-02102-1, and
# Chrome announced that it will stop trusting CA keys on P-256 from
# 2027-03-15. keyUsage stays: Python 3.13 and later require it.
if [ "$NEW_CA" = y ]; then
  openssl ecparam -name secp384r1 -genkey -noout -out "$WORK/ca.key"
  openssl req -new -x509 -sha384 -days "$CA_DAYS" -key "$WORK/ca.key" \
    -config "$WORK/ca.cnf" -extensions ca -out "$WORK/ca.crt"
else
  cp "$CA_KEY" "$WORK/ca.key"
  cp "$CA_CERT" "$WORK/ca.crt"
fi

openssl ecparam -name secp384r1 -genkey -noout -out "$WORK/server.key"
openssl req -new -sha384 -key "$WORK/server.key" -subj "/CN=$FIRST_HOST" -out "$WORK/server.csr"
openssl x509 -req -sha384 -days "$CERT_DAYS" -in "$WORK/server.csr" \
  -CA "$WORK/ca.crt" -CAkey "$WORK/ca.key" -CAcreateserial \
  -extfile "$WORK/server.ext" -out "$WORK/server.crt" 2>/dev/null

openssl verify -CAfile "$WORK/ca.crt" "$WORK/server.crt" >/dev/null \
  || die "the new certificate does not verify against the CA (expired?); nothing was changed"

# Certificates are public; Traefik and the services only need to read them.
chmod 0644 "$WORK/ca.crt" "$WORK/server.crt"
if [ "$NEW_CA" = y ]; then
  mv "$WORK/ca.key" "$CA_KEY"
  mv "$WORK/ca.crt" "$CA_CERT"
fi
mv "$WORK/server.key" "$KEY"
mv "$WORK/server.crt" "$CERT"

if [ "$NEW_CA" = n ]; then
  echo "Created $CERT and $KEY, signed by the existing $CA_CERT, for: $HOSTS"
  echo "Next: restart the proxy. Whoever trusts $CA_CERT needs nothing new."
  exit 0
fi
echo "Created $CA_CERT, $CA_KEY, $CERT and $KEY for: $HOSTS"
echo "Next: restart the proxy, trust $CA_CERT in your browser or operating system,"
echo "and copy it into the certs/ directory of the services that call others (e.g. be)."
