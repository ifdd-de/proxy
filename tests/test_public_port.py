"""The public URLs may have another HTTPS port than 443.

Code under test: ``ports`` in ``docker-compose-production.yml``; ``entryPoints`` in
``traefik/traefik.yml``; ``curl`` in ``adm_check_hosts.sh``.

A second installation on the same address needs ports of its own, e.g.
https://rest.dev.example.test:2443.

Before
    Only the port published on the host could change. Inside its container Traefik
    listened on 443 in any case. Therefore the redirect from HTTP led to the wrong
    port, and a service that called another one under its public URL (through the
    network aliases of the proxy) found nobody listening.

After
    ``ifdd_proxy_public_port`` is the port in the public URLs. Traefik listens on it
    inside the container too. The default 443 gives the same files as before.

The first part checks the rendered files. The second part starts the proxy and
sends real requests, on request only:

    IFDD_PROXY_LIVE=1 pytest -q tests/test_public_port.py
"""

import os
import re
import shutil
import socket
import subprocess
import time
import uuid
from pathlib import Path

import pytest
import yaml
from cookiecutter.exceptions import FailedHookException
from cookiecutter.main import cookiecutter

TEMPLATE = Path(__file__).resolve().parent.parent
HOST = "rest.dev.example.test"
MODES = {"production": "traefik.yml", "development": "traefik.development.yml"}


def render(directory, **variables):
    return Path(cookiecutter(str(TEMPLATE), no_input=True, output_dir=str(directory),
                             default_config=True, extra_context=variables))


def second_installation(directory, **variables):
    return render(directory, **{"ifdd_proxy_port": "2080", "ifdd_proxy_tls_port": "2443",
                                "ifdd_proxy_public_port": "2443",
                                "ifdd_proxy_internal_hosts": HOST, **variables})


def listening_on(instance, mode):
    static = yaml.safe_load((instance / "traefik" / MODES[mode]).read_text())
    return static["entryPoints"]["websecure"]["address"]


def published(instance, mode):
    compose = yaml.safe_load((instance / f"docker-compose-{mode}.yml").read_text())
    return compose["services"]["proxy"]["ports"]


# --- the rendered files -----------------------------------------------------------------


@pytest.mark.parametrize("mode", MODES)
def test_traefik_listens_on_the_public_port(tmp_path, mode):
    instance = second_installation(tmp_path)
    assert listening_on(instance, mode) == ":2443"
    assert "${IFDD_PROXY_HTTPS_PORT}:2443" in published(instance, mode)


@pytest.mark.parametrize("mode", MODES)
def test_the_default_is_443_as_before(tmp_path, mode):
    instance = render(tmp_path)
    assert listening_on(instance, mode) == ":443"
    assert published(instance, mode) == ["${IFDD_PROXY_HTTP_PORT}:80", "${IFDD_PROXY_HTTPS_PORT}:443"]


def test_the_host_check_asks_for_the_urls_with_their_port(tmp_path):
    """``adm_check_hosts.sh`` asks the way a container does."""
    script = (second_installation(tmp_path) / "adm_check_hosts.sh").read_text()
    assert re.search(r'^PUBLIC_PORT="2443"$', script, re.M)
    assert re.search(r'^url_port=":2443"$', script, re.M)


@pytest.mark.parametrize("port", ["", "https", "0", "65536", "80", "8082"])
def test_what_is_no_usable_port_is_refused(tmp_path, port):
    """80 and 8082 are the entry points for HTTP and for the health check."""
    with pytest.raises(FailedHookException):
        render(tmp_path, ifdd_proxy_public_port=port)


# --- a running proxy --------------------------------------------------------------------

live = pytest.mark.skipif(
    not (os.environ.get("IFDD_PROXY_LIVE") and shutil.which("docker")),
    reason="starts Traefik; set IFDD_PROXY_LIVE=1",
)


def run(*command, **options):
    result = subprocess.run(command, capture_output=True, text=True, **options)
    assert result.returncode == 0, result.stderr


def free_ports(number):
    sockets = [socket.create_server(("127.0.0.1", 0)) for _ in range(number)]
    ports = [str(s.getsockname()[1]) for s in sockets]
    for s in sockets:
        s.close()
    return ports


@pytest.fixture(scope="module")
def proxy(tmp_path_factory):
    """A running proxy on two free ports; yields them and the name of its network."""
    http, https = free_ports(2)
    name = f"port-test-{uuid.uuid4().hex[:8]}"
    instance = second_installation(
        tmp_path_factory.mktemp("live"), ifdd_proxy_prj_name=name, ifdd_proxy_network=name,
        ifdd_proxy_port=http, ifdd_proxy_tls_port=https, ifdd_proxy_public_port=https)
    compose = ("docker", "compose", "-f", "docker-compose-development.yml")
    run("docker", "network", "create", name)
    try:
        # On 127.0.0.1 only, where free_ports() looked: see tests/smoke.sh.
        run(*compose, "up", "-d", "--wait", "--quiet-pull", cwd=instance,
            env={**os.environ, "IFDD_PROXY_HTTP_PORT": f"127.0.0.1:{http}",
                 "IFDD_PROXY_HTTPS_PORT": f"127.0.0.1:{https}"})
        yield http, https, name
    finally:
        run(*compose, "down", "--volumes", cwd=instance)
        run("docker", "network", "rm", name)


def answer_of(*command):
    """Output of a curl command, repeated while Traefik still starts."""
    for _ in range(15):
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode == 0:
            break
        time.sleep(1)
    return result.stdout.strip()


@live
def test_the_redirect_from_http_names_the_public_port(proxy):
    http, https, _ = proxy
    target = answer_of("curl", "-s", "-o", "/dev/null", "-w", "%{redirect_url}",
                       "--resolve", f"{HOST}:{http}:127.0.0.1", f"http://{HOST}:{http}/nodes")
    assert target == f"https://{HOST}:{https}/nodes"


@live
def test_a_container_reaches_the_proxy_under_the_public_url(proxy):
    """404 is the answer of Traefik itself: it listens, only no service is there yet."""
    _, https, network = proxy
    status = answer_of("docker", "run", "--rm", "--network", network, "curlimages/curl:8.24.0",
                       "-sk", "-o", "/dev/null", "-w", "%{http_code}", f"https://{HOST}:{https}/")
    assert status == "404"
