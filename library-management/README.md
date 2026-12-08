# Library Management System (LMS)

A small Flask REST API for tracking books, members, and loans. Data is stored
**in memory** (plain Python objects, no database) and is reset every time the
app restarts — this project is meant to run before you've covered databases.

## Prerequisites

- Python 3.12 or newer
- Docker Desktop (Windows/macOS) or Docker Engine (Linux), checked with `docker --version`
- Install dependencies: `pip install -r requirements.txt`
- For the E2E tests: `pip install -r requirements-e2e.txt` and `python -m playwright install chromium`
- Free ports: 5000 (or set `E2E_BASE_URL` to use another

## Setup

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

The API runs at `http://127.0.0.1:5000`.

## Web UI

Open `http://127.0.0.1:5000/` in a browser for a basic HTML front end (plain
forms and tables, no JavaScript) to add/delete books and members, and check
books in/out:

| Page | Path |
|---|---|
| Home | `/` |
| Books | `/ui/books` |
| Members | `/ui/members` |
| Loans | `/ui/loans` |

This UI is separate from the JSON API below — it's there so you can see the
app working without a REST client, and calls the same in-memory store.

## Entities

- **Book**: `id, title, author, isbn, total_copies, available_copies`
- **Member**: `id, name, email, membership_date`
- **Loan**: `id, book_id, member_id, loan_date, due_date, return_date`

## JSON API Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/books` | List all books |
| POST | `/books` | Create a book |
| GET | `/books/<id>` | Get one book |
| PUT | `/books/<id>` | Update a book |
| DELETE | `/books/<id>` | Delete a book |
| GET | `/members` | List all members |
| POST | `/members` | Create a member |
| GET | `/members/<id>` | Get one member |
| PUT | `/members/<id>` | Update a member |
| DELETE | `/members/<id>` | Delete a member |
| POST | `/loans` | Check out a book (`book_id`, `member_id`) Returns 201 with the loan. Returns 400 if either ID is missing or not an integer, or if no copies are available. Returns 404 if the book or member does not exist. A rejected request changes no data. |
| PUT | `/loans/<id>/return` | Return a loaned book |
| POST | `/loans/<id>/reminder` | Request an overdue reminder. Returns 200 with `loan_id` and `notified`. Returns 400 if the loan has been returned or its due date is today or later. Returns 404 if the loan, member, or book does not exist. |
| GET | `/loans?member_id=&book_id=&status=` | Filter loans by member, book, and history status (`all`, `active`, or `returned`); invalid filters return 400 |

Reminders are requested through the endpoint; they are not sent automatically.
An overdue, unreturned loan triggers a notification to the member's email address
with the subject `[City Library] Overdue reminder` and a message containing their
name, book title, and due date. If the service returns `False`, the endpoint still
returns 200 with `notified: false`. Sending a reminder does not change the loan,
book availability, or member record. Repeated valid requests attempt another send.

The provided `notification_service.py` sits beside `run.py` and simulates delivery
in memory without sending email or making network calls. The customization adds
`[City Library]` to subjects that do not already have that prefix. Its
`send_notification(recipient, subject, message) -> bool` interface is unchanged.

## Tests

```bash
python -m pytest
```

`tests/test_a3_nicholas.py` covers the home, book, and member pages, plus the
overdue reminder success path. A stub returns `True` to check the response and
unchanged application records. A mock checks the exact recipient, subject,
message, and call count, as well as the response and unchanged records. Both
replace `app.routes.loans.send_notification`, so the simulator is not called.

## End-to-end tests

Run these commands from `library-management` with the virtual environment active:

```bash
python -m pip install -r requirements-e2e.txt
python -m playwright install chromium
```

Start the application in one terminal:

```bash
python -m flask --app run:app run --host=127.0.0.1 --port=5000
```

Run the browser tests from a second terminal:

```bash
python -m pytest tests/e2e -v --headed
```

The tests use a live HTTP server and Chromium. They use unique record names and
create their own data through the UI. The book test deletes its book after use.
Invalid-input scenarios check the browser's existing form validation and that no
record appears after reloading the page.

| Member | Scenario | Expected result |
|---|---|---|
| Nicholas | Create a two-copy book, reload, then delete it | Book appears with two available copies, survives reload, and stays absent after deletion |
| Nicholas | Submit member registration with an invalid email | Browser shows validation feedback and no member is saved |
| Calvin | Create a book and member, check out the book, then return it | Loan and due date appear; availability falls on checkout and is restored on return |
| Calvin | Submit a book with zero total copies | Browser rejects the minimum-value violation and no book is saved |

Nicholas's scenarios are in `tests/e2e/test_a4_nicholas.py`. Calvin's scenarios
are in `tests/e2e/test_a4_calvin.py`.
The default `python -m pytest` run excludes the `e2e` directory so the existing
unit-test CI job does not require a live server. Passing `tests/e2e` explicitly
runs the browser tests.

If port 5000 is occupied, use port 5001 for the server and set the test URL:

```bash
E2E_BASE_URL=http://127.0.0.1:5001 python -m pytest tests/e2e -v --headed
```

On PowerShell, set `$env:E2E_BASE_URL = "http://127.0.0.1:5001"` before the pytest
command. Use `--video=on --output=test-results/local` to save browser videos;
the submission also needs a short screen recording showing browser automation
and the terminal results together.

## Docker

Install and start Docker Desktop, or Docker Engine on Linux. Check it with
`docker --version` and `docker info`. Build from `library-management`:

```bash
docker build -t cisc327-a4 .
docker run --rm --name cisc327-a4 -p 5000:5000 cisc327-a4
```

Flask listens on `0.0.0.0:5000` inside the container. Open
`http://127.0.0.1:5000/` on the host. Stop local Flask before using the same host
port for Docker. If port 5000 is occupied by another application, publish port
5001 instead with `-p 127.0.0.1:5001:5000` and use the test URL shown above.

Run the same E2E command from a second terminal on the host. Playwright and
Chromium run on the host; the application runs inside Docker. Capture build
output, the running container (`docker ps`), an HTTP response
(`curl -i http://127.0.0.1:5000/`), and terminal test results. Compare all four
scenarios locally and against Docker after both members' tests are merged.

Stop the named container from another terminal:

```bash
docker stop cisc327-a4
```

The container has no persistent storage. All books, members, loans, reservations,
and simulated notifications disappear when it stops. No database, volumes, or
Docker Compose are needed.

The image is published at https://hub.docker.com/r/calvindang128/cisc327-a4 (public). To republish after changes:

```bash
docker login
docker tag cisc327-a4 calvindang128/cisc327-a4:latest
docker push calvindang128/cisc327-a4:latest
```
To run the published image without building anything:

```bash
docker run --rm --name cisc327-a4 -p 5000:5000 calvindang128/cisc327-a4:latest
```

Include the public repository link and the image tag in the report. Both members
must contribute to Docker and independently build and run the image. If the TA's
machine uses a different architecture, publish both platforms with:

```bash
docker buildx build --platform linux/amd64,linux/arm64 -t YOUR_USERNAME/cisc327-a4:latest --push .
```

### Published images and verification

- Nicholas: [nichho/cisc327-a4](https://hub.docker.com/r/nichho/cisc327-a4), tag `latest` (Linux ARM64 and AMD64).
- Calvin: [calvindang128/cisc327-a4](https://hub.docker.com/r/calvindang128/cisc327-a4), tag `latest`.

To download and run Nicholas's published image on host port 5001:

```bash
docker pull nichho/cisc327-a4:latest
docker run --rm --name cisc327-a4 -p 127.0.0.1:5001:5000 nichho/cisc327-a4:latest
```

Nicholas built and ran the final application from main commit `82036ea` on
macOS ARM64 on December 7, 2026. All four unchanged E2E tests passed against
local Flask and the Docker container. The container's home page returned HTTP
200, and the container was stopped after verification. Local Flask used host
port 5012 and Docker used host port 5013; both runs set `E2E_BASE_URL` to the
corresponding URL. Docker still listens on port 5000 inside the container.
