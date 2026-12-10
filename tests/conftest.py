import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))


@pytest.fixture(scope="session")
def repo():
    return ROOT


@pytest.fixture(scope="session")
def corpus():
    from sitegen import content
    return content.load(include_unpublished=True)


@pytest.fixture(scope="session")
def released():
    """What a visitor gets: published entries only."""
    from sitegen import content
    return content.load()


@pytest.fixture(scope="session")
def site(released):
    """{path: bytes} for the deployed site, planned once."""
    from sitegen import build
    return build.plan(released)
