import re
import datetime

def slugify_title(title):
    """
    Cleans a title to make it safe for macOS filenames and Obsidian notes.
    Removes invalid characters and replaces spaces with underscores or keeps them as-is
    based on the user's preference. Format A usually allows spaces.
    """
    if not title: return "untitled"
    # Remove characters that are illegal in filenames or problematic in Obsidian
    # (Especially :, /, \, ?, *, ", <, >, |)
    safe_title = re.sub(r'[:/\\\?\*\"<>\|]', '-', title)
    # Collapse multiple dashes
    safe_title = re.sub(r'-+', '-', safe_title)
    return safe_title.strip()

def get_datestamp():
    """Returns YYYY-MM-DD."""
    return datetime.datetime.now().strftime("%Y-%m-%d")

def format_a_filename(title, extension="mp3"):
    """Generates a Format A filename: YYYY-MM-DD - Title.ext. Avoids double-dating."""
    date = get_datestamp()
    # Check if the title already starts with a date pattern (YYYY-MM-DD)
    if re.match(r"\d{4}-\d{2}-\d{2}", title):
        slug = slugify_title(title)
        return f"{slug}.{extension}"
    
    slug = slugify_title(title)
    return f"{date} - {slug}.{extension}"
