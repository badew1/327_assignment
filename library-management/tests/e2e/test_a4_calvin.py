"""CISC-327 A4 - end-to-end tests (Calvin): workflows 3 and 4.

Workflow 3: check out a book and return it (success path)
Workflow 4: check out a book ID that does not exist (boundary case)

These drive a real browser against a running server. Start the app first
(`python run.py`) or point BASE_URL at the container. If no server is
reachable the whole module is skipped so normal `pytest` runs don't fail.
"""
import os
import re
import urllib.request
import uuid

import pytest
from playwright.sync_api import expect

BASE_URL = os.environ.get("BASE_URL", "http://localhost:5000").rstrip("/")


def _server_is_up():
    try:
        urllib.request.urlopen(BASE_URL + "/", timeout=2)
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(
    not _server_is_up(), reason=f"no server reachable at {BASE_URL}"
)


# ---------- helpers ----------

def _unique(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def _book_row(page, book_id):
    return page.locator(f"xpath=//tr[td[1][normalize-space()='{book_id}']]")


def _loan_row(page, book_id, member_id):
    return page.locator(
        f"xpath=//tr[td[2][normalize-space()='{book_id}'] "
        f"and td[3][normalize-space()='{member_id}']]"
    )


def _add_book(page, title, copies="1"):
    """Add a book through the real form and return its ID read from the page."""
    page.goto(f"{BASE_URL}/ui/books")
    page.get_by_label("Title").fill(title)
    page.get_by_label("Author").fill("E2E Author")
    page.get_by_label("ISBN").fill(_unique("isbn"))
    page.get_by_label("Total Copies").fill(copies)
    page.get_by_role("button", name="Add Book").click()
    row = page.locator("tr", has_text=title)
    expect(row).to_have_count(1)
    return row.locator("td").first.inner_text().strip()


def _add_member(page, name):
    """Add a member through the real form and return their ID."""
    page.goto(f"{BASE_URL}/ui/members")
    page.get_by_label("Name").fill(name)
    page.get_by_label("Email").fill(f"{_unique('m')}@example.com")
    page.get_by_role("button", name="Add Member").click()
    row = page.locator("tr", has_text=name)
    expect(row).to_have_count(1)
    return row.locator("td").first.inner_text().strip()


def _check_out(page, book_id, member_id):
    page.goto(f"{BASE_URL}/ui/loans")
    page.get_by_label("Book ID").fill(str(book_id))
    page.get_by_label("Member ID").fill(str(member_id))
    page.get_by_role("button", name="Check Out").click()


# ---------- workflow 3: check out and return ----------

def test_checkout_and_return_book_updates_loan_and_availability(page):
    book_id = _add_book(page, _unique("Checkout Book"))
    member_id = _add_member(page, _unique("Checkout Member"))

    # check out
    _check_out(page, book_id, member_id)
    loan = _loan_row(page, book_id, member_id)
    expect(loan).to_have_count(1)
    expect(loan.locator("td").nth(5)).to_have_text("-")       # not returned yet
    expect(loan.get_by_role("button", name="Return")).to_be_visible()

    page.goto(f"{BASE_URL}/ui/books")
    expect(_book_row(page, book_id).locator("td").nth(5)).to_have_text("0")

    # return
    page.goto(f"{BASE_URL}/ui/loans")
    _loan_row(page, book_id, member_id).get_by_role("button", name="Return").click()

    page.goto(f"{BASE_URL}/ui/loans")
    loan = _loan_row(page, book_id, member_id)
    expect(loan.locator("td").nth(5)).to_have_text(re.compile(r"^\d{4}-\d{2}-\d{2}$"))
    expect(loan.get_by_role("button", name="Return")).to_have_count(0)

    page.goto(f"{BASE_URL}/ui/books")
    expect(_book_row(page, book_id).locator("td").nth(5)).to_have_text("1")


# ---------- workflow 4: nonexistent book ID ----------

def test_checkout_of_unknown_book_id_creates_no_loan(page):
    book_id = _add_book(page, _unique("Bystander Book"))
    member_id = _add_member(page, _unique("Bystander Member"))

    page.goto(f"{BASE_URL}/ui/loans")
    rows_before = page.locator("tr:has(td)").count()

    _check_out(page, "999999", member_id)

    expect(page).to_have_url(re.compile(r".*/ui/loans$"))
    expect(page.locator("tr:has(td)")).to_have_count(rows_before)
    expect(_loan_row(page, "999999", member_id)).to_have_count(0)

    # an unrelated book is untouched
    page.goto(f"{BASE_URL}/ui/books")
    expect(_book_row(page, book_id).locator("td").nth(5)).to_have_text("1")