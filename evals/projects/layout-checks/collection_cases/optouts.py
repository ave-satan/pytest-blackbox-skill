import pytest


def test_payload(value):
    return value


test_payload.__test__ = False


class TestHidden:
    __test__ = False

    def test_payload(self, value):
        return value


class TestDisabledMethod:
    def test_payload(self, value):
        return value

    test_payload.__test__ = False


class TestWithConstructor:
    def __init__(self):
        self.value = "ready"

    def test_payload(self):
        return self.value


class TestDisabledExternally:
    def test_payload(self, value):
        return value


TestDisabledExternally.__test__ = False


class TestDisabledExternalMethod:
    def test_payload(self, value):
        return value


TestDisabledExternalMethod.test_payload.__test__ = False


@pytest.fixture
def test_fixture():
    return "ready"
