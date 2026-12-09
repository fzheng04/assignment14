
import pytest
from uuid import uuid4
from app.models import Calculation

def register_and_login(client):
    suffix = uuid4().hex[:10]

    payload = {
        "username": f"user_{suffix}",
        "email": f"{suffix}@example.com",
        "password": "SecurePassword123!",
    }

    response = client.post("/register", json=payload)
    assert response.status_code == 201

    response = client.post("/login", json={
        "email": payload["email"],
        "password": payload["password"],
    })

    assert response.status_code == 200

    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
def authenticated_client_and_db(client_and_db):
    client, db = client_and_db

    headers = register_and_login(client)
    client.headers.update(headers)

    return client, db


def create_calculation(client):
    response = client.post("/calculations", json={
        "a": 10,
        "b": 5,
        "type": "add",
    })

    assert response.status_code == 201
    return response.json()


def test_create_calculation(authenticated_client_and_db):
    client, db = authenticated_client_and_db

    data = create_calculation(client)

    assert data["a"] == 10
    assert data["b"] == 5
    assert data["type"] == "add"
    assert data["result"] == 15

    saved = db.get(Calculation, data["id"])

    assert saved is not None
    assert saved.result == 15


def test_browse_calculations(authenticated_client_and_db):
    client, _ = authenticated_client_and_db
    data = create_calculation(client)

    response = client.get("/calculations")

    assert response.status_code == 200
    assert data in response.json()


def test_read_calculation(authenticated_client_and_db):
    client, _ = authenticated_client_and_db
    data = create_calculation(client)

    response = client.get(f"/calculations/{data['id']}")

    assert response.status_code == 200
    assert response.json() == data


def test_update_calculation(authenticated_client_and_db):
    client, db = authenticated_client_and_db
    data = create_calculation(client)

    response = client.put(
        f"/calculations/{data['id']}",
        json={
            "a": 20,
            "b": 5,
            "type": "multiply",
        },
    )

    assert response.status_code == 200

    updated = response.json()

    assert updated["id"] == data["id"]
    assert updated["a"] == 20
    assert updated["b"] == 5
    assert updated["type"] == "multiply"
    assert updated["result"] == 100

    db.expire_all()
    saved = db.get(Calculation, data["id"])
    assert saved.result == 100


def test_delete_calculation(authenticated_client_and_db):
    client, db = authenticated_client_and_db
    data = create_calculation(client)

    response = client.delete(
        f"/calculations/{data['id']}"
    )

    assert response.status_code == 204

    response = client.get(
        f"/calculations/{data['id']}"
    )

    assert response.status_code == 404
    db.expire_all()
    assert db.get(Calculation, data["id"]) is None


def test_read_nonexistent_calculation(authenticated_client_and_db):
    client, _ = authenticated_client_and_db

    response = client.get("/calculations/-1")

    assert response.status_code == 404


def test_update_nonexistent_calculation(authenticated_client_and_db):
    client, _ = authenticated_client_and_db

    response = client.put("/calculations/-1", json={
        "a": 10,
        "b": 5,
        "type": "add",
    })

    assert response.status_code == 404


def test_delete_nonexistent_calculation(authenticated_client_and_db):
    client, _ = authenticated_client_and_db

    response = client.delete("/calculations/-1")

    assert response.status_code == 404


@pytest.mark.parametrize("payload", [
    {"a": 10, "b": 0, "type": "divide"},
    {"a": 10, "b": 5, "type": "invalid"},
    {"a": "hello", "b": 5, "type": "add"},
    {"a": 10, "type": "add"},
])
def test_invalid_calculation(authenticated_client_and_db, payload):
    client, _ = authenticated_client_and_db

    response = client.post(
        "/calculations", json=payload
    )

    assert response.status_code == 400
    assert "error" in response.json()


def test_invalid_update(authenticated_client_and_db):
    client, _ = authenticated_client_and_db
    data = create_calculation(client)

    response = client.put(
        f"/calculations/{data['id']}",
        json={
            "a": 10,
            "b": 0,
            "type": "divide",
        },
    )

    assert response.status_code == 400

    response = client.get(
        f"/calculations/{data['id']}"
    )

    assert response.json() == data



@pytest.mark.parametrize("method,url", [
    ("GET", "/calculations"),
    ("GET", "/calculations/1"),
    ("POST", "/calculations"),
    ("PUT", "/calculations/1"),
    ("DELETE", "/calculations/1"),
])
def test_unauthorized_access(client_and_db, method, url):
    client, _ = client_and_db

    response = client.request(
        method,
        url,
        json={"a": 10, "b": 5, "type": "add"},
    )

    assert response.status_code == 401


def test_invalid_token(client_and_db):
    client, _ = client_and_db

    response = client.get(
        "/calculations",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401



def test_user_calculation_isolation(client_and_db):
    client, _ = client_and_db

    user1_headers = register_and_login(client)
    user2_headers = register_and_login(client)

    response = client.post(
        "/calculations",
        json={"a": 10, "b": 5, "type": "add"},
        headers=user1_headers,
    )

    assert response.status_code == 201

    calculation_id = response.json()["id"]

    # User 2 cannot browse User 1's calculations
    response = client.get(
        "/calculations",
        headers=user2_headers,
    )

    assert response.status_code == 200
    assert response.json() == []

    # User 2 cannot read User 1's calculation
    response = client.get(
        f"/calculations/{calculation_id}",
        headers=user2_headers,
    )

    assert response.status_code == 404

    # User 2 cannot edit User 1's calculation
    response = client.put(
        f"/calculations/{calculation_id}",
        json={"a": 20, "b": 5, "type": "multiply"},
        headers=user2_headers,
    )

    assert response.status_code == 404

    # User 2 cannot delete User 1's calculation
    response = client.delete(
        f"/calculations/{calculation_id}",
        headers=user2_headers,
    )

    assert response.status_code == 404

    # User 1 can still access their calculation
    response = client.get(
        f"/calculations/{calculation_id}",
        headers=user1_headers,
    )

    assert response.status_code == 200
    assert response.json()["result"] == 15