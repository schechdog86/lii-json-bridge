import pytest
import json
import os
from pathlib import Path
from unittest.mock import patch, MagicMock
from app import app, FILES_DIR

class TestWakeEndpoint:
    """Test the wake/keep-alive endpoint"""

    def test_wake_endpoint_returns_ok(self, client):
        """Test that wake endpoint returns 200 OK"""
        response = client.get('/__wake')
        assert response.status_code == 200
        assert response.get_data(as_text=True) == 'ok'

class TestLIIEndpoint:
    """Test the LII statute fetching endpoint"""

    @patch('app.session.get')
    def test_lii_successful_fetch(self, mock_get, client):
        """Test successful statute fetching"""
        # Mock the Cornell response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = '''
        <html>
        <text><div class="text">
        <div class="section">
        <div class="content">
        <p>Test statute text content.</p>
        </div>
        <div class="sourceCredit">Source info</div>
        </div>
        </div></text>
        </html>
        '''
        mock_get.return_value = mock_response

        response = client.get('/lii/us/15/1.json')
        assert response.status_code == 200

        data = json.loads(response.get_data(as_text=True))
        assert 'citation' in data
        assert 'text' in data
        assert data['citation'] == '15 U.S.C. § 1'
        assert 'Test statute text content' in data['text']

    @patch('app.session.get')
    def test_lii_page_not_found(self, mock_get, client):
        """Test handling of non-existent statute pages"""
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_get.return_value = mock_response

        response = client.get('/lii/us/999/999.json')
        assert response.status_code == 404

        data = json.loads(response.get_data(as_text=True))
        assert 'error' in data
        assert 'Cornell page not found' in data['error']

    @patch('app.session.get')
    def test_lii_text_not_found(self, mock_get, client):
        """Test handling when statute text cannot be extracted"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = '<html><body>No statute text here</body></html>'
        mock_get.return_value = mock_response

        response = client.get('/lii/us/15/1.json')
        assert response.status_code == 502

        data = json.loads(response.get_data(as_text=True))
        assert 'error' in data
        assert 'Could not locate statute text' in data['error']

    @patch('app.session.get')
    def test_lii_fallback_extraction(self, mock_get, client):
        """Test fallback text extraction when HTML structure is different"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = '''
        <html>
        <body>
        Every contract, combination in the form of trust or otherwise, or conspiracy, in restraint of trade or commerce among the several States, or with foreign nations, is declared to be illegal.
        <div class="sourceCredit">Source info</div>
        </body>
        </html>
        '''
        mock_get.return_value = mock_response

        response = client.get('/lii/us/15/1.json')
        assert response.status_code == 200

        data = json.loads(response.get_data(as_text=True))
        assert 'citation' in data
        assert 'text' in data
        assert data['citation'] == '15 U.S.C. § 1'

class TestFileEndpoints:
    """Test file I/O endpoints"""

    def test_upload_file_success(self, client, test_token):
        """Test successful file upload"""
        response = client.put('/files/test.txt',
                            data=b'test content',
                            headers={'X-Token': test_token})
        assert response.status_code == 201

        data = json.loads(response.get_data(as_text=True))
        assert 'message' in data
        assert data['message'] == 'saved'
        assert 'uploads/test.txt' in data['path']

        # Verify file was actually created
        file_path = FILES_DIR / 'test.txt'
        assert file_path.exists()
        assert file_path.read_text() == 'test content'

    def test_upload_file_unauthorized(self, client):
        """Test file upload without proper authentication"""
        response = client.put('/files/test.txt', data=b'test content')
        assert response.status_code == 401

    def test_upload_file_wrong_token(self, client):
        """Test file upload with wrong token"""
        response = client.put('/files/test.txt',
                            data=b'test content',
                            headers={'X-Token': 'wrong-token'})
        assert response.status_code == 401

    def test_upload_file_bad_filename(self, client, test_token):
        """Test file upload with malicious filename"""
        response = client.put('/files/../../../etc/passwd',
                            data=b'malicious',
                            headers={'X-Token': test_token})
        assert response.status_code == 400

    def test_download_file_success(self, client, test_token):
        """Test successful file download"""
        # First upload a file
        client.put('/files/test.txt',
                 data=b'test content',
                 headers={'X-Token': test_token})

        # Then download it
        response = client.get('/files/test.txt')
        assert response.status_code == 200
        assert response.get_data(as_text=True) == 'test content'

    def test_download_file_not_found(self, client):
        """Test downloading non-existent file"""
        response = client.get('/files/nonexistent.txt')
        assert response.status_code == 404

    def test_download_file_bad_filename(self, client):
        """Test downloading with malicious filename"""
        response = client.get('/files/../../../etc/passwd')
        assert response.status_code == 400

    def test_delete_file_success(self, client, test_token):
        """Test successful file deletion"""
        # First upload a file
        client.put('/files/test.txt',
                 data=b'test content',
                 headers={'X-Token': test_token})

        # Then delete it
        response = client.delete('/files/test.txt',
                               headers={'X-Token': test_token})
        assert response.status_code == 200

        data = json.loads(response.get_data(as_text=True))
        assert 'message' in data
        assert data['message'] == 'deleted'

        # Verify file was actually deleted
        file_path = FILES_DIR / 'test.txt'
        assert not file_path.exists()

    def test_delete_file_unauthorized(self, client):
        """Test file deletion without authentication"""
        response = client.delete('/files/test.txt')
        assert response.status_code == 401

    def test_delete_file_not_found(self, client, test_token):
        """Test deleting non-existent file"""
        response = client.delete('/files/nonexistent.txt',
                               headers={'X-Token': test_token})
        assert response.status_code == 404

    def test_delete_file_bad_filename(self, client, test_token):
        """Test deleting with malicious filename"""
        response = client.delete('/files/../../../etc/passwd',
                               headers={'X-Token': test_token})
        assert response.status_code == 400

    def test_list_files_empty(self, client):
        """Test listing files when directory is empty"""
        response = client.get('/files')
        assert response.status_code == 200

        data = json.loads(response.get_data(as_text=True))
        assert 'files' in data
        assert data['files'] == []

    def test_list_files_with_content(self, client, test_token):
        """Test listing files with content"""
        # Upload some files
        client.put('/files/test1.txt',
                 data=b'content1',
                 headers={'X-Token': test_token})
        client.put('/files/subdir/test2.txt',
                 data=b'content2',
                 headers={'X-Token': test_token})

        response = client.get('/files')
        assert response.status_code == 200

        data = json.loads(response.get_data(as_text=True))
        assert 'files' in data
        assert 'test1.txt' in data['files']
        assert 'subdir/test2.txt' in data['files']

class TestEnvironmentSetup:
    """Test environment and configuration"""

    def test_environment_variables_loaded(self):
        """Test that environment variables are properly loaded"""
        # This tests the dotenv loading in app.py
        assert os.environ.get('TOKEN') == 'test-token-123'
        assert os.environ.get('PORT') == '5000'

    def test_files_directory_created(self):
        """Test that FILES_DIR is created"""
        assert FILES_DIR.exists()
        assert FILES_DIR.is_dir()

class TestErrorHandling:
    """Test general error handling"""

    def test_invalid_routes(self, client):
        """Test handling of invalid routes"""
        response = client.get('/invalid-route')
        assert response.status_code == 404

    def test_method_not_allowed(self, client):
        """Test handling of wrong HTTP methods"""
        response = client.post('/__wake')
        assert response.status_code == 405  # Method Not Allowed
