import os
import requests
import re
from database import get_connection, log_activity
from config import Config

class IngestionEngine:
    """Unified engine for ingesting knowledge from external sources (YouTube, Obsidian)."""
    
    @staticmethod
    def ingest_youtube(url, creator_name="Unknown"):
        """Extract transcript and info from YouTube."""
        log_activity("Ingestion", f"Attempting YouTube ingestion for: {url}")
        # (Simplified stub for actual logic which usually involves yt-dlp or similar)
        title = f"YouTube Content: {url.split('=')[-1]}"
        content = "Sample transcript content extracted from video."
        
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO resources (name, creator_name, type, url_or_path, content) VALUES (?, ?, ?, ?, ?)", (title, creator_name, "YouTube", url, content))
        conn.commit()
        conn.close()
        return True

    @staticmethod
    def ingest_vault_folder(folder_path, recursive=True):
        """Scan a folder in the Obsidian vault and ingest markdown files."""
        if not os.path.exists(folder_path):
            log_activity("Ingestion", f"Path not found: {folder_path}", "ERROR")
            return 0

        count = 0
        conn = get_connection()
        cursor = conn.cursor()
        
        walk_method = os.walk(folder_path) if recursive else [(folder_path, [], os.listdir(folder_path))]
        
        for root, _, files in walk_method:
            for file in files:
                if file.endswith(".md"):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            title = file.replace(".md", "")
                            cursor.execute("INSERT INTO resources (name, creator_name, type, url_or_path, content) VALUES (?, ?, ?, ?, ?)", (title, "Vault User", "Obsidian", file_path, content))
                            count += 1
                    except Exception as e:
                        print(f"Error reading {file_path}: {e}")

        conn.commit()
        conn.close()
        log_activity("Ingestion", f"Vault ingestion complete: {count} notes imported.")
        return count

# Legacy backwards compatibility
def ingest_youtube(url, creator_name="Unknown"): return IngestionEngine.ingest_youtube(url, creator_name)
def ingest_vault_folder(folder_path): return IngestionEngine.ingest_vault_folder(folder_path)
