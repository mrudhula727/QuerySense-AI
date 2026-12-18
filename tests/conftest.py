"""Pytest fixtures for QuerySense AI."""

import pytest
from app import create_app
from app.config import TestingConfig


@pytest.fixture()
def app():
    """Create a Flask application instance configured for testing."""
    application = create_app(TestingConfig)
    yield application


@pytest.fixture()
def client(app):
    """Provide a Flask test client."""
    return app.test_client()
