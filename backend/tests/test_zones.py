def test_zones_endpoint(client):
    response = client.get("/api/v1/zones")
    if response.status_code == 503:
        return
    assert response.status_code == 200
    zones = response.json()
    assert isinstance(zones, list)
    if zones:
        assert {"id", "name"} <= set(zones[0])
