import allure
import pytest

from app.main import app

pytestmark = [pytest.mark.api, pytest.mark.smoke]


@allure.feature("Health")
@allure.story("Service availability")
@allure.title("Health endpoint reports ok")
def test_health_returns_ok(client) -> None:
    with allure.step("Call GET /health"):
        response = client.get("/health")

    with allure.step("Verify status code and payload"):
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"
        assert body["service"] == app.title
