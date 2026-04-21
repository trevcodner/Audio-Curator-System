import pytest
import os
import sqlite3
import tempfile
from unittest.mock import MagicMock
import sys

# Mocking internal constants before importing app/manager
# This prevents it from trying to write to real disk during tests
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

@pytest.fixture(autouse=True)
def iron_shield(mocker):
    # Patch internal engines with high-fidelity mock return values
    proc_mock = mocker.patch('manager.Processor', autospec=True)
    proc_mock.return_value.generate_briefing_script.return_value = "Mocked Production Script Content"
    proc_mock.return_value.generate_podcast_script.return_value = "Mocked Podcast Script Content"
    proc_mock.return_value.chat_with_knowledge.return_value = "Mocked AI Reasoning response."

    mocker.patch('voice.VoiceGenerator', autospec=True)
    mocker.patch('app.scheduler', MagicMock())

@pytest.fixture
def app(mocker):
    # Create a physical temp file for the DB
    db_file = tempfile.NamedTemporaryFile(delete=False)
    db_path = db_file.name
    db_file.close()
    
    # Mock Database Path
    mocker.patch('constants.DB_PATH', db_path)
    
    from app import app as flask_app
    flask_app.config.update({
        "TESTING": True,
    })
    
    # Initialize DB
    from database import init_db
    init_db()
    
    yield flask_app
    
    # Cleanup
    if os.path.exists(db_path):
        os.remove(db_path)

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def mock_voice(mocker):
    voice_mock = mocker.patch('voice.VoiceGenerator', autospec=True)
    instance = voice_mock.return_value
    instance.generate_audio.return_value = "mock_audio.mp3"
    return instance

@pytest.fixture
def mock_processor(mocker):
    proc_mock = mocker.patch('processor.Processor', autospec=True)
    instance = proc_mock.return_value
    instance.generate_briefing_script.return_value = "This is a mock briefing script."
    instance.generate_podcast_script.return_value = "This is a mock podcast script."
    instance.chat_with_knowledge.return_value = "Mocked AI response."
    return instance
