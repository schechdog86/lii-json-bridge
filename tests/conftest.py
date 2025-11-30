import pytest
import os
from pathlib import Path
from app import app, FILES_DIR

@pytest.fixture
def client():
    """Flask test client fixture"""
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

@pytest.fixture
def test_token():
    """Test token fixture"""
    return "test-token-123"

@pytest.fixture(autouse=True)
def setup_test_env(test_token):
    """Setup test environment variables"""
    old_token = os.environ.get('TOKEN')
    old_port = os.environ.get('PORT')

    os.environ['TOKEN'] = test_token
    os.environ['PORT'] = '5000'

    # Clean up any existing test files
    if FILES_DIR.exists():
        for file in FILES_DIR.rglob('*'):
            if file.is_file():
                file.unlink()

    yield

    # Restore environment
    if old_token is not None:
        os.environ['TOKEN'] = old_token
    elif 'TOKEN' in os.environ:
        del os.environ['TOKEN']

    if old_port is not None:
        os.environ['PORT'] = old_port
    elif 'PORT' in os.environ:
        del os.environ['PORT']

    # Clean up test files
    if FILES_DIR.exists():
        for file in FILES_DIR.rglob('*'):
            if file.is_file():
                file.unlink()
