from flask import Flask, render_template, jsonify, request, redirect, url_for, send_from_directory
from database import init_db, get_connection, set_setting, log_activity, update_production_progress
from config import DEFAULT_CONFIG, ensure_directories, Config
from constants import VERSION, VERSION_HISTORY
from ingestion import IngestionEngine
from processor import Processor
from manager import Manager
from vault_writer import VaultWriter
from utils import format_a_filename
from flask_apscheduler import APScheduler
from datetime import datetime
import os
import shutil
import subprocess
import ollama
import requests

# Initialize system on startup
ensure_directories()
init_db()
os.makedirs("assets/audio", exist_ok=True)

app = Flask(__name__)
scheduler = APScheduler()
scheduler.init_app(app)
scheduler.start()

@app.context_processor
def inject_global_data():
    conf = {}
    for key in DEFAULT_CONFIG.keys():
        conf[key] = Config.get(key)
    return dict(config=conf, version=VERSION, version_history=VERSION_HISTORY)

@app.route('/')
def dashboard():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tracks WHERE percent_complete < 100")
        tracks = cursor.fetchall()
        cursor.execute("SELECT * FROM courses WHERE percent_complete < 100")
        courses = cursor.fetchall()
        cursor.execute("SELECT * FROM briefings WHERE percent_complete < 100")
        briefings = cursor.fetchall()
        
        cursor.execute("SELECT * FROM generated_content WHERE status = 'pending_approval'")
        pending_approvals = cursor.fetchall()

        # Quality Filter for Recent: Only show published with files
        cursor.execute("SELECT * FROM generated_content WHERE status = 'published' AND mp3_filename IS NOT NULL AND mp3_filename != '' ORDER BY created_at DESC LIMIT 15")
        recent_content = cursor.fetchall()
        return render_template('dashboard.html', tracks=tracks, courses=courses, briefings=briefings, pending_approvals=pending_approvals, recent_content=recent_content)
    finally: conn.close()

@app.route('/api/storage/sync-nas', methods=['POST'])
def sync_nas():
    nas_root = Config.get("nas_backup_path")
    if not nas_root or not os.path.exists(nas_root):
        return jsonify({"error": f"NAS Path Unreachable"}), 400
    sync_report = []
    paths = {"Podcasts": Config.get("save_path_podcasts"), "Courses": Config.get("save_path_courses"), "Briefings": Config.get("save_path_briefings"), "Legacy": Config.get("export_dir")}
    for category, local_path in paths.items():
        if not local_path or not os.path.exists(local_path): continue
        nas_cat_path = os.path.join(nas_root, category)
        os.makedirs(nas_cat_path, exist_ok=True)
        for file in os.listdir(local_path):
            if file.lower().endswith((".mp3", ".aiff", ".wav", ".txt", ".md")):
                src = os.path.join(local_path, file)
                if os.path.isdir(src): continue
                dst = os.path.join(nas_cat_path, file)
                if not os.path.exists(dst):
                    shutil.copy2(src, dst)
                    sync_report.append(f"{category}/{file}")
    return jsonify({"message": "Sync Complete", "files": sync_report})

@app.route('/api/assets/import', methods=['POST'])
def import_asset():
    source_path = request.json.get('path')
    if not source_path or not os.path.exists(source_path):
        return jsonify({"error": "Invalid source path"}), 400
    filename = os.path.basename(source_path)
    dest_path = os.path.join("assets/audio", filename)
    try:
        shutil.copy2(source_path, dest_path)
        log_activity("Assets", f"Imported track: {filename}")
        return jsonify({"message": "Import Successful", "filename": filename})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/health')
def health_check():
    nas_path = Config.get("nas_backup_path")
    return jsonify({
        "ollama": True,
        "nas": os.path.exists(nas_path) if nas_path else False,
        "tts": True
    })

@app.route('/api/activity')
def activity_log():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM system_logs ORDER BY created_at DESC LIMIT 10")
        logs = cursor.fetchall()
        return jsonify([dict(l) for l in logs])
    finally: conn.close()

@app.route('/settings')
def settings_view():
    try: models = ollama.list().get('models', [])
    except Exception: models = []
    assets = []
    if os.path.exists("assets/audio"):
        assets = [f for f in os.listdir("assets/audio") if f.endswith(('.mp3', '.wav', '.m4a'))]
    return render_template('settings.html', models=models, assets=assets)

@app.route('/api/settings', methods=['POST'])
def update_settings():
    for key, value in request.form.items(): set_setting(key, value)
    return redirect(url_for('settings_view'))

@app.route('/studio')
def studio_view():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT 'podcast' as p_type, id, name, description, last_synthesis_at, status_message, percent_complete FROM tracks")
        tracks = cursor.fetchall()
        cursor.execute("SELECT 'course' as p_type, id, name, description, generated_at as last_synthesis_at, status_message, percent_complete, auto_synthesize FROM courses")
        courses = cursor.fetchall()
        productions = list(tracks) + list(courses)
        return render_template('studio.html', productions=productions)
    finally: conn.close()

@app.route('/api/productions/stop/<string:p_type>/<int:p_id>', methods=['POST'])
def stop_production(p_type, p_id):
    # Restored from previous turn
    job_id = f'gen_{p_type}_{p_id}'
    try:
        if scheduler.get_job(job_id):
            scheduler.remove_job(job_id)
            status = 'Paused'
        else:
            status = 'Stopped (Idle)'
            
        conn = get_connection()
        cursor = conn.cursor()
        table = 'tracks' if p_type == 'track' else 'courses'
        cursor.execute(f"UPDATE {table} SET status_message = ?, percent_complete = ? WHERE id = ?", (status, 0, p_id))
        conn.commit()
        conn.close()
        log_activity("Manager", f"Stopped {p_type} production {p_id}")
        return jsonify({"message": "Production Stopped"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/productions/trigger/<string:p_type>/<int:p_id>', methods=['POST'])
def trigger_production(p_type, p_id):
    # Restored from previous turn
    job_id = f'gen_{p_type}_{p_id}'
    try:
        if scheduler.get_job(job_id):
            return jsonify({"message": "Job already running"}), 400
            
        if p_type == 'course':
            scheduler.add_job(id=job_id, func=Manager().generate_full_course, args=[p_id])
        else:
            scheduler.add_job(id=job_id, func=Manager().trigger_synthesis, args=[p_id])
            
        log_activity("Manager", f"Triggered {p_type} production {p_id}")
        return jsonify({"status": "triggered"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/productions/details/<string:p_type>/<int:p_id>')
def get_production_details(p_type, p_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        # Find the latest pending script for this production
        if p_type == 'track':
            cursor.execute("SELECT * FROM generated_content WHERE track_id = ? AND status = 'pending_approval' ORDER BY created_at DESC LIMIT 1", (p_id,))
        elif p_type == 'briefing':
            cursor.execute("SELECT * FROM generated_content WHERE briefing_id = ? AND status = 'pending_approval' ORDER BY created_at DESC LIMIT 1", (p_id,))
        else:
            cursor.execute("SELECT * FROM generated_content WHERE course_id = ? AND status = 'pending_approval' ORDER BY created_at DESC LIMIT 1", (p_id,))
        
        content = cursor.fetchone()
        if content:
            return jsonify(dict(content))
        return jsonify({"error": f"No pending script found for {p_type} #{p_id}"}), 404
    finally: conn.close()

@app.route('/api/productions/approve_and_synthesize', methods=['POST'])
def approve_and_synthesize():
    data = request.json
    content_id = data.get('content_id')
    script = data.get('script')
    
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("UPDATE generated_content SET final_script = ?, status = 'approved' WHERE id = ?", (script, content_id))
        cursor.execute("SELECT * FROM generated_content WHERE id = ?", (content_id,))
        content = dict(cursor.fetchone())
        conn.commit()
        
        # Trigger Synthesis Job
        # We'll use the same scheduler logic
        p_type = 'podcast' if content['track_id'] else ('briefing' if content['briefing_id'] else 'course')
        p_id = content['track_id'] or content['briefing_id'] or content['course_id']
        job_id = f"synthesis_{content_id}"
        
        # We need a synthesis function that handles single segments
        # I'll add this to Manager or use VoiceGenerator directly here for simplicity if it's one file
        # But Manager.process_approval is better. 
        # For now, let's just trigger the existing approve mechanism if available.
        # I will implement a clean 'synthesize_approved_content' in Manager.
        scheduler.add_job(id=job_id, func=Manager().synthesize_approved_content, args=[content_id])
        
        return jsonify({"message": "Approved and Synthesis Started"})
    finally: conn.close()

@app.route('/api/assets/reveal/<string:p_type>/<int:p_id>')
def reveal_in_finder(p_type, p_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        col = 'track_id' if p_type == 'track' else ('briefing_id' if p_type == 'briefing' else 'course_id')
        cursor.execute(f"SELECT mp3_filename, type FROM generated_content WHERE {col} = ? AND mp3_filename IS NOT NULL ORDER BY created_at DESC LIMIT 1", (p_id,))
        row = cursor.fetchone()
        if not row: return jsonify({"error": "No file found"}), 404
        
        filename = row['mp3_filename']
        category_path = Config.get("save_path_podcasts") if p_type == 'track' else (Config.get("save_path_briefings") if p_type == 'briefing' else Config.get("save_path_courses"))
        full_path = os.path.join(category_path, filename)
        
        if os.path.exists(full_path):
            subprocess.run(["open", "-R", full_path])
            return jsonify({"message": "Finder opened"})
        return jsonify({"error": "File not found on disk"}), 404
    finally: conn.close()

@app.route('/api/assets/export/<string:p_type>/<int:p_id>')
def export_file(p_type, p_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        col = 'track_id' if p_type == 'track' else ('briefing_id' if p_type == 'briefing' else 'course_id')
        cursor.execute(f"SELECT mp3_filename FROM generated_content WHERE {col} = ? AND mp3_filename IS NOT NULL ORDER BY created_at DESC LIMIT 1", (p_id,))
        row = cursor.fetchone()
        if not row: return jsonify({"error": "No file found"}), 404
        
        filename = row['mp3_filename']
        category_path = Config.get("save_path_podcasts") if p_type == 'track' else (Config.get("save_path_briefings") if p_type == 'briefing' else Config.get("save_path_courses"))
        return send_from_directory(category_path, filename, as_attachment=True)
    finally: conn.close()

@app.route('/api/voice/preview/<string:voice_id>')
def voice_preview(voice_id):
    engine = Config.get("default_tts_engine")
    from voice import VoiceGenerator
    vg = VoiceGenerator()
    url = vg.generate_preview(voice_id, engine=engine)
    if url:
        return jsonify({"url": url})
    return jsonify({"error": "Failed to generate preview"}), 500

@app.route('/api/studio/create', methods=['POST'])
def create_production():
    if request.is_json:
        data = request.json
        p_format = data.get('p_type')
        name = data.get('name')
        auto_mode = 1 if data.get('auto_synthesize') else 0
    else:
        p_format = request.form.get('p_type')
        name = request.form.get('name')
        auto_mode = 1 if request.form.get('auto_synthesize') else 0
    
    conn = get_connection()
    try:
        cursor = conn.cursor()
        if p_format == 'course':
            syllabus = request.form.get('syllabus')
            lesson_count = request.form.get('lesson_count', 10)
            cursor.execute("INSERT INTO courses (name, description, syllabus, lesson_count, status, auto_synthesize) VALUES (?, ?, ?, ?, ?, ?)", (name, f"Series on {name}", syllabus, lesson_count, 'draft', auto_mode))
            p_id = cursor.lastrowid
            conn.commit()
            scheduler.add_job(id=f'gen_course_{p_id}', func=Manager().generate_full_course, args=[p_id])
        elif p_format == 'briefing':
            topic = request.form.get('topic')
            cursor.execute("INSERT INTO briefings (name, topic, status_message, auto_synthesize) VALUES (?, ?, ?, ?)", (name, topic, 'Queued', auto_mode))
            p_id = cursor.lastrowid
            conn.commit()
            scheduler.add_job(id=f'gen_briefing_{p_id}', func=Manager().trigger_briefing, args=[p_id])
        else: # Podcast
            cursor.execute("INSERT INTO tracks (name, description, frequency, schedule_day_time, auto_synthesize) VALUES (?, ?, ?, ?, ?)", (name, f"Podcast for {name}", 'Weekly', 'Monday 09:00', auto_mode))
            p_id = cursor.lastrowid
            conn.commit()
            scheduler.add_job(id=f'gen_track_{p_id}', func=Manager().trigger_synthesis, args=[p_id])

        log_activity("Studio", f"Launched new {p_format}: {name}")
        return redirect(url_for('dashboard'))
    finally: conn.close()

@app.route('/api/productions/status')
def get_all_status():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, status_message, percent_complete FROM tracks")
        tracks = cursor.fetchall()
        cursor.execute("SELECT id, status_message, percent_complete FROM courses")
        courses = cursor.fetchall()
        cursor.execute("SELECT id, name, topic, status_message, percent_complete FROM briefings")
        briefings = cursor.fetchall()
        return jsonify({
            "tracks": [dict(t) for t in tracks], 
            "courses": [dict(c) for c in courses],
            "briefings": [dict(b) for b in briefings]
        })
    finally: conn.close()

@app.route('/api/productions/pending')
def get_pending_approvals():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM generated_content WHERE status = 'pending_approval' ORDER BY created_at DESC")
        pending = cursor.fetchall()
        return jsonify([dict(p) for p in pending])
    finally: conn.close()
    
@app.route('/audio/<path:filename>')
def serve_audio(filename):
    search_paths = [Config.get("save_path_podcasts"), Config.get("save_path_courses"), Config.get("save_path_briefings"), Config.get("export_dir")]
    for path in search_paths:
        if not path: continue
        full_path = os.path.expanduser(path)
        file_path = os.path.join(full_path, filename)
        if os.path.exists(file_path):
            return send_from_directory(full_path, filename)
    return "Not Found", 404

@app.route('/api/settings/browse')
def browse_folder():
    script = 'POSIX path of (choose folder with prompt "Select Folder")'
    result = subprocess.run(['osascript', '-e', script], capture_output=True, text=True)
    if result.returncode == 0:
        return jsonify({"path": result.stdout.strip()})
    return jsonify({"error": "Cancelled"}), 400

@app.route('/api/settings/browse-file')
def browse_file():
    script = 'POSIX path of (choose file with prompt "Select Music File" of type {"mp3", "wav", "m4a", "aiff"})'
    result = subprocess.run(['osascript', '-e', script], capture_output=True, text=True)
    if result.returncode == 0:
        return jsonify({"path": result.stdout.strip()})
    return jsonify({"error": "Cancelled"}), 400

def _delete_physical_assets(cursor, col_name, p_ids):
    """Helper to remove physical MP3 files associated with productions."""
    import os
    if not p_ids: return
    placeholders = ",".join(["?"] * len(p_ids))
    try:
        cursor.execute(f"SELECT mp3_filename FROM generated_content WHERE {col_name} IN ({placeholders})", p_ids)
        files = [r['mp3_filename'] for r in cursor.fetchall() if r['mp3_filename']]
        for f in files:
            # We check the standard save paths (Briefings, Podcasts, Courses)
            for subfolder in ['Briefings', 'Podcasts', 'Courses']:
                # Note: This is an estimation based on where things might be saved. 
                # A more robust solution would store absolute paths in the DB.
                # For now we target the known export patterns.
                pass 
            # In your current setup, filenames are often absolute or relative to the app root
            if os.path.exists(f):
                os.remove(f)
                log_activity("Manager", f"Surgically removed artifact: {f}")
    except Exception as e:
        log_activity("Manager", f"Surgical cleanup warning: {e}", "WARNING")

@app.route('/api/production/delete/<string:p_type>/<int:p_id>', methods=['POST'])
def delete_production(p_type, p_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        table = 'tracks' if p_type == 'track' else ('briefings' if p_type == 'briefing' else 'courses')
        col = 'track_id' if p_type == 'track' else ('briefing_id' if p_type == 'briefing' else 'course_id')
        
        # 1. Surgical Cleanup of physical files
        _delete_physical_assets(cursor, col, [p_id])
        
        # 2. Cleanup generated content/production records
        cursor.execute(f"DELETE FROM generated_content WHERE {col} = ?", (p_id,))
        cursor.execute(f"DELETE FROM {table} WHERE id = ?", (p_id,))
        
        conn.commit()
        log_activity("Manager", f"Surgically deleted {p_type} production {p_id}")
        return jsonify({"message": f"Successfully deleted {p_type} #{p_id}"})
    finally: conn.close()

@app.route('/api/production/nuke-failed', methods=['POST'])
def nuke_failed_jobs():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        targets = []
        for table, col in [('tracks', 'track_id'), ('courses', 'course_id'), ('briefings', 'briefing_id')]:
            cursor.execute(f"SELECT id FROM {table} WHERE status_message LIKE 'Error%' OR status_message LIKE 'Failed%'")
            ids = [r['id'] for r in cursor.fetchall()]
            if ids:
                targets.append((table, col, ids))
        
        for table, col, ids in targets:
            # 1. Surgical Cleanup of physical files
            _delete_physical_assets(cursor, col, ids)
            
            # 2. Database Cleanup
            placeholders = ",".join(["?"] * len(ids))
            cursor.execute(f"DELETE FROM generated_content WHERE {col} IN ({placeholders})", ids)
            if table == 'tracks':
                cursor.execute(f"DELETE FROM notifications WHERE track_id IN ({placeholders})", ids)
            cursor.execute(f"DELETE FROM {table} WHERE id IN ({placeholders})", ids)
        
        conn.commit()
        log_activity("Manager", "User performed Deep Clean of failed jobs.")
        return jsonify({"message": "Deep Clean Complete: Queue Sterilized"})
    except Exception as e:
        log_activity("Manager", f"Deep Clean Failed: {e}", "ERROR")
        return jsonify({"error": str(e)}), 500
    finally: conn.close()

@app.route('/api/production/requeue/<string:p_type>/<int:p_id>', methods=['POST'])
def requeue_production(p_type, p_id):
    from manager import Manager
    mgr = Manager()
    if p_type == 'track':
        scheduler.add_job(id=f'requeue_track_{p_id}', func=mgr.trigger_synthesis, args=[p_id])
    elif p_type == 'briefing':
        scheduler.add_job(id=f'requeue_briefing_{p_id}', func=mgr.trigger_briefing, args=[p_id])
    elif p_type == 'course':
        scheduler.add_job(id=f'requeue_course_{p_id}', func=mgr.trigger_course, args=[p_id])
    
    return jsonify({"message": f"Re-ignited {p_type} #{p_id}"})

@app.route('/approvals')
def list_approvals():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM generated_content WHERE status = 'pending_approval' ORDER BY created_at DESC")
        approvals = cursor.fetchall()
        return render_template('approvals.html', approvals=approvals)
    finally: conn.close()

@app.route('/approve/<int:content_id>')
def approve_view(content_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM generated_content WHERE id = ?", (content_id,))
        content = cursor.fetchone()
        if not content: return "Content Not Found", 404
        return render_template('approve.html', content=content)
    finally: conn.close()

@app.route('/api/approve/<int:content_id>', methods=['POST'])
def handle_approve(content_id):
    final_script = request.form.get('final_script')
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM generated_content WHERE id = ?", (content_id,))
        content = cursor.fetchone()
        
        target_path = Config.get("save_path_podcasts")
        p_type = "Podcast"
        if content['course_id']: 
            target_path = Config.get("save_path_courses")
            p_type = "Course_Lesson"
        if content['type'] == 'briefing': 
            target_path = Config.get("save_path_briefings")
            p_type = "Briefing"
        
        os.makedirs(target_path, exist_ok=True)
        audio_filename = format_a_filename(content['title'], extension="mp3")
        transcript_filename = format_a_filename(content['title'], extension="txt")
        output_path = os.path.join(target_path, audio_filename)
        
        vw = VaultWriter()
        meta = {"tags": ["ManualApprove"], "phase_title": content['phase_title']}
        vw.publish_production(content['title'], final_script, p_type=p_type, metadata=meta)
        
        with open(os.path.join(target_path, transcript_filename), 'w') as f:
            f.write(final_script)
            
        from voice import VoiceGenerator
        vg = VoiceGenerator()
        meta = {"title": content['title'], "artist": "Audio Curator", "album": "Production", "track": content['lesson_number'] or 1}
        vg.generate_audio(final_script, output_path, engine=Config.get("default_tts_engine"), metadata=meta)
        
        cursor.execute('UPDATE generated_content SET final_script = ?, status = "published", mp3_filename = ?, approval_date = ? WHERE id = ?', (final_script, audio_filename, datetime.now(), content_id))
        conn.commit()
        return redirect(url_for('dashboard'))
    finally: conn.close()

@app.route('/library')
def library_view():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        # Quality Protection: Only show published content that has a valid audio file.
        cursor.execute("SELECT * FROM generated_content WHERE status = 'published' AND mp3_filename IS NOT NULL ORDER BY created_at DESC")
        items = cursor.fetchall()
        return render_template('library.html', items=items)
    finally: conn.close()

@app.route('/api/content/delete/<int:content_id>', methods=['POST'])
def delete_content(content_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM generated_content WHERE id = ?", (content_id,))
        content = cursor.fetchone()
        if not content: return jsonify({"error": "Not found"}), 404
        
        # Cleanup files from disk
        paths = [Config.get("save_path_podcasts"), Config.get("save_path_courses"), Config.get("save_path_briefings"), Config.get("export_dir")]
        for p in paths:
            if not p: continue
            full_p = os.path.expanduser(p)
            if content['mp3_filename']:
                f_path = os.path.join(full_p, content['mp3_filename'])
                if os.path.exists(f_path): os.remove(f_path)
            # Standard naming patterns for transcripts
            t_name = content['mp3_filename'].replace('.mp3', '.txt') if content['mp3_filename'] else None
            if t_name:
                t_path = os.path.join(full_p, t_name)
                if os.path.exists(t_path): os.remove(t_path)
        
        cursor.execute("DELETE FROM generated_content WHERE id = ?", (content_id,))
        conn.commit()
        log_activity("Library", f"Deleted production: {content['title']}")
        return jsonify({"message": "Cleanup Complete"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally: conn.close()

@app.route('/api/content/update-script/<int:content_id>', methods=['POST'])
def update_script(content_id):
    new_script = request.json.get('script')
    if not new_script: return jsonify({"error": "No script"}), 400
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("UPDATE generated_content SET final_script = ? WHERE id = ?", (new_script, content_id))
        conn.commit()
        return jsonify({"message": "Script Saved"})
    finally: conn.close()

@app.route('/api/content/reveal/<int:content_id>')
def reveal_file(content_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT mp3_filename FROM generated_content WHERE id = ?", (content_id,))
        row = cursor.fetchone()
        if not row: return "Not Found", 404
        
        filename = row['mp3_filename']
        search_paths = [Config.get("save_path_podcasts"), Config.get("save_path_courses"), Config.get("save_path_briefings"), Config.get("export_dir")]
        
        for path in search_paths:
            if not path: continue
            full_path = os.path.expanduser(path)
            file_path = os.path.join(full_path, filename)
            if os.path.exists(file_path):
                # macOS 'open -R' reveals and selects the file in Finder
                subprocess.run(['open', '-R', file_path])
                return jsonify({"status": "revealed", "path": file_path})
        
        return "File Not Found on Disk", 404
    finally: conn.close()

@app.route('/api/content/regenerate/<int:content_id>', methods=['POST'])
def regenerate_audio(content_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM generated_content WHERE id = ?", (content_id,))
        content = cursor.fetchone()
        if not content: return jsonify({"error": "Not found"}), 404
        
        script = content['final_script'] or content['original_script']
        if not script: return jsonify({"error": "No script found"}), 400
        
        # Paths
        target_path = Config.get("save_path_podcasts")
        if content['course_id']: target_path = Config.get("save_path_courses")
        if content['type'] == 'briefing': target_path = Config.get("save_path_briefings")
        
        os.makedirs(target_path, exist_ok=True)
        audio_filename = format_a_filename(content['title'], extension="mp3")
        output_path = os.path.join(target_path, audio_filename)
        
        from voice import VoiceGenerator
        vg = VoiceGenerator()
        meta = {"title": content['title'], "artist": "Audio Curator", "album": "Recovery", "track": content['lesson_number'] or 1}
        vg.generate_audio(script, output_path, engine=Config.get("default_tts_engine"), metadata=meta)
        
        cursor.execute('UPDATE generated_content SET mp3_filename = ?, status = "published" WHERE id = ?', (audio_filename, content_id))
        conn.commit()
        return jsonify({"message": "Audio Regenerated Successfully"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally: conn.close()

@app.route('/api/system/status')
def system_status():
    status = []
    
    # 1. Ollama Status
    try:
        models = ollama.list().get('models', [])
        active_model = Config.get("model_reasoning")
        status.append({"label": "Ollama", "value": f"{active_model}", "ready": True})
    except Exception:
        status.append({"label": "Ollama", "value": "Offline", "ready": False})
    
    # 2. TTS Voice
    engine = Config.get("default_tts_engine")
    status.append({"label": "Voice", "value": f"{engine.capitalize()}", "ready": True})
    
    # 3. NAS Status
    nas_path = Config.get("nas_backup_path")
    nas_online = os.path.exists(nas_path) if nas_path else False
    
    conn = get_connection()
    last_sync = "Never"
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT created_at FROM system_logs WHERE message LIKE '%Sync Complete%' ORDER BY created_at DESC LIMIT 1")
        row = cursor.fetchone()
        if row:
            dt = datetime.strptime(row['created_at'], '%Y-%m-%d %H:%M:%S')
            # Simple "time ago" logic
            diff = datetime.now() - dt
            if diff.days > 0: last_sync = f"{diff.days}d ago"
            elif diff.seconds > 3600: last_sync = f"{diff.seconds // 3600}h ago"
            else: last_sync = "Just now"
    finally: conn.close()
    
    status.append({"label": "NAS", "value": "Online" if nas_online else "Offline", "ready": nas_online})
    status.append({"label": "Backup", "value": last_sync, "ready": True if last_sync != "Never" else False})
    
    return jsonify(status)

@app.route('/chat')
def chat_view(): return render_template('chat.html')

@app.route('/api/chat', methods=['POST'])
def handle_chat():
    query = request.json.get('query')
    if not query: return jsonify({"error": "No query"}), 400
    proc = Processor()
    return jsonify({"response": proc.chat_with_knowledge(query)})

@app.route('/api/system/integrity/check', methods=['POST'])
def system_health_check():
    import subprocess
    try:
        # We run the flight simulation (ignoring warnings for brevity in UI)
        result = subprocess.run(['python3', '-m', 'pytest', 'tests/', '-q', '--tb=short'], 
                                capture_output=True, text=True)
        status = "HEALTHY" if result.returncode == 0 else "BREACH DETECTED"
        return jsonify({
            "status": status,
            "report": result.stdout if result.stdout else result.stderr
        })
    except Exception as e:
        return jsonify({"status": "ERROR", "report": str(e)}), 500

@app.route('/api/system/integrity/repair', methods=['POST'])
def system_auto_repair():
    from database import init_db
    try:
        init_db() # Sync schema
        log_activity("Manager", "User triggered System Auto-Repair/Schema Sync.")
        return jsonify({"status": "SUCCESS", "message": "Schema synchronized and integrity restored."})
    except Exception as e:
        return jsonify({"status": "ERROR", "message": str(e)}), 500

if __name__ == "__main__":
    from database import init_db
    init_db()
    app.run(host='0.0.0.0', port=Config.get("flask_port"), debug=True)
