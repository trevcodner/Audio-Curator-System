import os
from pathlib import Path

# Software Metadata
VERSION = "1.2.0"
VERSION_HISTORY = [
    {"version": "1.2.0", "date": "2026-04-21", "changes": ["Unified Production Studio Hub", "Granular Storage Paths (NAS/Podcasts/Courses)", "Local Studio High-Fidelity Kokoro TTS", "Syllabus-driven Course Design", "Native macOS Folder Picker"]},
    {"version": "1.1.0", "date": "2026-04-20", "changes": ["Sequential Course Generation (10-part lessons)", "Lesson Ledger for context chaining", "ID3 Tagging implementation"]},
    {"version": "1.0.0", "date": "2026-04-19", "changes": ["Initial release with Podcast synthesis", "YouTube & Obsidian Ingestion", "Ollama integration"]}
]

# Static Base Paths
HOME = str(Path.home())
APP_NAME = "AudioCurator"
SYSTEM_DIR = os.path.join(HOME, "Library", "Application Support", APP_NAME)
EXPORT_DIR = os.path.join(HOME, "Documents", "Audio_Exports")
DB_PATH = os.path.join(SYSTEM_DIR, "database.sqlite")

DEFAULT_CONFIG = {
    "system_dir": SYSTEM_DIR,
    "export_dir": EXPORT_DIR,
    "nas_backup_path": os.path.join(HOME, "Documents", "NAS_Backup"),
    "obsidian_vault_path": "/Users/tca/Documents/Obsidian_Vault",
    "save_path_podcasts": os.path.join(EXPORT_DIR, "Podcasts"),
    "save_path_courses": os.path.join(EXPORT_DIR, "Masterclasses"),
    "save_path_briefings": os.path.join(EXPORT_DIR, "Briefings"),
    "ollama_url": "http://localhost:11434",
    "elevenlabs_api_key": "",
    "default_tts_engine": "system",
    "enable_music_bed": False,
    "music_bed_path": "",
    "music_volume": 0.1,
    "model_reasoning": "qwen2.5:35b",
    "model_fast": "gemma2:9b",
    "flask_port": 5001
}
