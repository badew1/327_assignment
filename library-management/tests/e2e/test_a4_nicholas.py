from uuid import uuid4

from playwright.sync_api import expect


def test_create_and_delete_book(page, app_url):
    title = f"A4 Book {uuid4().hex[:10]}"
    page.goto(app_url)
    page.get_by_role("link", name="Manage Books", exact=True).click()
    page.get_by_label("Title", exact=True).fill(title)
    page.get_by_label("Author", exact=True).fill("Ursula K. Le Guin")
    page.get_by_label("ISBN", exact=True).fill(uuid4().hex)
    page.get_by_label("Total Copies", exact=True).fill("2")
    page.get_by_role("button", name="Add Book", exact=True).click()

    row = page.get_by_role("row").filter(
        has=page.get_by_role("cell", name=title, exact=True)
    )
    try:
        expect(row).to_be_visible()
        expect(row.get_by_role("cell").nth(2)).to_have_text("Ursula K. Le Guin")
        expect(row.get_by_role("cell").nth(4)).to_have_text("2")
        expect(row.get_by_role("cell").nth(5)).to_have_text("2")
        page.reload()
        expect(row).to_be_visible()

        row.get_by_role("button", name="Delete", exact=True).click()
        expect(row).to_have_count(0)
        page.reload()
        expect(row).to_have_count(0)
    finally:
        page.goto(f"{app_url}/ui/books")
        if row.count():
            row.get_by_role("button", name="Delete", exact=True).click()


def test_member_form_rejects_invalid_email(page, app_url):
    name = f"A4 Member {uuid4().hex[:10]}"
    page.goto(app_url)
    page.get_by_role("link", name="Manage Members", exact=True).click()
    page.get_by_label("Name", exact=True).fill(name)
    email = page.get_by_label("Email", exact=True)
    email.fill("not-an-email")
    page.get_by_role("button", name="Add Member", exact=True).click()

    expect(email).to_be_focused()
    assert email.evaluate("input => input.validity.typeMismatch")
    assert email.evaluate("input => input.validationMessage")
    expect(page.get_by_role("heading", name="Members", exact=True)).to_be_visible()
    row = page.get_by_role("row").filter(
        has=page.get_by_role("cell", name=name, exact=True)
    )
    expect(row).to_have_count(0)
    page.reload()
    expect(row).to_have_count(0)
