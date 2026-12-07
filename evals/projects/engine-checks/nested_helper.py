def factory():
    def helper(value):
        assert value == "ready"

    return helper
