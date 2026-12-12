"""Capture a screenshot of the orders UI with demo data."""

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "docs" / "assets" / "orders-ui.png"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _wait_for_server(base_url: str) -> None:
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        try:
            if httpx.get(f"{base_url}/health", timeout=1).is_success:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.2)
    raise RuntimeError("Server did not start")


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    port = _free_port()
    environment = os.environ.copy()
    environment.update(
        {
            "DATABASE_URL": "",
            "RABBITMQ_URL": "",
            "WIREMOCK_URL": "",
            "ENVIRONMENT": "screenshot",
        }
    )
    server = subprocess.Popen(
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
        cwd=ROOT,
        env=environment,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    base_url = f"http://127.0.0.1:{port}"

    try:
        _wait_for_server(base_url)
        user = httpx.post(
            f"{base_url}/api/v1/users",
            json={
                "name": "Dana QA",
                "username": "dana_qa",
                "email": "dana.qa@example.com",
            },
            timeout=5,
        ).json()

        paid = httpx.post(
            f"{base_url}/api/v1/orders",
            json={"user_id": user["id"], "amount": 1499, "currency": "USD"},
            timeout=5,
        ).json()
        httpx.post(
            f"{base_url}/api/v1/orders/{paid['id']}/pay",
            json={"scenario": "success"},
            timeout=5,
        )
        httpx.post(
            f"{base_url}/api/v1/orders",
            json={"user_id": user["id"], "amount": 2599, "currency": "USD"},
            timeout=5,
        )

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 820})
            page.goto(f"{base_url}/ui")
            page.screenshot(path=str(OUTPUT), full_page=True)
            browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()

    print(f"Saved {OUTPUT}")


if __name__ == "__main__":
    main()
