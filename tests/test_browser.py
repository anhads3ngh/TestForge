import pytest
from playwright.sync_api import expect


@pytest.mark.parametrize(
    "amount,message,savings",
    [
        (1200, "complete", "12.00"),
        (10001, "declined", "0.00"),
        (25, "complete", "0.25"),
    ],
    ids=["success", "overdraft", "small-change"],
)
def test_transfer_feedback(browser, url, amount, message, savings):
    page = browser.new_page()
    try:
        page.goto(url)
        expect(page.locator("#balances")).to_contain_text("Checking $100.00")
        page.get_by_label("Amount in cents").fill(str(amount))
        page.get_by_role("button").click()
        expect(page.get_by_role("status")).to_have_text("Transfer " + message)
        expect(page.locator("#balances")).to_contain_text(
            "Savings $" + savings, timeout=1500
        )
    finally:
        page.close()
