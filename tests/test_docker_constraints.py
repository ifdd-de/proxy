"""Several installations on one Docker host: each proxy sees its own containers only.

Code under test: ``constraints`` in ``traefik/traefik.yml``; ``constraints`` in
``traefik/traefik.development.yml``.

Before
    Traefik reads the labels of every container on the Docker host. The proxy of a
    second installation therefore also routed the hosts of the first one, although
    it does not share a network with them.

After
    ``ifdd_proxy_docker_constraints`` limits the Docker provider of Traefik, e.g. to
    the compose projects with a certain prefix. Empty, the default, means every
    container, as before.
"""

from pathlib import Path

import pytest
import yaml
from cookiecutter.exceptions import FailedHookException
from cookiecutter.main import cookiecutter

TEMPLATE = Path(__file__).resolve().parent.parent
STATIC_FILES = ["traefik.yml", "traefik.development.yml"]
OWN_PROJECTS = "LabelRegex(`com.docker.compose.project`, `^dev-`)"


def render(directory, **variables):
    return Path(cookiecutter(str(TEMPLATE), no_input=True, output_dir=str(directory),
                             default_config=True, extra_context=variables))


def docker_provider(instance, name):
    return yaml.safe_load((instance / "traefik" / name).read_text())["providers"]["docker"]


@pytest.mark.parametrize("name", STATIC_FILES)
def test_the_proxy_sees_only_the_containers_that_match(tmp_path, name):
    instance = render(tmp_path, ifdd_proxy_docker_constraints=OWN_PROJECTS)
    assert docker_provider(instance, name).get("constraints") == OWN_PROJECTS


@pytest.mark.parametrize("language", ["en", "de"])
def test_the_documentation_of_the_instance_names_the_limit(tmp_path, language):
    instance = render(tmp_path, ifdd_proxy_docker_constraints=OWN_PROJECTS)
    assert OWN_PROJECTS in (instance / "docs" / language / "reference.md").read_text()


@pytest.mark.parametrize("value", ["Label(`a`, 'b')", "Label(`a`)\nexposedByDefault: true"],
                         ids=["single quote", "second line"])
def test_a_value_that_would_change_the_file_is_refused(tmp_path, value):
    """The value stands between single quotes in one line of ``traefik.yml``."""
    with pytest.raises(FailedHookException):
        render(tmp_path, ifdd_proxy_docker_constraints=value)


@pytest.mark.parametrize("name", STATIC_FILES)
def test_by_default_there_is_no_limit_as_before(tmp_path, name):
    assert "constraints" not in docker_provider(render(tmp_path), name)
