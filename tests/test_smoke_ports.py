"""The smoke test publishes the proxy on 127.0.0.1 only.

Code under test: ``tests/smoke.sh`` of the instance.

Before
    It published 80 and 443 on all addresses. On some GitHub runners a service of
    GitHub listens on 127.0.0.2:443 (actions/runner-images#15496), and Docker
    failed with "address already in use".

After
    The ports of ``.env`` stay, the address is 127.0.0.1. The checks of the script
    ask there anyway.

A stand-in for ``docker`` writes down the ports at ``up`` and stops the script.
"""

import os
import subprocess

import pytest

from test_public_port import render, second_installation

DOCKER = """#!/usr/bin/env bash
for argument in "$@"; do
  if [ "$argument" = up ]; then
    echo "$IFDD_PROXY_HTTP_PORT $IFDD_PROXY_HTTPS_PORT" > "$PORTS_SEEN"
    exit 1
  fi
done
"""


@pytest.mark.parametrize("make, expected", [
    (render, "127.0.0.1:80 127.0.0.1:443"),
    (second_installation, "127.0.0.1:2080 127.0.0.1:2443"),
])
def test_the_smoke_test_binds_to_loopback_only(tmp_path, make, expected):
    instance = make(tmp_path / "rendered")
    docker = tmp_path / "bin" / "docker"
    docker.parent.mkdir()
    docker.write_text(DOCKER)
    docker.chmod(0o755)
    seen = tmp_path / "ports"
    subprocess.run([instance / "tests" / "smoke.sh", "development"], check=False, capture_output=True,
                   env={**os.environ, "PATH": f"{docker.parent}:{os.environ['PATH']}", "PORTS_SEEN": str(seen)})
    assert seen.read_text().strip() == expected
