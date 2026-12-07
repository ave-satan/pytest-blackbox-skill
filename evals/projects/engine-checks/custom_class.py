import pytest


@pytest.mark.parametrize("value", [pytest.param("ready", id="ready")])
class CheckReady:
    def case_ok(self, value):
        assert value == "ready"
