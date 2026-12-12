def test_cache_hit_and_mutation_invalidation(client, auth_headers, leave):
    first = client.get("/api/leaves", headers=auth_headers["admin"])
    assert first.status_code == 200
    assert first.get_json()["cache_hit"] is False

    second = client.get("/api/leaves", headers=auth_headers["admin"])
    assert second.status_code == 200
    assert second.get_json()["cache_hit"] is True

    create = client.post("/api/leaves", headers=auth_headers["employee"], json={
        "leave_type": "Annual", "start_date": "2026-12-25", "end_date": "2026-12-26", "reason": "Travel"
    })
    assert create.status_code == 201

    refreshed = client.get("/api/leaves", headers=auth_headers["admin"])
    assert refreshed.status_code == 200
    assert refreshed.get_json()["cache_hit"] is False
    assert refreshed.get_json()["count"] == 2
