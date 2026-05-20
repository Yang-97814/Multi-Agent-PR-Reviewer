"""Pytest configuration and fixtures."""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from app.core.database import Base
from app.db import get_db
from app.main import app


TEST_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db_session():
    """Create a fresh database for each test."""
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    """Create a test client with database override."""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def sample_diff():
    """Sample diff content for testing."""
    return (
        "## src/auth.py\n"
        "```diff\n"
        "--- a/src/auth.py\n"
        "+++ b/src/auth.py\n"
        "@@ -1,5 +1,8 @@\n"
        ' """Authentication module."""\n'
        "+API_KEY = 'secret123'\n"
        "+\n"
        " def login(username, password):\n"
        '-    return True\n'
        '+    query = f\"SELECT * FROM users WHERE name=\'{username}\'\"\n'
        '+    return query\n'
        "```\n"
        "\n"
        "## src/utils.py\n"
        "```diff\n"
        "--- a/src/utils.py\n"
        "+++ b/src/utils.py\n"
        "@@ -5,6 +5,10 @@\n"
        " def process():\n"
        '-    pass\n'
        '+    for i in range(1000):\n'
        '+        for j in range(1000):\n'
        '+            print(i, j)\n'
        '+    return None\n'
        "```\n"
    )


@pytest.fixture
def mock_pr_info():
    """Mock PR info from GitHub."""
    return {
        "title": "Add authentication module",
        "number": 42,
        "state": "open",
        "additions": 150,
        "deletions": 20,
        "changed_files": [
            {"filename": "src/auth.py", "status": "added", "additions": 50, "deletions": 0},
            {"filename": "src/utils.py", "status": "modified", "additions": 100, "deletions": 20},
        ],
        "diff_content": "mock diff content",
        "body": "This PR adds authentication",
        "user_login": "testuser",
        "userAvatarUrl": "https://example.com/avatar.png",
    }
