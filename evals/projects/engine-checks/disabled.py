from alembic import command

__test__ = False


def test_legacy():
    command.upgrade(None, "head")
