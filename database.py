import os
import sqlite3
from constants import DB_PATH

DEFAULT_PATHS = {
    "obsidian_vault_path": "/Users/tca/Documents/Obsidian_Vault",
    "nas_backup_path": "/Volumes/NAS/AudioCurator",
    "save_path_podcasts": "~/Documents/Audio_Exports/Podcast Audio",
    "save_path_courses": "~/Documents/Audio_Exports/Masterclass Audio",
    "save_path_briefings": "~/Documents/Audio_Exports/Personal Briefings",
    "enable_music_bed": False,
    "music_bed_path": "",
    "music_volume": 0.1,
    "model_reasoning": "qwen2.5:35b",
    "model_fast": "gemma2:9b",
    "default_tts_engine": "system",
    "elevenlabs_api_key": "",
    "flask_port": 5001
}

def get_connection():
    """Get a database connection with WAL mode enabled and an extended timeout."""
    db_dir = os.path.dirname(DB_PATH)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=60.0)
    conn.row_factory = sqlite3.Row
    # Enable WAL mode for high-density dashboard concurrency
    conn.execute('PRAGMA journal_mode=WAL')
    conn.execute('PRAGMA synchronous=NORMAL')
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)')
    
    # Core Production Tables
    cursor.execute('CREATE TABLE IF NOT EXISTS tracks (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, description TEXT, frequency TEXT, schedule_day_time TEXT, last_synthesis_at DATETIME, status_message TEXT, percent_complete INTEGER)')
    cursor.execute('CREATE TABLE IF NOT EXISTS courses (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, description TEXT, lesson_count INTEGER, syllabus TEXT, status TEXT, status_message TEXT, percent_complete INTEGER, auto_synthesize INTEGER, created_at DATETIME DEFAULT CURRENT_TIMESTAMP, generated_at DATETIME)')
    cursor.execute('CREATE TABLE IF NOT EXISTS briefings (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, topic TEXT, status_message TEXT, percent_complete INTEGER, auto_synthesize INTEGER DEFAULT 1, created_at DATETIME DEFAULT CURRENT_TIMESTAMP)')
    
    # Knowledge & Archive Tables
    cursor.execute('CREATE TABLE IF NOT EXISTS resources (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, creator_name TEXT, type TEXT, url_or_path TEXT, content TEXT, tags TEXT, created_at DATETIME DEFAULT CURRENT_TIMESTAMP)')
    cursor.execute('CREATE TABLE IF NOT EXISTS generated_content (id INTEGER PRIMARY KEY AUTOINCREMENT, track_id INTEGER, course_id INTEGER, briefing_id INTEGER, type TEXT, title TEXT, original_script TEXT, final_script TEXT, mp3_filename TEXT, status TEXT, lesson_number INTEGER, phase_title TEXT, created_at DATETIME DEFAULT CURRENT_TIMESTAMP, approval_date DATETIME)')

    # Migration Layer
    migrations = [
        ("ALTER TABLE generated_content ADD COLUMN briefing_id INTEGER", "generated_content"),
        ("ALTER TABLE briefings ADD COLUMN auto_synthesize INTEGER DEFAULT 1", "briefings")
    ]
    
    for sql, table in migrations:
        try:
            cursor.execute(sql)
        except sqlite3.OperationalError:
            pass # Column already exists

    # Logging
    cursor.execute('CREATE TABLE IF NOT EXISTS system_logs (id INTEGER PRIMARY KEY AUTOINCREMENT, level TEXT, module TEXT, message TEXT, created_at DATETIME DEFAULT CURRENT_TIMESTAMP)')
    
    # Pre-fill defaults if empty
    for k, v in DEFAULT_PATHS.items():
        cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, str(v)))
    
    conn.commit()
    conn.close()

def log_activity(module, message, level="INFO"):
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO system_logs (module, message, level) VALUES (?, ?, ?)", (module, message, level))
        conn.commit()
        conn.close()
    except Exception: pass

def get_setting(key, default=None):
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
        row = cursor.fetchone()
        conn.close()
        return row['value'] if row else default
    except Exception: return default

def set_setting(key, value):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, str(value)))
    conn.commit()
    conn.close()

def update_production_progress(table, prod_id, message, percent):
    """Update progress tracking columns for a specific production with retry logic."""
    import time
    max_retries = 5
    for i in range(max_retries):
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(f"UPDATE {table} SET status_message = ?, percent_complete = ? WHERE id = ?", (message, percent, prod_id))
            conn.commit()
            conn.close()
            return
        except sqlite3.OperationalError as e:
            if "locked" in str(e).lower():
                time.sleep(0.5)
                continue
            raise e
        except Exception as e:
            print(f"Error updating progress: {e}")
            return

if __name__ == "__main__":
    init_db()
