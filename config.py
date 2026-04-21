import os
from constants import SYSTEM_DIR, EXPORT_DIR, DEFAULT_CONFIG

def ensure_directories():
    """Ensure all required system and export directories exist."""
    dirs = [
        SYSTEM_DIR,
        os.path.join(SYSTEM_DIR, "scripts", "podcasts"),
        os.path.join(SYSTEM_DIR, "scripts", "courses"),
        os.path.join(SYSTEM_DIR, "logs"),
        os.path.join(SYSTEM_DIR, "cache", "ollama_cache"),
        EXPORT_DIR,
        os.path.join(EXPORT_DIR, "Photography"),
        os.path.join(EXPORT_DIR, "AI"),
        os.path.join(EXPORT_DIR, "ADHD"),
        os.path.join(EXPORT_DIR, "Courses")
    ]
    for d in dirs:
        os.makedirs(d, exist_ok=True)

class Config:
    @staticmethod
    def get(key):
        from database import get_setting
        val = get_setting(key)
        if val is None:
            val = DEFAULT_CONFIG.get(key)
        
        # Automatically expand homedir for path keys
        if val and isinstance(val, str) and (val.startswith("~/") or "/" in val):
            return os.path.expanduser(val)
        return val
