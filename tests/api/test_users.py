import allure
import pytest

from framework.api_client import UsersApi
from framework.data_factory import user_payload

pytestmark = pytest.mark.api


@pytest.fixture
def users_api(client) -> UsersApi:
    return UsersApi(client)


@allure.feature("Users API")
@allure.story("Create user")
@allure.title("A valid payload registers a user and returns 201")
def test_create_user(users_api: UsersApi) -> None:
    payload = user_payload()

    with allure.step("POST a valid user payload"):
        response = users_api.create(payload)

    with allure.step("Verify response body and Location header"):
        assert response.status_code == 201, response.text
        body = response.json()
        assert body["name"] == payload["name"]
        assert body["username"] == payload["username"]
        assert body["email"] == payload["email"]
        assert body["id"] > 0
        assert response.headers["Location"] == f"/api/v1/users/{body['id']}"


@allure.feature("Users API")
@allure.story("Read user")
@allure.title("A created user is readable by id")
def test_get_user_by_id(users_api: UsersApi) -> None:
    created = users_api.create(user_payload()).json()

    with allure.step("GET the created user"):
        response = users_api.get(created["id"])

    with allure.step("Verify the stored representation"):
        assert response.status_code == 200
        assert response.json() == created


@allure.feature("Users API")
@allure.story("List users")
@allure.title("The list endpoint is empty before any user is created")
def test_list_users_empty(users_api: UsersApi) -> None:
    response = users_api.list()

    assert response.status_code == 200
    assert response.json() == []


@allure.feature("Users API")
@allure.story("List users")
@allure.title("The list endpoint returns every created user")
def test_list_users(users_api: UsersApi) -> None:
    first = users_api.create(user_payload()).json()
    second = users_api.create(user_payload()).json()

    response = users_api.list()

    assert response.status_code == 200
    assert [user["id"] for user in response.json()] == [first["id"], second["id"]]


@allure.feature("Users API")
@allure.story("Delete user")
@allure.title("A deleted user is no longer available")
def test_delete_user(users_api: UsersApi) -> None:
    created = users_api.create(user_payload()).json()

    with allure.step("DELETE the user"):
        delete_response = users_api.delete(created["id"])
    with allure.step("Verify the user is gone"):
        get_response = users_api.get(created["id"])

    assert delete_response.status_code == 204
    assert get_response.status_code == 404
