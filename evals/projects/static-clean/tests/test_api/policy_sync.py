from pytest import fixture as resource
from pytest import mark as marks


@resource(scope="function")
def synchronous_resource():
    return "ready"


@marks.asyncio(loop_scope="function")
def test_synchronous_marker():
    assert True
