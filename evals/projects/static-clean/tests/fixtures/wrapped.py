import pytest as pt


def prepared_identity():
    return "support"


_prepared_identity = pt.fixture(prepared_identity)
