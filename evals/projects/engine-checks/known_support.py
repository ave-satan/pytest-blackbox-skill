class Client:
    def __init__(self, value):
        self.value = value

    def check(self):
        assert self.value == "ready"


class TestClient:
    def __init__(self, value):
        self.value = value

    def test_check(self):
        assert self.value == "ready"
