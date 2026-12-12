import allure
import pytest

pytestmark = [pytest.mark.api, pytest.mark.contract]


@allure.feature("API contract")
@allure.story("OpenAPI schema")
@allure.title("OpenAPI exposes health and users endpoints")
def test_openapi_contains_public_endpoints(client) -> None:
    with allure.step("Fetch the generated OpenAPI schema"):
        response = client.get("/openapi.json")

    with allure.step("Verify the public paths"):
        assert response.status_code == 200
        paths = response.json()["paths"]
        assert "/health" in paths
        assert "/api/v1/users" in paths
        assert "/api/v1/users/{user_id}" in paths
        assert "/api/v1/orders" in paths
        assert "/api/v1/orders/{order_id}" in paths
        assert "/api/v1/orders/{order_id}/pay" in paths
        assert "/ui" in paths


@allure.feature("API contract")
@allure.story("OpenAPI schema")
@allure.title("User creation schema requires name, username and email")
def test_user_create_schema_contract(client) -> None:
    schema = client.get("/openapi.json").json()
    user_create = schema["components"]["schemas"]["UserCreate"]

    assert set(user_create["required"]) == {"name", "username", "email"}
    assert user_create["properties"]["email"]["format"] == "email"
