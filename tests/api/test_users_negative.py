import allure
import pytest

from framework.api_client import UsersApi
from framework.data_factory import user_payload

pytestmark = [pytest.mark.api, pytest.mark.regression]


@pytest.fixture
def users_api(client) -> UsersApi:
    return UsersApi(client)


@allure.feature("Users API")
@allure.story("Validation")
@allure.title("A duplicate username is rejected with 409")
def test_duplicate_username_conflict(users_api: UsersApi) -> None:
    payload = user_payload()
    users_api.create(payload)

    with allure.step("POST the same username with another email"):
        response = users_api.create(user_payload(username=payload["username"]))

    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


@allure.feature("Users API")
@allure.story("Validation")
@allure.title("A duplicate email is rejected with 409")
def test_duplicate_email_conflict(users_api: UsersApi) -> None:
    payload = user_payload()
    users_api.create(payload)

    with allure.step("POST the same email with another username"):
        response = users_api.create(user_payload(email=payload["email"]))

    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


@allure.feature("Users API")
@allure.story("Validation")
@allure.title("A malformed email is rejected with 422")
@pytest.mark.parametrize("email", ["not-an-email", "@example.com", "user@"])
def test_invalid_email(users_api: UsersApi, email: str) -> None:
    response = users_api.create(user_payload(email=email))

    assert response.status_code == 422


@allure.feature("Users API")
@allure.story("Validation")
@allure.title("A missing required field is rejected with 422")
def test_missing_required_field(users_api: UsersApi) -> None:
    payload = user_payload()
    payload.pop("username")

    response = users_api.create(payload)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == "username"


@allure.feature("Users API")
@allure.story("Validation")
@allure.title("An invalid username is rejected with 422")
@pytest.mark.parametrize("username", ["ab", "user name", "user@name", "user/name"])
def test_invalid_username(users_api: UsersApi, username: str) -> None:
    response = users_api.create(user_payload(username=username))

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == "username"


@allure.feature("Users API")
@allure.story("Validation")
@allure.title("A too long name is rejected with 422")
def test_name_too_long(users_api: UsersApi) -> None:
    response = users_api.create(user_payload(name="x" * 101))

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == "name"


@allure.feature("Users API")
@allure.story("Read user")
@allure.title("An unknown user id returns 404")
def test_get_unknown_user(users_api: UsersApi) -> None:
    response = users_api.get(999_999)

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"


@allure.feature("Users API")
@allure.story("Delete user")
@allure.title("Deleting an unknown user returns 404")
def test_delete_unknown_user(users_api: UsersApi) -> None:
    response = users_api.delete(999_999)

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"
