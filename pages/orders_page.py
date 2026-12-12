from playwright.sync_api import Locator, Page


class OrdersPage:
    def __init__(self, page: Page, base_url: str) -> None:
        self.page = page
        self.base_url = base_url
        self.user_id_input = page.get_by_test_id("user-id")
        self.amount_input = page.get_by_test_id("amount")
        self.create_button = page.get_by_test_id("create-order")
        self.rows = page.get_by_test_id("order-row")
        self.error = page.get_by_test_id("error")

    def open(self) -> None:
        self.page.goto(f"{self.base_url}/ui")

    def create_order(self, user_id: int, amount: int) -> None:
        self.user_id_input.fill(str(user_id))
        self.amount_input.fill(str(amount))
        self.create_button.click()

    def row(self, order_id: int) -> Locator:
        return self.page.locator(f'[data-testid="order-row"][data-order-id="{order_id}"]')

    def status(self, order_id: int) -> Locator:
        return self.row(order_id).get_by_test_id("order-status")

    def pay(self, order_id: int, scenario: str) -> None:
        self.row(order_id).get_by_test_id(f"scenario-{order_id}").select_option(scenario)
        self.row(order_id).get_by_test_id(f"pay-{order_id}").click()
