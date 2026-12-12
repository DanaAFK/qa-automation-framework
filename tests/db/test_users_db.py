import allure
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.config import get_settings
from app.models import UserModel
from framework.api_client import UsersApi
from framework.data_factory import user_payload

pytestmark = [
    pytest.mark.db,
    pytest.mark.regression,
    pytest.mark.skipif(not get_settings().database_url, reason="DATABASE_URL is not configured"),
]


@allure.feature("Users database")
@allure.story("Persistence")
@allure.title("A created user is stored in PostgreSQL")
def test_created_user_is_persisted(client, users_api: UsersApi) -> None:
    payload = user_payload()

    with allure.step("Create a user through the API"):
        created = users_api.create(payload).json()

    with (
        allure.step("Read the row directly from the database"),
        client.app.state.session_factory() as session,
    ):
        row = session.scalar(select(UserModel).where(UserModel.id == created["id"]))

    assert row is not None
    assert row.name == payload["name"]
    assert row.username == payload["username"]
    assert row.email == payload["email"]
    assert row.created_at is not None


@allure.feature("Users database")
@allure.story("Constraints")
@allure.title("The database rejects a duplicate email")
def test_email_unique_constraint(client) -> None:
    with (
        allure.step("Insert the first row"),
        client.app.state.session_factory() as session,
    ):
        session.add(UserModel(name="First", username="first_user", email="duplicate@example.com"))
        session.commit()

    with (
        allure.step("Try to insert the same email"),
        client.app.state.session_factory() as session,
    ):
        session.add(UserModel(name="Second", username="second_user", email="duplicate@example.com"))
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()


@allure.feature("Users database")
@allure.story("Deletion")
@allure.title("Deleting a user removes the row")
def test_delete_removes_database_row(client, users_api: UsersApi) -> None:
    created = users_api.create(user_payload()).json()

    with allure.step("Delete the user through the API"):
        response = users_api.delete(created["id"])

    with (
        allure.step("Verify the row is gone"),
        client.app.state.session_factory() as session,
    ):
        row = session.get(UserModel, created["id"])

    assert response.status_code == 204
    assert row is None


@allure.feature("Users database")
@allure.story("Ordering")
@allure.title("Users are read in insertion order")
def test_users_are_ordered_by_id(client, users_api: UsersApi) -> None:
    first = users_api.create(user_payload()).json()
    second = users_api.create(user_payload()).json()

    with client.app.state.session_factory() as session:
        rows = session.scalars(select(UserModel).order_by(UserModel.id)).all()

    assert [row.id for row in rows] == [first["id"], second["id"]]
