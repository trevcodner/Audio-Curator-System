import pytest
import json
from database import get_connection

def clean_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM briefings")
    cursor.execute("DELETE FROM generated_content")
    cursor.execute("DELETE FROM tracks")
    cursor.execute("DELETE FROM courses")
    conn.commit()
    conn.close()

def test_dashboard_status(client):
    clean_db()
    resp = client.get('/api/productions/status')
    assert resp.status_code == 200
    data = resp.get_json()
    assert 'tracks' in data
    assert 'courses' in data
    assert 'briefings' in data

def test_create_briefing_api(client):
    clean_db()
    payload = {
        'p_type': 'briefing',
        'name': 'Test API Briefing',
        'topic': 'Machine Learning',
        'auto_synthesize': 1
    }
    # Test JSON interface
    resp = client.post('/api/studio/create', 
                       data=json.dumps(payload),
                       content_type='application/json')
    assert resp.status_code == 302 # Successful creation redirects to dashboard
    
    # Verify it exists in the status
    status_resp = client.get('/api/productions/status')
    status_data = status_resp.get_json()
    assert any(b['name'] == 'Test API Briefing' for b in status_data['briefings'])

def test_pending_approvals_api(client):
    # This should be empty in a fresh clean DB
    clean_db()
    resp = client.get('/api/productions/pending')
    assert resp.status_code == 200
    assert len(resp.get_json()) == 0
