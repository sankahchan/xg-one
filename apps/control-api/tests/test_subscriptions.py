def test_subscription_lifecycle(client, auth_headers):
    created_user = client.post(
        "/api/v1/users",
        headers=auth_headers,
        json={
            "username": "sub-user",
            "email": "sub-user@example.com",
            "status": "active",
            "quota_bytes": 1000,
            "used_bytes": 0,
            "tags": ["premium"],
        },
    )
    assert created_user.status_code == 201
    user_id = created_user.json()["id"]

    created_sub = client.post(
        "/api/v1/subscriptions",
        headers=auth_headers,
        json={"user_id": user_id, "formats_enabled": ["v2rayn", "clash"]},
    )
    assert created_sub.status_code == 201
    first_token = created_sub.json()["token"]

    listed = client.get("/api/v1/subscriptions", headers=auth_headers)
    assert listed.status_code == 200
    listed_payload = listed.json()
    matched = [item for item in listed_payload if item["user_id"] == user_id]
    assert matched and matched[0]["token"] == first_token
    assert matched[0]["username"] == "sub-user"
    assert matched[0]["urls"]

    rotated = client.post(
        "/api/v1/subscriptions",
        headers=auth_headers,
        json={"user_id": user_id, "formats_enabled": ["singbox"]},
    )
    assert rotated.status_code == 201
    second_token = rotated.json()["token"]
    assert first_token != second_token

    revoked = client.post(f"/api/v1/subscriptions/{user_id}/revoke", headers=auth_headers)
    assert revoked.status_code == 200

    subscription_view = client.get(f"/api/v1/subscriptions/{second_token}")
    assert subscription_view.status_code == 404

    active_only = client.get("/api/v1/subscriptions?include_revoked=false", headers=auth_headers)
    assert active_only.status_code == 200
    assert not any(item["user_id"] == user_id for item in active_only.json())
