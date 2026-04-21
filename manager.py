from database import get_connection, log_activity, update_production_progress
from ingestion import IngestionEngine
from processor import Processor
from datetime import datetime
import json
import re
import os

class Manager:
    def __init__(self):
        self.processor = Processor()

    def parse_rich_syllabus(self, text):
        """
        Parses a rich AI-generated outline into Phase and Lesson objects.
        Handles: Phase X: Title, Lesson Y: Title, and associated metadata bullets.
        """
        if not text: return []
        
        lessons = []
        current_phase = "Overview"
        lines = text.split('\n')
        
        current_lesson = None
        
        for line in lines:
            line = line.strip()
            if not line: continue
            
            # Detect Phase
            phase_match = re.match(r"(?:Phase|Module)\s+(\d+)[:\s]*(.*)", line, re.IGNORECASE)
            if phase_match:
                current_phase = f"Phase {phase_match.group(1)} - {phase_match.group(2).strip()}"
                continue
            
            # Detect Lesson
            lesson_match = re.match(r"Lesson\s+(\d+)[:\s]*(.*)", line, re.IGNORECASE)
            if lesson_match:
                if current_lesson: lessons.append(current_lesson)
                current_lesson = {
                    "number": int(lesson_match.group(1)),
                    "title": lesson_match.group(2).strip(),
                    "phase": current_phase,
                    "context": ""
                }
                continue
            
            # If we are inside a lesson, collect bullets as context
            if current_lesson:
                current_lesson["context"] += line + "\n"
        
        if current_lesson: lessons.append(current_lesson)
        return lessons

    def trigger_synthesis(self, track_id):
        # 1. Fetch metadata and close immediately
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM tracks WHERE id = ?", (track_id,))
            row = cursor.fetchone()
            track = dict(row) if row else None
            if not track: return
            
            cursor.execute("SELECT * FROM resources WHERE creator_name = ? ORDER BY created_at DESC LIMIT 5", (track['name'],))
            sources = [dict(s) for s in cursor.fetchall()]
        finally: conn.close()
        
        # 2. Run long-running tasks outside the main connection
        try:
            update_production_progress("tracks", track_id, "Gathering sources...", 10)
            combined_wisdom = ""
            for i, source in enumerate(sources):
                progress = 10 + int((i/len(sources)) * 40)
                update_production_progress("tracks", track_id, f"Extracting wisdom: {source['name']}", progress)
                wisdom = self.processor.extract_wisdom(source['url_or_path'], source['creator_name'], source['name'], track['name'])
                if wisdom: combined_wisdom += f"\n---\nSource: {source['name']}\n{wisdom}"
            
            update_production_progress("tracks", track_id, "Synthesizing AI Script (LLM Reasoning)...", 60)
            script = self.processor.generate_podcast_script(f"Update: {track['name']}", track['name'], track['name'], combined_wisdom)
            
            auto_mode = track.get('auto_synthesize', 0)

            if script:
                # 3. Re-open to save results
                conn = get_connection()
                try:
                    cursor = conn.cursor()
                    status = 'published' if auto_mode else 'pending_approval'
                    cursor.execute('INSERT INTO generated_content (type, track_id, title, original_script, status) VALUES (?, ?, ?, ?, ?)', ('podcast', track_id, f"{track['name']} - {datetime.now().strftime('%Y-%m-%d')}", script, status))
                    content_id = cursor.lastrowid
                    conn.commit()
                    
                    if auto_mode:
                        update_production_progress("tracks", track_id, "Auto-Synthesizing Audio...", 80)
                        self._handle_auto_synthesis(content_id, script, f"{track['name']} - {datetime.now().strftime('%Y-%m-%d')}", 1, track['name'])
                    
                    msg = "Script Ready — Check Review Box" if not auto_mode else "Production Complete!"
                    update_production_progress("tracks", track_id, msg, 100)
                    
                    # Final Cleanup: Reset to 0 so it vanishes from dashboard filter
                    cursor.execute(f"UPDATE tracks SET percent_complete = 0, status_message = 'Idle' WHERE id = ?", (track_id,))
                    conn.commit()
                finally: conn.close()
            else:
                update_production_progress("tracks", track_id, "Failed: AI Script Generation Empty", 0)
        except Exception as e:
            update_production_progress("tracks", track_id, f"Error: {e}", 0)

    def generate_full_course(self, course_id):
        # 1. Fetch metadata and close immediately
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM courses WHERE id = ?", (course_id,))
            row = cursor.fetchone()
            course = dict(row) if row else None
            if not course: return
        finally: conn.close()

        try:
            # Parsing rich outline
            parsed_lessons = self.parse_rich_syllabus(course['syllabus'])
            if not parsed_lessons:
                syllabus_lines = [line.strip() for line in course['syllabus'].split('\n') if line.strip()]
                for i, line in enumerate(syllabus_lines):
                    parsed_lessons.append({"number": i+1, "title": line, "phase": "General", "context": ""})

            lesson_count = len(parsed_lessons)
            auto_mode = course['auto_synthesize']
            update_production_progress("courses", course_id, "Initializing Flash Production...", 5)
            ledger = []
            
            for i, lesson in enumerate(parsed_lessons):
                progress = 5 + int((i / lesson_count) * 90)
                lesson_title = f"{lesson['title']}"
                update_production_progress("courses", course_id, f"Drafting: {lesson_title}...", progress)
                
                # SMART RESUME: Check if this lesson already has finished audio
                conn = get_connection()
                try:
                    cursor = conn.cursor()
                    cursor.execute("SELECT id, mp3_filename FROM generated_content WHERE course_id = ? AND lesson_number = ? AND mp3_filename IS NOT NULL", (course_id, lesson['number']))
                    existing = cursor.fetchone()
                finally: conn.close()
                
                if existing:
                    ledger.append(f"Lesson {lesson['number']} (Previously Complete)")
                    continue

                full_context = f"Phase: {lesson['phase']}\nSection Context:\n{lesson['context']}"
                script = self.processor.generate_course_lesson(course['name'], course['name'], lesson['number'], lesson_title, lesson['title'], full_context, "\n".join(ledger))

                if script:
                    summary = self.processor.generate_ledger_summary(script)
                    ledger.append(f"Lesson {lesson['number']}: {summary}")
                    status = 'published' if auto_mode else 'pending_approval'
                    
                    conn = get_connection()
                    try:
                        cursor = conn.cursor()
                        cursor.execute('''INSERT INTO generated_content 
                            (type, course_id, lesson_number, title, original_script, final_script, phase_title, lesson_context, status) 
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''', 
                            ('course_lesson', course_id, lesson['number'], lesson_title, script, script, lesson['phase'], lesson['context'], status))
                        content_id = cursor.lastrowid
                        conn.commit()
                    finally: conn.close()

                    if auto_mode:
                        update_production_progress("courses", course_id, f"Synthesizing Audio: {lesson_title}...", progress + 2)
                        gen_success = self._handle_auto_synthesis(content_id, script, lesson_title, lesson['number'], course['name'])
                        if not gen_success:
                             update_production_progress("courses", course_id, f"FAILED at {lesson_title}: Voice Engine Error", 0)
                             return 
            
            conn = get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("UPDATE courses SET status = 'completed', generated_at = ? WHERE id = ?", (datetime.now(), course_id))
                conn.commit()
                update_production_progress("courses", course_id, "Series Production Complete!", 100)
            finally: conn.close()
        except Exception as e:
            log_activity("Manager", f"Flash Gen Error: {e}", "ERROR")
            update_production_progress("courses", course_id, f"Failed: {e}", 0)

    def trigger_briefing(self, briefing_id):
        """High-density executive briefing synthesis."""
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM briefings WHERE id = ?", (briefing_id,))
            briefing = dict(cursor.fetchone())
            if not briefing: return
        finally: conn.close()

        try:
            update_production_progress("briefings", briefing_id, "Mining Knowledge Base (Obsidian)...", 10)
            matches = self.auto_mine_obsidian(briefing['name'])
            
            combined_wisdom = ""
            for i, match in enumerate(matches):
                combined_wisdom += f"\n---\nSource: {match['name']}\n{match['content']}"

            update_production_progress("briefings", briefing_id, "Synthesizing Executive Script...", 60)
            # Briefings use a specific 'Executive' prompt style
            script = self.processor.generate_briefing_script(briefing['name'], briefing['topic'], combined_wisdom)
            
            if script:
                auto_mode = briefing.get('auto_synthesize', 1) 
                conn = get_connection()
                try:
                    cursor = conn.cursor()
                    status = 'published' if auto_mode else 'pending_approval'
                    cursor.execute('INSERT INTO generated_content (type, briefing_id, title, original_script, status) VALUES (?, ?, ?, ?, ?)', ('briefing', briefing_id, f"Briefing: {briefing['name']}", script, status))
                    content_id = cursor.lastrowid
                    conn.commit()
                    
                    if auto_mode:
                        update_production_progress("briefings", briefing_id, "Auto-Synthesizing Audio...", 80)
                        self.synthesize_approved_content(content_id)
                        update_production_progress("briefings", briefing_id, "Production Complete!", 100)
                    else:
                        update_production_progress("briefings", briefing_id, "Script Ready — Check Review Box", 100)
                finally: conn.close()
            else:
                update_production_progress("briefings", briefing_id, "Failed: AI Script Generation Empty", 0)
        except Exception as e:
            update_production_progress("briefings", briefing_id, f"Error: {e}", 0)

    def synthesize_approved_content(self, content_id):
        """Single-segment synthesis for approved scripts."""
        from voice import VoiceGenerator
        from config import Config
        from utils import format_a_filename

        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM generated_content WHERE id = ?", (content_id,))
            content = dict(cursor.fetchone())
            
            # Polymorphic ID Mapping
            p_type = 'track' if content['track_id'] else ('briefing' if content['briefing_id'] else 'course')
            p_id = content['track_id'] or content['briefing_id'] or content['course_id']
            
            # Fetch production name
            table = 'tracks' if p_type == 'track' else ('briefings' if p_type == 'briefing' else 'courses')
            cursor.execute(f"SELECT name FROM {table} WHERE id = ?", (p_id,))
            row = cursor.fetchone()
            p_name = row[0] if row else "Production"
            
            # Paths
            # Unified Path Resolution
            if p_type == 'track': target_path = Config.get("save_path_podcasts")
            elif p_type == 'briefing': target_path = Config.get("save_path_briefings")
            else: target_path = Config.get("save_path_courses")
            
            os.makedirs(target_path, exist_ok=True)
            audio_filename = format_a_filename(content['title'], extension="mp3")
            output_path = os.path.join(target_path, audio_filename)

            update_production_progress(f"{p_type}s", p_id, "Synthesizing Final Audio...", 50)
            
            vg = VoiceGenerator()
            # Basic metadata
            meta = {"title": content['title'], "artist": "Audio Curator", "album": p_name}
            success = vg.generate_audio(content['final_script'], output_path, engine=Config.get("default_tts_engine"), metadata=meta)
            
            if success:
                cursor.execute('UPDATE generated_content SET mp3_filename = ?, status = ? WHERE id = ?', (audio_filename, 'published', content_id))
                conn.commit()
                update_production_progress(f"{p_type}s", p_id, "Production Complete!", 100)
                
                # Final cleanup to remove from dashboard filter
                cursor.execute(f"UPDATE {p_type}s SET percent_complete = 0, status_message = 'Idle' WHERE id = ?", (p_id,))
                conn.commit()
                log_activity("Manager", f"Successfully synthesized {p_type} {p_id}")
            else:
                update_production_progress(f"{p_type}s", p_id, "FAILED: Synthesis Error", 0)

        except Exception as e:
            log_activity("Manager", f"Synthesis Approval Error: {e}", "ERROR")
            if 'p_id' in locals(): update_production_progress(f"{p_type}s", p_id, f"Error: {e}", 0)
        finally: conn.close()

    def auto_mine_obsidian(self, title):
        """Fuzzy search Obsidian vault for relevant knowledge based on production title."""
        from config import Config
        vault_path = Config.get("obsidian_vault_path")
        if not vault_path or not os.path.exists(vault_path):
            log_activity("Manager", "Obsidian Vault path not configured or unreachable.", "WARNING")
            return []
        
        # Clean title for comparison
        clean_title = re.sub(r'[^\w\s]', '', title.lower())
        keywords = [k for k in clean_title.split() if len(k) > 3]
        
        matches = []
        for root, _, files in os.walk(vault_path):
            for file in files:
                if file.endswith(".md"):
                    file_name_clean = file.lower().replace(".md", "")
                    # Match if any keyword is in filename or filename is in title
                    if any(k in file_name_clean for k in keywords) or file_name_clean in clean_title:
                        file_path = os.path.join(root, file)
                        try:
                            with open(file_path, 'r', encoding='utf-8') as f:
                                content = f.read()
                                matches.append({
                                    "name": file.replace(".md", ""),
                                    "path": file_path,
                                    "content": content[:1000] # Just a snippet for metadata
                                })
                        except: continue
        
        log_activity("Manager", f"Auto-mined {len(matches)} relevant notes from Obsidian.")
        return matches
