import os
import socket
import subprocess
import sys
import time

import httpx
import pytest

from framework.data_factory import user_payload
from pages.orders_page import OrdersPage


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture
def live_server() -> str:
    port = _free_port()
    environment = os.environ.copy()
    environment.update(
        {
            "DATABASE_URL": "",
            "RABBITMQ_URL": "",
            "WIREMOCK_URL": "",
            "ENVIRONMENT": "ui-test",
        }
    )
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        env=environment,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    base_url = f"http://127.0.0.1:{port}"

    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        try:
            if httpx.get(f"{base_url}/health", timeout=1).is_success:
                break
        except httpx.HTTPError:
            pass
        time.sleep(0.2)
    else:
        process.terminate()
        raise RuntimeError("Live server did not start")

    yield base_url

    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()


@pytest.fixture
def seeded_user(live_server: str) -> dict:
    response = httpx.post(
        f"{live_server}/api/v1/users",
        json=user_payload(),
        timeout=5,
    )
    response.raise_for_status()
    return response.json()


@pytest.fixture
def orders_page(page, live_server: str) -> OrdersPage:
    return OrdersPage(page, live_server)
