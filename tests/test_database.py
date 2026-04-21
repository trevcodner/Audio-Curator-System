import pytest
import sqlite3
from database import get_connection, init_db

def test_init_db(app):
    # init_db is already called by the app fixture, but we can verify it
    conn = get_connection()
    cursor = conn.cursor()
    
    # Check if core tables exist
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row['name'] for row in cursor.fetchall()]
    
    assert 'tracks' in tables
    assert 'courses' in tables
    assert 'briefings' in tables
    assert 'settings' in tables
    assert 'generated_content' in tables
    
    # Verify briefing_id column exists (migration check)
    cursor.execute("PRAGMA table_info(generated_content)")
    columns = [row['name'] for row in cursor.fetchall()]
    assert 'briefing_id' in columns
    
    conn.close()

def test_default_settings(app):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM settings")
    settings = {row['key']: row['value'] for row in cursor.fetchall()}
    
    assert 'model_reasoning' in settings
    assert 'flask_port' in settings
    assert settings['flask_port'] == '5001'
    
    conn.close()
