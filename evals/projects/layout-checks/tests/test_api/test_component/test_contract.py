def test_contract(client):
    actual = client.read()

    assert actual == "ready"
