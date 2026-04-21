import os
from config import Config
from utils import slugify_title, get_datestamp

class VaultWriter:
    def __init__(self):
        self.vault_path = Config.get("obsidian_vault_path")
        self.base_dir = os.path.join(self.vault_path, "🎙️ Audio Curator")

    def publish_production(self, title, script, p_type="Podcast", metadata=None):
        """
        Formats and writes a production script to the Obsidian vault.
        p_type: 'Podcast', 'Course', or 'Briefing'
        """
        if not self.vault_path or not os.path.exists(self.vault_path):
            print(f"Warning: Vault path not found at {self.vault_path}")
            return False

        # Ensure folder structure
        category_folder = "Podcasts"
        if p_type.lower() == "course_lesson": category_folder = "Courses"
        if p_type.lower() == "briefing": category_folder = "Briefings"
        
        target_dir = os.path.join(self.base_dir, category_folder)
        
        # New: Phase-Aware Organization
        phase_title = metadata.get('phase_title') if metadata else None
        if phase_title:
            # Group by Phase folder
            target_dir = os.path.join(target_dir, slugify_title(phase_title))
            
        os.makedirs(target_dir, exist_ok=True)

        # Filename: YYYY-MM-DD - Title.md
        date = get_datestamp()
        filename = f"{date} - {slugify_title(title)}.md"
        filepath = os.path.join(target_dir, filename)

        # Prepare Frontmatter
        tags = metadata.get('tags', []) if metadata else []
        frontmatter = "---\n"
        frontmatter += f"title: \"{title}\"\n"
        frontmatter += f"date: {date}\n"
        frontmatter += f"type: {p_type}\n"
        if phase_title:
            frontmatter += f"phase: \"{phase_title}\"\n"
        if tags:
            frontmatter += "tags: [" + ", ".join(tags) + "]\n"
        frontmatter += "---\n\n"

        # Content
        content = f"# {title}\n\n"
        content += f"**Produced by:** Audio Curator Studio\n"
        content += f"**Date:** {date}\n\n"
        if phase_title:
            content += f"**Phase:** {phase_title}\n\n"
        content += "## 🎙️ Script Transcript\n\n"
        content += script

        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(frontmatter + content)
            return True
        except Exception as e:
            print(f"Error writing to vault: {e}")
            return False
