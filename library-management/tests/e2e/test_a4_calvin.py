"""CISC-327 A4 - end-to-end tests (Calvin): workflows 3 and 4.

Workflow 3 (success):  create a book and member, check out the book, return it.
Workflow 4 (boundary): submit a book with zero total copies.
"""
import re
from uuid import uuid4

from playwright.sync_api import expect

DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _unique(prefix):
    return f"{prefix} {uuid4().hex[:10]}"


def _row_with_cell(page, text):
    return page.get_by_role("row").filter(
        has=page.get_by_role("cell", name=text, exact=True)
    )


def _book_row(page, book_id):
    return page.locator(f"xpath=//tr[td[1][normalize-space()='{book_id}']]")


def _loan_row(page, book_id, member_id):
    return page.locator(
        f"xpath=//tr[td[2][normalize-space()='{book_id}'] "
        f"and td[3][normalize-space()='{member_id}']]"
    )


def _add_book(page, app_url, title, copies="1"):
    """Add a book through the real form; return its ID read from the page."""
    page.goto(f"{app_url}/ui/books")
    page.get_by_label("Title", exact=True).fill(title)
    page.get_by_label("Author", exact=True).fill("E2E Author")
    page.get_by_label("ISBN", exact=True).fill(uuid4().hex)
    page.get_by_label("Total Copies", exact=True).fill(copies)
    page.get_by_role("button", name="Add Book", exact=True).click()
    row = _row_with_cell(page, title)
    expect(row).to_have_count(1)
    return row.get_by_role("cell").first.inner_text().strip()


def _add_member(page, app_url, name):
    """Add a member through the real form; return their ID."""
    page.goto(f"{app_url}/ui/members")
    page.get_by_label("Name", exact=True).fill(name)
    page.get_by_label("Email", exact=True).fill(f"{uuid4().hex[:10]}@example.com")
    page.get_by_role("button", name="Add Member", exact=True).click()
    row = _row_with_cell(page, name)
    expect(row).to_have_count(1)
    return row.get_by_role("cell").first.inner_text().strip()


def test_checkout_and_return_book(page, app_url):
    book_id = _add_book(page, app_url, _unique("A4 Loan Book"))
    member_id = _add_member(page, app_url, _unique("A4 Loan Member"))

    # check out
    page.goto(f"{app_url}/ui/loans")
    page.get_by_label("Book ID", exact=True).fill(book_id)
    page.get_by_label("Member ID", exact=True).fill(member_id)
    page.get_by_role("button", name="Check Out", exact=True).click()

    loan = _loan_row(page, book_id, member_id)
    expect(loan).to_have_count(1)
    cells = loan.get_by_role("cell")
    expect(cells.nth(3)).to_have_text(DATE)         # loan date
    expect(cells.nth(4)).to_have_text(DATE)         # due date
    expect(cells.nth(5)).to_have_text("-")          # not returned yet
    expect(loan.get_by_role("button", name="Return", exact=True)).to_be_visible()

    page.goto(f"{app_url}/ui/books")
    expect(_book_row(page, book_id).get_by_role("cell").nth(5)).to_have_text("0")

    # return
    page.goto(f"{app_url}/ui/loans")
    loan.get_by_role("button", name="Return", exact=True).click()

    page.goto(f"{app_url}/ui/loans")
    expect(loan.get_by_role("cell").nth(5)).to_have_text(DATE)   # return date set
    expect(loan.get_by_role("button", name="Return", exact=True)).to_have_count(0)

    page.goto(f"{app_url}/ui/books")
    expect(_book_row(page, book_id).get_by_role("cell").nth(5)).to_have_text("1")


def test_book_form_rejects_zero_total_copies(page, app_url):
    title = _unique("A4 Zero Copies")
    page.goto(f"{app_url}/ui/books")
    page.get_by_label("Title", exact=True).fill(title)
    page.get_by_label("Author", exact=True).fill("E2E Author")
    page.get_by_label("ISBN", exact=True).fill(uuid4().hex)
    copies = page.get_by_label("Total Copies", exact=True)
    copies.fill("0")
    page.get_by_role("button", name="Add Book", exact=True).click()

    # the browser blocks the submit and flags the minimum-value violation
    expect(copies).to_be_focused()
    assert copies.evaluate("input => input.validity.rangeUnderflow")
    assert copies.evaluate("input => input.validationMessage")
    expect(page).to_have_url(re.compile(r"/ui/books$"))

    # and nothing was saved
    row = _row_with_cell(page, title)
    expect(row).to_have_count(0)
    page.reload()
    expect(row).to_have_count(0)