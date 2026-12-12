"""Record a short UI demo video with Playwright."""

import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "docs" / "assets"
VIDEO_DIR = ASSETS / "video-tmp"
OUTPUT = ASSETS / "orders-ui-demo.webm"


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
    ASSETS.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(VIDEO_DIR, ignore_errors=True)
    VIDEO_DIR.mkdir(parents=True)

    port = _free_port()
    environment = os.environ.copy()
    environment.update(
        {
            "DATABASE_URL": "",
            "RABBITMQ_URL": "",
            "WIREMOCK_URL": "",
            "ENVIRONMENT": "demo",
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
                "username": "dana_demo",
                "email": "dana.demo@example.com",
            },
            timeout=5,
        ).json()
        httpx.post(
            f"{base_url}/api/v1/orders",
            json={"user_id": user["id"], "amount": 1499, "currency": "USD"},
            timeout=5,
        )

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            context = browser.new_context(
                record_video_dir=str(VIDEO_DIR),
                viewport={"width": 1280, "height": 720},
            )
            page = context.new_page()
            page.goto(f"{base_url}/ui")
            page.wait_for_timeout(500)

            page.get_by_test_id("amount").fill("3999")
            page.get_by_test_id("create-order").click()
            page.wait_for_load_state("networkidle")

            orders = httpx.get(f"{base_url}/api/v1/orders", timeout=5).json()
            order = orders[-1]
            row = page.locator(f'[data-testid="order-row"][data-order-id="{order["id"]}"]')
            row.get_by_test_id(f"scenario-{order['id']}").select_option("success")
            row.get_by_test_id(f"pay-{order['id']}").click()
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(1000)

            context.close()
            browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()

    videos = list(VIDEO_DIR.glob("*.webm"))
    if not videos:
        raise RuntimeError("Playwright did not produce a video")
    shutil.move(str(videos[0]), OUTPUT)
    shutil.rmtree(VIDEO_DIR, ignore_errors=True)
    print(f"Saved {OUTPUT}")


if __name__ == "__main__":
    main()
