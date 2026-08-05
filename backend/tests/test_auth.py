def test_register_login_and_me(client):
    register = client.post(
        "/api/v1/auth/register",
        json={"email": "test@example.com", "password": "password123", "full_name": "Test User"},
    )
    assert register.status_code == 201
    assert register.json()["email"] == "test@example.com"

    login = client.post("/api/v1/auth/login", data={"username": "test@example.com", "password": "password123"})
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["full_name"] == "Test User"


def test_demo_login_creates_account(client):
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "demo@petscan.ai", "password": "DemoPassword123!"},
    )

    assert response.status_code == 200
    token = response.json()["access_token"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert me.status_code == 200
    assert me.json()["email"] == "demo@petscan.ai"


def test_duplicate_registration_returns_structured_error(client):
    payload = {"email": "dupe@example.com", "password": "password123", "full_name": "Dupe"}
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 409
    assert response.json()["error"]["message"] == "Email is already registered"
