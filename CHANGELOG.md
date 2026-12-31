# Changelog

The version scheme follows the other IFDD templates: `YY.MM.XY`, X is the
variant (0 development/demo, 1 first production variant, …), Y the attempt;
releases before 26.11.11 followed `YY.MM.N`.

## [26.12.14] - 2026-12-31

- Version aligned across all ifdd-de repositories (26.12.14).
- `adm_01_certs.sh` keeps an existing local CA: after deleting the default
  certificate and its key it signs a new one with `certs/ca.key`, e.g. for a
  further host name. Before, it refused to run until the CA was deleted too,
  and everyone had to trust the new one.
- Traefik v3.8.3 (before v3.8.2), a security release.
- Socket proxy image `ghcr.io/tecnativa/docker-socket-proxy:3.4` (before
  `v0.5.0`): upstream no longer supports version tags and rebuilds this one
  every week.
- CI: apt no longer reads the Microsoft packages of the runner image, which
  sometimes answer 403; downloads are tried again.
- `tests/smoke.sh` publishes the proxy on 127.0.0.1 only. On all addresses it
  failed on some GitHub runners with "address already in use", because a
  service of GitHub listens on 127.0.0.2:443 there.

## [26.12.13] - 2026-12-31

- Version aligned across all ifdd-de repositories (26.12.13).
- New variable `ifdd_proxy_docker_constraints` (default empty): the
  `constraints` of the Docker provider, for several installations on one
  Docker host. Empty renders the same configuration as before.
- New variable `ifdd_proxy_public_port` (default `443`): the HTTPS port of the
  public URLs. The entry point `websecure` listens on it, so the network
  aliases also work for URLs with a port and the redirect from HTTP names it.
  Before, only the published port could change, and a container that called
  `https://<alias>:<port>` found nobody listening. The default renders the
  same configuration as before.

## [26.12.12] - 2026-12-13

- Version aligned across all ifdd-de repositories (26.12.12).
- Version scheme in the texts: `YY.MM.XY` (before `YY.MM.N`).
- `ifdd_proxy_tls_min_version` removed: TLS 1.3 is fixed in both `tls.yml`.
  Instances with `VersionTLS12` speak only TLS 1.3 after the update
  (`cruft update` drops the old value from `.cruft.json`; checked with cruft
  2.16.0). The fixture `letsencrypt` no longer allows TLS 1.2.
- Post-quantum key exchange: Traefik keeps Go's default groups, which offer
  the hybrid `X25519MLKEM768` and keep classical groups for older clients.
  `tests/smoke.sh production` checks the negotiated group with an OpenSSL 3.5
  client (`tests/pq_probe.sh` in `alpine:3.25.0`) and, as a counter-check,
  restarts Traefik with `GODEBUG=tlsmlkem=0`. Documented in `security.md`.
- `adm_01_certs.sh`: EC P-384 keys and SHA-384 signatures for CA and default
  certificate (before P-256/SHA-256), CA valid for 1825 days (before 3650);
  the default certificate stays at 825 days. Existing certificates stay
  valid. Running the script again creates a new CA, which browsers and
  operating systems must trust anew. Sources: BSI TR-02102-1 (2026-01);
  Chrome's announcement of 2026-12-03 to stop trusting CA keys on P-256 from
  2027-03-15.

## [26.12.11] - 2026-12-11

- Version aligned across all ifdd-de repositories (26.12.11).
- Traefik v3.8.2 (before v3.8.0).

## [26.11.11] - 2026-11-24

- Version aligned across all ifdd-de repositories (26.11.11).
- Upstream images: `ifdd_proxy_traefik_version` v3.7.16 -> v3.8.0,
  `ifdd_proxy_oauth2_proxy_image` v7.15.5-alpine -> v7.15.6-alpine (security
  fixes). The socket proxy stays at v0.5.0: from v0.6.0 on the project
  publishes only the tags `lts`, `latest` and `3.4` (its README, "Image tags").
- README: section "Honesty notes" (how v3.8.0 was checked).

## [26.11.3] - 2026-11-21

- CI: GitHub Actions pinned to commit SHAs (version as comment),
  `persist-credentials: false` on every checkout; the same in the workflows of
  the instance.
- `ifdd_proxy_extra_networks` (default empty): further Docker networks the
  proxy joins, each with the aliases of `ifdd_proxy_internal_hosts`, for
  example the internal network of `ifdd-de/lab`, whose user servers reach
  the other services only through the proxy. The networks are external and
  created by hand. Setup page (en, de), README, a check of the fixture value
  (`tests/check_internal_hosts.py`) and an instance test.

## [26.11.2] - 2026-11-18

- Security and troubleshooting pages (en, de): Java sends no server name for
  host names without a dot, so `sniStrict` refuses Java clients that use
  short names in production. Found by the integration run of `ifdd-de/meta`
  (Git synchronisation of Kestra, `unrecognized_name`).

## [26.11.1] - 2026-11-14

- Several servers: the setup page has a section on installations whose
  services run on several servers (only local hosts in
  `ifdd_proxy_internal_hosts`, certificate chains with an intermediate CA,
  start order); troubleshooting has rows for these cases.
- `adm_check_hosts.sh` (with TLS): read-only check of the host names of this
  server: network aliases of the running proxy, whether this proxy routes an
  alias, DNS of the others (no loopback), TLS against a CA file, and the
  issuer of the realm. Tests with stand-ins in `tests/test_check_hosts.py`.
- New shared variable `ifdd_proxy_oauth2_proxy_service` (default
  `<slug>-oauth2-proxy`, the name so far): the Traefik service of
  oauth2-proxy. `ifdd-de/wf` takes the same variable, so both sides use one
  value; a mismatch made Traefik drop the `/oauth2/` router of the service
  and ended in a login loop. The pre-generation hook requires the slug prefix.
- New shared variable `ifdd_keycloak_proxy_gate_hosts` (default empty, as in
  `ifdd-de/keycloak`): oauth2-proxy sends the browser back to these hosts
  after the login (`OAUTH2_PROXY_WHITELIST_DOMAINS`); before, it rejected
  every absolute target and sent the browser to `/`.
- Login gate page: the `/oauth2/` router of a service is required. Its
  `Host(...)` router ranks above the fallback router, so without it the
  callback passes the login again (the page said the fallback took over).
- Fixture `multi-server`; `tests/check_oauth2_proxy.py` also checks the
  service name and the allowed hosts.
- Upgrade: `cruft update`. Existing instances keep their service name. For
  the allowed hosts: `cruft update --variables-to-update
  '{"ifdd_keycloak_proxy_gate_hosts": "<hosts>"}'`, then recreate
  oauth2-proxy (`docker compose -f docker-compose-production.yml up -d`).
- Documentation: the architecture diagram in `docs/en` and `docs/de` is
  PlantUML instead of Mermaid, so it also renders in PDF builds. The Sphinx
  project of the full documentation needs `sphinxcontrib-plantuml`, Java and
  Graphviz instead of `sphinxcontrib-mermaid`. `tests/docs/get_plantuml.sh`
  downloads the pinned PlantUML jar (1.2026.10) for `tests/check_docs.py`; the
  template CI installs Java and Graphviz.
- READMEs: a section on the use of large language models; the READMEs no
  longer carry test reports.

## [26.10.3] - 2026-10-30

- Traefik v3.7.16 (`ifdd_proxy_traefik_version`, was v3.7.13).
- Documentation check: Sphinx 9.2.0 (`tests/docs/requirements.txt`).

- Traefik names follow the project slug (`ifdd_proxy_prj_slug`) instead of
  fixed names: the dashboard router is `<slug>-dashboard` (was `dashboard`),
  router and service of oauth2-proxy are `<slug>-oauth2-proxy` (were
  `oauth2-proxy`). Services behind the login gate refer to
  `<slug>-oauth2-proxy@docker` (in ifdd-de/wf: `ifdd_wf_sso_service`); the
  login gate page shows the name. `tests/check_traefik.py` checks the names
  for every fixture; the instance tests find the dashboard router by its
  service and check that the oauth2-proxy router uses its own service.
- Security page: the Docker provider has no constraints, so a second proxy on
  the same Docker host would see the labels of this one (not verified).
- Upgrade: `cruft update`, then recreate the containers
  (`docker compose -f docker-compose-production.yml up -d`). Services that
  use `oauth2-proxy@docker` (wf: `cruft update --variables-to-update
  '{"ifdd_wf_sso_service": "<slug>-oauth2-proxy@docker"}'`) and own
  configuration in `traefik/private` that names `dashboard@docker` or
  `oauth2-proxy@docker` must use the new names.

## [26.10.2] - 2026-10-14

- Documentation of the instance in `docs/en` and `docs/de` (Sphinx sources,
  MyST Markdown): index, setup, build and release, operations, security,
  troubleshooting, reference, login gate. The pages show only what the chosen
  options produce. The instance README is now an entry point with a quick
  start, the links and the license; its former sections
  moved into the documentation.
- `docs/_build/` in `.gitignore` of the instance.
- Template CI: `tests/check_docs.py` checks that both languages match and
  build without warnings (`tests/docs/conf.py`, `tests/docs/requirements.txt`),
  in both jobs.
- `ifdd_proxy_csp_api_docs`: default without CDN, Google Fonts and
  `fastapi.tiangolo.com` (ifdd-be-core now serves Swagger UI and ReDoc
  itself, without inline scripts) and with `worker-src 'self' blob:` for
  ReDoc's search. `connect-src` must name the realm origin for "Authorize";
  the default cannot know it, `cookiecutter_all.yaml` sets it. Comment in
  `headers.yml` and the instance README updated. Existing instances get the
  value with `cruft update --variables-to-update`.
- Smoke test, production: the names of the throw-away certificate and key are
  read from `tls.yml` once each. `tls.yml` names every file twice, so the key
  name held two lines; the key was written under a name with a line break,
  Traefik found no key and every TLS check failed (`000`).

- README, security headers: `csp-ui` must also allow the type and unit
  services in `connect-src` (the UI reads vocabularies and units there). The
  values come from `cookiecutter_all.yaml`; the template default of
  `ifdd_proxy_csp_ui` is unchanged.
- `ifdd_proxy_oauth2_proxy_ca_file` (default empty): CA certificate in
  `certs/` that oauth2-proxy trusts when it calls the realm, for realms behind
  certificates of a local CA (`adm_01_certs.sh`). Only that file is mounted,
  read-only and with `create_host_path: false`; `OAUTH2_PROXY_PROVIDER_CA_FILES`
  and `OAUTH2_PROXY_USE_SYSTEM_TRUST_STORE=true` are set in the compose file.
  The pre-generation hook rejects a value with a path.
- Instance README, oauth2-proxy: users need an e-mail address marked as
  verified; steps to enable oauth2-proxy in an existing instance.
- Tests: `tests/check_oauth2_proxy.py`, two instance tests, fixture
  `oauth2-proxy-public-ca`; CI renders and checks both oauth2-proxy fixtures
  (no smoke test: without a reachable realm oauth2-proxy does not start).
- Dashboard login out of the box: `ifdd_proxy_dashboard_user` (default
  `admin`); the post-generation hook generates a password (32 letters and
  digits) into `.env` (`IFDD_PROXY_DASHBOARD_USER`,
  `IFDD_PROXY_DASHBOARD_PASSWORD`, `.env` now mode 0600) and writes the
  matching APR1 line to `secrets/dashboard.htpasswd`; an existing file is
  kept. The pre-generation hook rejects user names with characters other
  than letters, digits, `_`, `.`, `@`, `-`. Existing instances are not
  touched (`secrets` is on the skip list); see `secrets/README.md`.
- oauth2-proxy: health check (`wget` on `/ready`); default image now
  `quay.io/oauth2-proxy/oauth2-proxy:v7.15.5-alpine`, because the default
  images are distroless and have no `wget`. The pre-generation hook refuses
  an image without `-alpine` when oauth2-proxy is enabled. Upgrade: instances
  with oauth2-proxy need `--variables-to-update` with the new image (instance
  README, "Enabling it in an existing instance").
- Tests: `tests/check_dashboard_credentials.py` (hash checked with openssl);
  the smoke test logs in with the generated credentials; the fixture
  `internal-hosts` sets a user name.

- Optional oauth2-proxy (`ifdd_proxy_enable_oauth2_proxy`, default `n`):
  shared OIDC login gate against Keycloak for services behind the proxy;
  the Keycloak group is chosen per service with `allowed_groups` in its
  forward-auth address. Cookie secret generated by the post-generation hook,
  client secret in `secrets/`. With the default `n` an instance renders
  exactly as with 26.10.1.

## [26.10.1]

Initial release.

- Traefik v3.7.13 as upstream image, configured from one rendered static file
  (`traefik/traefik.yml`, `traefik/traefik.development.yml`); no CLI flags
  besides `--configFile`, nothing from `.env` inside the container.
- TLS with own certificates or Let's Encrypt (HTTP-01, resolver set on the
  `websecure` entry point), TLS 1.3 minimum by default, `sniStrict`,
  `core.strictTLSOptions`.
- Dashboard only via `/dashboard` and `/api` behind basic authentication,
  `api.insecure` off, health check on a loopback-only ping entry point.
- Optional read-only Docker socket proxy.
- DoS baseline (rate limit and in-flight limit per source) on the entry point,
  body-size buffering as opt-in middleware per router.
- `aliasHeadersStrategy` on every entry point.
- Development compose file with Traefik's self-signed default certificate.
- Static checks and a Docker smoke test in every instance; template render,
  check and smoke test over three fixtures; cruft update test.
