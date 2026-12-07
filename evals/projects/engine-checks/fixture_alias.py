from pytest import fixture as resource


@resource(scope="session")
def case_resource():
    assert True
    return "ready"


def case_with_resource(case_resource):
    assert case_resource == "ready"
