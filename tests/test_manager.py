import pytest
from manager import Manager
from database import get_connection

def test_trigger_briefing_logic(app, mock_processor):
    # Setup a mock briefing in the DB
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO briefings (name, topic, status_message, percent_complete, auto_synthesize) VALUES (?, ?, ?, ?, ?)", 
                   ("Test Briefing", "Composition", "Queued", 0, 0))
    briefing_id = cursor.lastrowid
    conn.commit()
    conn.close()

    mgr = Manager()
    # We mock auto_mine_obsidian to return some dummy data
    mgr.auto_mine_obsidian = lambda x: [{"name": "Note 1", "content": "Composition wisdom."}]
    
    # Run the production trigger
    mgr.trigger_briefing(briefing_id)
    
    # Verify results in DB
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM generated_content WHERE briefing_id = ?", (briefing_id,))
    content = cursor.fetchone()
    
    assert content is not None
    assert content['status'] == 'pending_approval' # Should be pending since auto_synth was 0
    assert "mocked production script" in content['original_script'].lower()
    
    conn.close()

def test_parse_rich_syllabus(app):
    mgr = Manager()
    text = """
    Phase 1: Foundations
    Lesson 1: Intro
    Bullet point context
    Lesson 2: Advanced
    """
    lessons = mgr.parse_rich_syllabus(text)
    assert len(lessons) == 2
    assert lessons[0]['phase'] == "Phase 1 - Foundations"
    assert lessons[1]['title'] == "Advanced"
