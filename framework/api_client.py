from typing import Any

from httpx import Response


class UsersApi:
    """Thin API client so tests express intent, not raw HTTP details."""

    def __init__(self, client: Any, base_path: str = "/api/v1/users") -> None:
        self._client = client
        self._base_path = base_path

    def create(self, payload: dict[str, Any]) -> Response:
        return self._client.post(self._base_path, json=payload)

    def get(self, user_id: int) -> Response:
        return self._client.get(f"{self._base_path}/{user_id}")

    def list(self) -> Response:
        return self._client.get(self._base_path)

    def delete(self, user_id: int) -> Response:
        return self._client.delete(f"{self._base_path}/{user_id}")


class OrdersApi:
    def __init__(self, client: Any, base_path: str = "/api/v1/orders") -> None:
        self._client = client
        self._base_path = base_path

    def create(self, payload: dict[str, Any]) -> Response:
        return self._client.post(self._base_path, json=payload)

    def get(self, order_id: int) -> Response:
        return self._client.get(f"{self._base_path}/{order_id}")

    def list(self) -> Response:
        return self._client.get(self._base_path)

    def pay(self, order_id: int, payload: dict[str, Any]) -> Response:
        return self._client.post(f"{self._base_path}/{order_id}/pay", json=payload)
