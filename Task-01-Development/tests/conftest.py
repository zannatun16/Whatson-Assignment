import re

import pytest
from werkzeug.security import generate_password_hash

from enquiries import create_app

PASSWORD = "test-only-password"
HASH = generate_password_hash(PASSWORD, method="pbkdf2:sha256:1000")  # Fast hash, for tests only.
VALID = {
    "name": "Test Person", "email": "test@company.example", "company": "Test Ltd",
    "service": "AI chatbot", "message": "How much would a chatbot cost for our shop?",
}


class Browser:
    """A test client that reads the CSRF token from the page, as a real browser would."""

    def __init__(self, app):
        self.client = app.test_client()

    def get(self, url):
        return self.client.get(url)

    def post(self, url, data=None, page=None, **kwargs):
        html = self.client.get(page or url).get_data(as_text=True)
        token = re.search(r'name="csrf" value="([^"]+)"', html).group(1)
        return self.client.post(url, data={"csrf": token, **(data or {})}, **kwargs)

    def login(self):
        response = self.post("/admin/login", {"username": "admin", "password": PASSWORD})
        assert response.status_code == 302
        return self


@pytest.fixture
def make_app(tmp_path):
    def make(**config):
        return create_app({
            "TESTING": True, "SECRET_KEY": "test", "ADMIN_PASSWORD_HASH": HASH,
            "DATABASE": str(tmp_path / "test.db"), "AI_TIMEOUT": 2, **config,
        })
    return make


@pytest.fixture
def app(make_app):
    return make_app()


@pytest.fixture
def visitor(app):
    return Browser(app)


@pytest.fixture
def staff(app):
    """A logged-in admin, with one enquiry already in the database (id 1)."""
    Browser(app).post("/", VALID)
    return Browser(app).login()
