def payload(action):
    def pytest_payload(value):
        return {"action": value}

    return pytest_payload(action)
