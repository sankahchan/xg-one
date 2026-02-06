def test_create_and_list_users(client, auth_headers):
    create = client.post(
        "/api/v1/users",
        headers=auth_headers,
        json={
            "username": "user01",
            "email": "u1@example.com",
            "status": "active",
            "quota_bytes": 1000,
            "used_bytes": 0,
            "tags": ["trial"],
        },
    )
    assert create.status_code == 201

    listed = client.get("/api/v1/users", headers=auth_headers)
    assert listed.status_code == 200
    payload = listed.json()
    assert payload["total"] >= 1
    usernames = [item["username"] for item in payload["items"]]
    assert "user01" in usernames
