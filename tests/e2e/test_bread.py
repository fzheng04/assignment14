import pytest
from uuid import uuid4
from playwright.sync_api import expect

BASE_URL = "http://localhost:8000"


def login(page):
    suffix = uuid4().hex[:10]

    username = f"user_{suffix}"
    email = f"{suffix}@example.com"
    password = "SecurePassword123!"

    response = page.request.post(
        f"{BASE_URL}/register",
        data={
            "username": username,
            "email": email,
            "password": password,
        },
    )

    assert response.status == 201

    page.goto(f"{BASE_URL}/login")

    page.fill("#email", email)
    page.fill("#password", password)
    page.click("#login-form button[type='submit']")

    expect(page.locator("#message")).to_have_text(
        "Login successful!"
    )

    page.click("#dashboard-link")

    expect(page.locator("h1")).to_have_text(
        "Calculation Dashboard"
    )

    expect(page.locator("#user-info")).to_have_text(
        f"Welcome, {username}"
    )

def add_calculation(page, a=10, b=5, operation="add"):
    page.fill("#a", str(a))
    page.fill("#b", str(b))
    page.select_option("#type", operation)
    page.click("#save-button")

    expect(page.locator("#message")).to_have_text(
        "Calculation added successfully!"
    )

    expect(
        page.locator("#calculation-list tr")
    ).to_have_count(1)


@pytest.mark.e2e
def test_add_calculation(page, fastapi_server):
    login(page)

    add_calculation(page)

    row = page.locator("#calculation-list tr")

    expect(row.locator("td").nth(1)).to_have_text("10")
    expect(row.locator("td").nth(2)).to_have_text("add")
    expect(row.locator("td").nth(3)).to_have_text("5")
    expect(row.locator("td").nth(4)).to_have_text("15")


@pytest.mark.e2e
def test_browse_calculations(page, fastapi_server):
    login(page)

    add_calculation(page)

    page.fill("#a", "20")
    page.fill("#b", "5")
    page.select_option("#type", "multiply")
    page.click("#save-button")

    expect(
        page.locator("#calculation-list tr")
    ).to_have_count(2)

    page.reload()

    expect(
        page.locator("#calculation-list tr")
    ).to_have_count(2)




@pytest.mark.e2e
def test_read_calculation(page, fastapi_server):
    login(page)

    add_calculation(page)

    page.get_by_role("button", name="View", exact=True).click()

    details = page.locator("#calculation-details")

    expect(details).to_contain_text("First Number: 10")
    expect(details).to_contain_text("Operation: add")
    expect(details).to_contain_text("Second Number: 5")
    expect(details).to_contain_text("Result: 15")


@pytest.mark.e2e
def test_edit_calculation(page, fastapi_server):
    login(page)

    add_calculation(page)

    page.get_by_role("button", name="Edit", exact=True).click()

    expect(page.locator("#form-title")).to_have_text(
        "Edit Calculation"
    )

    expect(page.locator("#a")).to_have_value("10")
    expect(page.locator("#b")).to_have_value("5")

    page.fill("#a", "20")
    page.select_option("#type", "multiply")

    page.click("#save-button")

    expect(page.locator("#message")).to_have_text(
        "Calculation updated successfully!"
    )

    row = page.locator("#calculation-list tr")

    expect(row.locator("td").nth(4)).to_have_text("100")

    page.reload()

    expect(
        page.locator("#calculation-list tr td").nth(4)
    ).to_have_text("100")



@pytest.mark.e2e
def test_delete_calculation(page, fastapi_server):
    login(page)

    add_calculation(page)

    page.get_by_role(
        "button", name="Delete", exact=True
    ).click()

    expect(page.locator("#message")).to_have_text(
        "Calculation deleted successfully!"
    )

    expect(
        page.locator("#calculation-list tr")
    ).to_have_count(0)

    page.reload()

    expect(page.locator("#user-info")).to_contain_text(
        "Welcome,"
    )

    page.click("button:text-is('Refresh')")

    # Verify the deletion persisted through the API.
    token = page.evaluate(
        "localStorage.getItem('access_token')"
    )

    response = page.request.get(
        f"{BASE_URL}/calculations",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status == 200
    assert response.json() == []



    
@pytest.mark.e2e
def test_empty_inputs(page, fastapi_server):
    login(page)

    page.click("#save-button")

    expect(page.locator("#message")).to_have_text(
        "Please enter two valid numbers."
    )

    expect(
        page.locator("#calculation-list tr")
    ).to_have_count(0)


@pytest.mark.e2e
def test_division_by_zero(page, fastapi_server):
    login(page)

    page.fill("#a", "10")
    page.fill("#b", "0")
    page.select_option("#type", "divide")

    page.click("#save-button")

    expect(page.locator("#message")).to_have_text(
        "Cannot divide by zero."
    )

    expect(
        page.locator("#calculation-list tr")
    ).to_have_count(0)

@pytest.mark.e2e
def test_invalid_operation(page, fastapi_server):
    login(page)

    page.fill("#a", "10")
    page.fill("#b", "5")

    page.evaluate("""
        const select = document.getElementById("type");
        const option = document.createElement("option");

        option.value = "invalid";
        option.textContent = "Invalid";

        select.appendChild(option);
        select.value = "invalid";
    """)

    page.click("#save-button")

    expect(page.locator("#message")).to_have_text(
        "Invalid operation."
    )

    expect(
        page.locator("#calculation-list tr")
    ).to_have_count(0)


@pytest.mark.e2e
def test_unauthorized_dashboard(page, fastapi_server):
    page.goto(f"{BASE_URL}/dashboard")

    expect(page).to_have_url(f"{BASE_URL}/login")


@pytest.mark.e2e
def test_invalid_jwt(page, fastapi_server):
    page.goto(f"{BASE_URL}/login")

    page.evaluate("""
        localStorage.setItem(
            "access_token", "invalid-token"
        )
    """)

    page.goto(f"{BASE_URL}/dashboard")

    expect(page).to_have_url(f"{BASE_URL}/login")

    assert page.evaluate(
        "localStorage.getItem('access_token')"
    ) is None


@pytest.mark.e2e
def test_logout(page, fastapi_server):
    login(page)

    page.click("#logout")

    expect(page).to_have_url(f"{BASE_URL}/login")

    assert page.evaluate(
        "localStorage.getItem('access_token')"
    ) is None

    page.goto(f"{BASE_URL}/dashboard")

    expect(page).to_have_url(f"{BASE_URL}/login")


@pytest.mark.e2e
def test_user_isolation(page, fastapi_server):
    login(page)

    add_calculation(page)

    page.click("#logout")

    login(page)

    expect(
        page.locator("#calculation-list tr")
    ).to_have_count(0)

    token = page.evaluate(
        "localStorage.getItem('access_token')"
    )

    response = page.request.get(
        f"{BASE_URL}/calculations",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status == 200
    assert response.json() == []


@pytest.mark.e2e
def test_server_error(page, fastapi_server):
    login(page)

    page.route(
        "**/calculations",
        lambda route: route.fulfill(
            status=500,
            content_type="application/json",
            body='{"error": "Internal Server Error"}',
        ),
    )

    page.fill("#a", "10")
    page.fill("#b", "5")
    page.click("#save-button")

    expect(page.locator("#message")).to_have_text(
        "Internal Server Error"
    )