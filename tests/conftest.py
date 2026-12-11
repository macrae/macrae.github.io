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


# ------------------------------------------------------------ provenance marks
# Marks are suspended (spec.MARKS_SHOWN is False, Sean, 11 December 2026).
# Tests of what a SHOWN or REQUIRED mark does are tagged `needs_marks`; they
# are skipped while the switch is off and run again, unchanged, the day it is
# turned back on. tests/test_marks_suspended.py holds the suspended state.

def pytest_configure(config):
    config.addinivalue_line(
        "markers", "needs_marks: asserts behaviour that exists only while "
                   "spec.MARKS_SHOWN is True")


def pytest_collection_modifyitems(config, items):
    from sitegen import spec
    if spec.MARKS_SHOWN:
        return
    import pytest
    skip = pytest.mark.skip(reason="provenance marks are suspended (spec.MARKS_SHOWN)")
    for item in items:
        if "needs_marks" in item.keywords:
            item.add_marker(skip)
