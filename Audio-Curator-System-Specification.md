# Audio Curator System - System Specification

**Project Name:** Audio Curator  
**Version:** 1.0 (MVP)  
**Status:** Planning/Specification Phase  
**Last Updated:** 2026-04-20  
**Author:** Trev (trevor@clancodner.co.uk)

---

## 1. Executive Summary

A **personal learning and content generation system** that aggregates knowledge from trusted creators across multiple domains (Photography, AI, ADHD/Resilience), extracts key insights using local Ollama, synthesizes them into structured podcast content, and manages a searchable audio library.

The system operates on two primary workflows:
1. **Automated podcast generation** from configured tracks (weekly/bi-weekly/2x-week)
2. **On-demand structured learning series** (10-lesson courses with sequential context)

All content is accessible via web interface, searchable via AI-powered chat, and backed up automatically to Synology NAS.

---

## 2. Core Philosophy & Principles

**Primary principle: Clarity First**
- Define terms, don't assume knowledge
- Show reasoning, not just conclusions
- Cut padding and speculation
- Target: ELI13 (Explain Like I'm 13) standard
- Respect attention: substance over sensationalism

**Learning approach:**
- ADHD-friendly (visual, chunked, out-of-mind concerns addressed)
- Practical mastery over theory
- Signal over noise
- Synthesis over passive consumption

---

## 3. System Architecture

### 3.1 Core Components

```
┌─────────────────────────────────────────────────────────────┐
│                    INPUT LAYER                              │
├─────────────────────────────────────────────────────────────┤
│ • Local Obsidian Vault (existing knowledge)                 │
│ • YouTube channels (auto-ingest via transcript service)     │
│ • Podcast feeds (RSS)                                       │
│ • Manual inputs (drop URL / paste transcript)               │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│              EXTRACTION & PROCESSING LAYER                  │
├─────────────────────────────────────────────────────────────┤
│ • Ollama (local AI) - wisdom extraction                     │
│ • Domain-specific extraction rules                          │
│ • Creator attribution & tagging                            │
│ • Transcript storage & indexing                            │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│              SYNTHESIS LAYER                                │
├─────────────────────────────────────────────────────────────┤
│ • Podcast track synthesis (weekly/scheduled)                │
│ • Course lesson synthesis (on-demand, sequential)           │
│ • Cross-creator insights & patterns                         │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│              OUTPUT & STORAGE LAYER                         │
├─────────────────────────────────────────────────────────────┤
│ • Text scripts (markdown)                                   │
│ • MP3 files (TTS: system or ElevenLabs voice clone)        │
│ • ID3-tagged audio (metadata embedded)                      │
│ • Transcripts (searchable)                                  │
│ • SQLite metadata database                                  │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│            BACKUP & DISTRIBUTION LAYER                      │
├─────────────────────────────────────────────────────────────┤
│ • Local storage: ~/Library/Application Support/[AppName]/   │
│ • Automated backup: Synology NAS (192.168.1.5)             │
│ • Publishing: Manual export to internal network/web         │
└─────────────────────────────────────────────────────────────┘
```

### 3.2 Deployment

- **Platform:** macOS (Mac mini, running continuously)
- **Runtime:** Python agent
- **Database:** SQLite (single file, portable)
- **Web UI:** Flask (local network access)
- **Local AI:** Ollama (pre-installed)
- **Storage:** Local directory + NAS backup
- **TTS:** System TTS (free) + ElevenLabs (optional, ~$5-20/month)

### 3.3 Data Flow

```
SOURCE → TRANSCRIPT → SANITIZE → EXTRACT → SYNTHESIZE → TTS → MP3 → LIBRARY → BACKUP (NAS)
  ↓                       ↓             ↓                        ↓
Vault              Domain rules   Clean/Punctuat     Script generation      Search/Chat
Feeds              Creator tags   Term correction    Context awareness       AI assistant
Manual             Metadata       Deduplication      Voice selection (Persona)
```

---

## 4. Core Features

### 4.1 Podcast Track Management

**What it is:** Configured channels that auto-generate audio podcasts on a schedule

**Configuration per track:**
- Track name (e.g., "Photography Fundamentals", "AI for Non-Engineers")
- Description
- Source material:
  - Vault folders (e.g., `Photography/Sean Tuck/`)
  - Specific creators (tag-based)
  - RSS feeds / YouTube channels
- Extraction rules (what counts as "wisdom" for this domain)
- Synthesis frequency:
  - Weekly
  - Bi-weekly
  - 2x per week
- Output voice (Persona Mapping):
  - Host: Selected Voice (e.g., System/Daniel)
  - Expert: Selected Voice (e.g., ElevenLabs/Trev-Clone)
- Attribution toggle (show creator names or not)

**Automation:**
- Scheduled job runs on configured day/time (Monday 9am, Wednesday 6pm, etc.)
- Checks for new sources added since last synthesis
- If threshold met (3+ new items default), notifies user: "Ready to regenerate?"
- User manually triggers regeneration when desired

**Approval & Editing Workflow:**
1. System generates podcast script (2-person conversational format)
2. Script stored as "original" version in database
3. User can review script before TTS:
   - Read through in web interface
   - Approve as-is, OR
   - Manually edit script (web editor)
4. Once approved, converts to MP3 with selected voice
5. Exports to `~/Documents/Audio_Exports/[Domain]/` with date stamp
6. Stores in library with metadata

**Output:**
- Single MP3 per regeneration cycle (date-stamped)
- Transcript (markdown, paired with MP3)
- Metadata: creation date, version number, creators, tags, duration, approval notes
- Both original and final scripts stored in database for comparison

---

### 4.2 Learning Series / Courses

**What it is:** Structured, on-demand educational content (10 lessons, ~15 min each) where each lesson builds on previous ones

**Configuration per course:**
- Course title (e.g., "Photography Exposure Mastery", "AI Agents 101")
- Learning objectives (1-2 sentences per lesson)
- Progression map (how lessons build on each other)
- Source material:
  - Vault folders
  - Specific creators
  - External sources
- Target audience / depth
- Number of lessons (default 10)
- Target length per lesson (~15 min)

**Generation (On-Demand):**
- User manually triggers "Generate Course"
- System creates lesson 1 script with full context
- Generates lesson 2 script with reference to lesson 1 ("In lesson 1 we learned X, now we're building on that...")
- Continues through lesson 10, each aware of prior lessons via the **Lesson Ledger** (a cumulative summary of all key concepts and terminology established in lessons 1-N).

**Approval & Editing Workflow:**
1. All 10 lesson scripts generated and stored as "original" versions
2. User can review each lesson before TTS:
   - Read through in web interface with **Diff/Redline View** (compare AI original vs. your edits)
   - Approve as-is, OR
   - Manually edit script (web editor)
3. Once all lessons approved (or as you approve them):
   - Converts to MP3 with selected voice
   - Exports to `~/Documents/Audio_Exports/Courses/[Course-Name]/`
4. Course status updates: draft → pending_approval → approved → published

**Output:**
- 10 individual MP3 files per course:
  - Filename: `[Course-Name]-Lesson-01-[Title].mp3` (date-stamped if regenerated)
  - Format: Properly ID3-tagged with:
    - Title: "Lesson 1: [Title]"
    - Artist: "Audio Curator"
    - Album: "[Course Name]"
    - Track: 1/10
    - Genre: Educational
    - Comments: Learning objectives for this lesson
  - Each MP3 paired with transcript (.md file)
- Course metadata file (course-metadata.json): objectives, progression, creation date, lesson list
- Database tracks: both original and final scripts, approval dates, edits made

---

### 4.3 Library & Asset Management

**What it is:** Searchable, organized repository of all generated content, including **Deduplication Logic** to ensure sources aren't processed twice.

**Deduplication Strategy:**
- Ingestion phase checks `Title + Duration` hash against database.
- If high similarity detected (>90% threshold), flags item for "Review for Duplicate" instead of auto-processing.

**Displays:**
- List of all generated podcasts + course lessons
- For each item:
  - Title + version (if regenerated)
  - Creation/modification dates
  - Duration
  - Source creators (normalized names)
  - Tags/domains
  - Type (podcast, course lesson)
  - Status (draft / pending / approved / published)
  - Transcript availability
  - Play button (web UI audio player)

**Search capabilities:**
- Full-text transcript search ("exposure triangle", "consistency in art")
- Metadata search:
  - Creator name (normalized, handles variants like "Sean Tuck" / "Sean Tucker")
  - Domain ("Photography", "AI", "ADHD")
  - Date range
  - Tag
  - Source (course vs. podcast)
  - Course name
  - Status (approved, draft, etc.)

**Filtering:**
- By creator
- By domain
- By date (newest first as default)
- By type (podcast / course lesson)
- By course (if applicable)
- By status (show drafts, approved only, etc.)
- By version (latest only, or all versions)

**Playback & Organization:**
- Web UI audio player (play directly in browser)
- Download option (save MP3 locally)
- Default view: chronological (newest first)
- Alternative views:
  - By creator
  - By course
  - By domain
  - By status (for approval workflow)
- Listen history (tracks which lessons you've played)

---

### 4.4 AI Assistant / Chat Interface

**What it is:** Conversational query system against accumulated knowledge

**Searches against:**
- Your Obsidian vault notes
- All generated podcast transcripts
- All generated course lesson transcripts

**Example queries:**
- "What did Sean Tucker say about composition?"
- "Give me 5 photography tips for low-light situations"
- "What's the difference between task and job in AI agents?"
- "What ADHD frameworks have I learned?"
- "How do I use RAG in practical applications?"

**Responses:**
- Direct answers with citations (which creator, which podcast/lesson)
- Cross-references between sources
- Links to full content in library

**Technical approach:**
- Query embedding against knowledge base
- RAG (Retrieval-Augmented Generation) against transcripts + notes
- Ollama local inference (no external API calls needed)

---

### 4.5 Dashboard

**Overview page showing:**
- Total podcast tracks (count + list with next scheduled time)
- Total courses (count + list)
- **Regeneration Readiness Alerts:**
  - Tracks ready to regenerate (X new sources added since last synthesis)
  - Manual "Regenerate Now" button for each
  - Dismissed notifications
- Recent content (last 5 generated, with type/date/status)
- **Pending Approvals:**
  - Scripts awaiting your review
  - Count + quick links
- System status:
  - Last backup to NAS (date/time) + status
  - Last content ingestion (date/time)
  - Feed refresh status (daily automatic)
  - Any errors/alerts with detailed messages
  - iCloud sync status (if available)

---

## 5. User Interface (Web-based, Local Network)

### 5.1 Core Pages

**1. Dashboard** (Landing page)
- System overview
- Next scheduled syntheses
- Recent content
- Quick links to other sections

**2. Podcast Tracks Configuration**
- List all tracks with status:
  - Next scheduled synthesis (day + time)
  - Last synthesis date
  - New sources count since last synthesis
  - "Ready to regenerate" indicator
- Create new track (form with all fields from 4.1)
  - Schedule day/time picker (e.g., "Monday 09:00", "Wednesday 18:00")
  - Threshold setting (default: 3+ new sources)
- Edit track (modify schedule, sources, voice, extraction rules, etc.)
- Delete track
- Manual "Regenerate Now" button (trigger synthesis immediately)
- View synthesis history (all versions with dates)

**3. Learning Series / Courses**
- List all created courses with status:
  - Name + description
  - Status (draft / pending approval / approved / published)
  - Last generated date
  - Lesson count + completion status
- Create new course (form with objectives, progression, sources)
- Generate course (on-demand)
  - Shows generation progress (Generating lesson 1... 2... etc.)
  - View generation status (in progress / completed)
- **Approval Workflow:**
  - Review each lesson script before TTS
  - Edit scripts if needed (inline editor)
  - Approve individual lessons or entire course
  - View original vs. final script comparison (**Diff/Redline View**)
- Access generated course files (MP3s + transcripts)
- View all versions if course regenerated

**4. Library**
- List all generated content
- Search bar (full-text transcript search)
- Filter panel (creator, domain, date, type, course)
- For each item: title, date, duration, creators, tags
- Click to view transcript + download MP3
- Metadata display

**5. AI Assistant / Chat**
- Chat interface
- Query history
- Results with citations

**6. Settings / Admin**
- **System configuration:**
  - ElevenLabs API key (if using voice clone)
  - Voice cloning toggle + voice profile name
  - Default TTS engine (system vs. ElevenLabs)
  - NAS backup settings (IP, path, frequency)
  - Ollama connection settings + health check
  - Feed refresh frequency (default: daily)
  - Source deduplication toggle (default: ON)
  - Regeneration threshold (default: 3+ new sources)
  
- **Error Handling:**
  - Alert preferences (notify on: Ollama down, TTS failure, NAS unavailable, etc.)
  - Alert format: Detailed log message with:
    - What failed
    - When it failed
    - Suggested action
  - Retry settings (auto-retry, retry frequency)
  - Error log viewer (see past issues + resolutions)

- **Creator Name Normalization:**
  - View normalized creator names
  - Add custom name mappings (Sean Tuck → Sean Tucker, etc.)
  - Auto-normalize toggle

- **Backup & Sync:**
  - Backup status + last backup date/time
  - Manual backup trigger
  - NAS connection test
  - iCloud sync status (if available)
  - Backup history + restore points

- **Data Management:**
  - Total storage used (system + exports)
  - Retention settings (keep versions for X days)
  - Archive/delete old versions
  - Database maintenance/cleanup

- **Track management shortcuts**
- **Advanced:**
  - Ollama cache management
  - Log file viewer
  - System health diagnostics

---

## 6. Data Structure

### 6.1 SQLite Database Schema

**Tables:**

```
tracks
├─ id (PK)
├─ name (TEXT)
├─ description (TEXT)
├─ sources (JSON: list of vault folders + feeds)
├─ extraction_rules (TEXT: domain-specific)
├─ frequency (TEXT: weekly/biweekly/2x-week)
├─ schedule_day_time (TEXT: "Monday 09:00", "Wednesday 18:00", etc.)
├─ last_synthesis_at (DATETIME)
├─ next_synthesis_at (DATETIME)
├─ content_added_since_last (INT: count of new sources)
├─ tts_voice (TEXT: system/elevenlabs)
├─ use_creator_attribution (BOOLEAN)
├─ created_at (DATETIME)
├─ updated_at (DATETIME)
├─ persona_mapping (JSON: {host: voice_id, expert: voice_id})

courses
├─ id (PK)
├─ name (TEXT)
├─ description (TEXT)
├─ learning_objectives (TEXT: JSON array, 10 items)
├─ progression_map (TEXT: how lessons build on each other)
├─ sources (JSON: vault folders + creators)
├─ created_at (DATETIME)
├─ generated_at (DATETIME: when last generated)
├─ status (TEXT: draft/pending_approval/approved/published)
├─ lesson_ledger (TEXT: JSON array of summaries for context chaining)

generated_content
├─ id (PK)
├─ type (TEXT: podcast/course_lesson)
├─ track_id (FK: if podcast)
├─ course_id (FK: if course lesson)
├─ lesson_number (INT: if course)
├─ title (TEXT)
├─ original_script (TEXT: before user editing)
├─ final_script (TEXT: after user editing)
├─ transcript (TEXT)
├─ creators (JSON: array of creator names, normalized)
├─ tags (JSON: array of tags)
├─ duration_seconds (INT)
├─ mp3_filename (TEXT)
├─ transcript_filename (TEXT)
├─ status (TEXT: draft/pending_approval/approved/published)
├─ version_number (INT: 1, 2, 3 for regenerations)
├─ generation_date (DATETIME: when first created)
├─ approval_date (DATETIME: when approved)
├─ approval_notes (TEXT: user notes on approval)
├─ edits_made (BOOLEAN)
├─ edit_summary (TEXT: description of changes made)
├─ tts_engine_used (TEXT)
├─ source_ids (JSON: references to vault notes / feeds used)
├─ created_at (DATETIME)
├─ updated_at (DATETIME)

notifications
├─ id (PK)
├─ track_id (FK)
├─ type (TEXT: regeneration_ready/synthesis_complete/synthesis_error)
├─ message (TEXT: "Track [Name] has 5 new items, ready to regenerate?")
├─ new_sources_count (INT)
├─ user_action (TEXT: approved/dismissed/pending)
├─ action_date (DATETIME)
├─ created_at (DATETIME)

sources
├─ id (PK)
├─ type (TEXT: vault_folder/youtube_channel/podcast_feed/manual)
├─ name (TEXT)
├─ url_or_path (TEXT)
├─ creator_name (TEXT: normalized, e.g. "Sean Tucker")
├─ domain (TEXT: photography/ai/adhd/other)
├─ enabled (BOOLEAN)
├─ last_ingested_at (DATETIME)
├─ new_items_count (INT: since last synthesis)
├─ created_at (DATETIME)
├─ content_hash (TEXT: MD5/SHA of Title + Duration for deduplication)

synthesis_history
├─ id (PK)
├─ content_id (FK)
├─ synthesis_date (DATETIME)
├─ status (TEXT: success/error)
├─ error_message (TEXT: if status = error)
├─ sources_used (JSON: which sources contributed)
├─ duration_seconds (INT)
├─ tts_engine (TEXT)
├─ notes (TEXT: user/system notes)

playback_history (optional)
├─ id (PK)
├─ content_id (FK)
├─ user_id (TEXT: placeholder for future multi-user)
├─ last_played_at (DATETIME)
├─ completion_status (TEXT: not_started/partial/completed)
├─ listen_duration_seconds (INT)

transcripts_indexed
├─ id (PK)
├─ content_id (FK: generated_content)
├─ full_text (TEXT: for search indexing)
├─ search_vector (VECTOR: for semantic search, optional)
```

### 6.2 File Structure

**System Storage (Local):**
```
~/Library/Application Support/AudioCurator/
├── database.sqlite                    # SQLite DB (all metadata)
├── config.json                        # System config
├── scripts/
│   ├── podcasts/
│   │   ├── photography-2026-04-20-original.md    (before editing)
│   │   ├── photography-2026-04-20-final.md       (after approval)
│   │   └── ...
│   └── courses/
│       └── photography-exposure-mastery/
│           ├── Lesson-01-original.md
│           ├── Lesson-01-final.md
│           └── ...
├── logs/
│   ├── synthesis.log
│   ├── extraction.log
│   ├── backup.log
│   └── approval.log
└── cache/
    └── ollama_cache/                  # Ollama embeddings cache
```

**Export/Distribution (iCloud synced):**
```
~/Documents/Audio_Exports/
│
├── Photography/
│   ├── 2026-04-20-Photography-Fundamentals.mp3
│   ├── 2026-04-20-Photography-Fundamentals.md
│   ├── 2026-04-27-Photography-Fundamentals.mp3    (regenerated)
│   ├── 2026-04-27-Photography-Fundamentals.md
│   ├── 2026-04-18-Composition-Deep-Dive.mp3
│   ├── 2026-04-18-Composition-Deep-Dive.md
│   └── ...
│
├── AI/
│   ├── 2026-04-20-AI-Agents-Concepts.mp3
│   ├── 2026-04-20-AI-Agents-Concepts.md
│   └── ...
│
├── ADHD/
│   └── ...
│
└── Courses/
    ├── Photography-Exposure-Mastery/
    │   ├── Lesson-01-Exposure-Triangle.mp3
    │   ├── Lesson-01-Exposure-Triangle.md
    │   ├── Lesson-02-Aperture-Deeper.mp3
    │   ├── Lesson-02-Aperture-Deeper.md
    │   ├── ... (Lessons 03-10)
    │   └── course-metadata.json
    │
    └── [Other courses...]
```

### 6.3 Backup & Sync Strategy

**Belt and Braces approach:**

**1. Synology NAS Backup (Complete System Recovery)**
- Target: `/volume1/backups/audio-curator/`
- Frequency: Daily (configurable)
- Method: rsync (incremental, efficient)
- **Includes everything:**
  - SQLite database (entire file)
  - All scripts (original + final)
  - All generated MP3s
  - All transcripts
  - Config files
  - Logs
- Versioning: Timestamped backups (keep last 30 days by default)

**2. iCloud Sync (Export Distribution + Secondary Backup)**
- Path: `~/Documents/Audio_Exports/`
- Synced automatically by macOS iCloud Drive
- **Includes:**
  - All MP3 files (by domain folder + courses)
  - All transcripts (paired with MP3s)
  - Course metadata files
- **Benefits:**
  - Accessible from iPad, iPhone, other Macs
  - Secondary backup of all export content
  - Distribution-ready files always synced
- **Not synced:** System folder, database, scripts (too large, NAS backup sufficient)

**Recovery Scenarios:**
- **Mac rebuilt:** Restore from NAS backup (~/Library/Application Support/AudioCurator/) → complete system recovery
- **Lost exports:** Restore from iCloud (~/Documents/Audio_Exports/) or NAS
- **Full disaster:** NAS has everything; recreate from there
- **Partial loss:** iCloud has exports, NAS has system → both recoverable independently

---

## 7. Technology Stack

| Component | Technology | Notes |
|-----------|-----------|-------|
| **Platform** | macOS | Mac mini, runs 24/7 |
| **Runtime** | Python 3.10+ | Local execution |
| **Web Framework** | Flask | Lightweight, sufficient for local use |
| **Database** | SQLite | Portable, single file, zero setup |
| **AI/Extraction** | Ollama (local) | Runs on Mac mini, no cloud dependency |
| **TTS: Free** | System TTS (macOS) | Built-in, native |
| **TTS: Premium** | ElevenLabs API | Voice cloning + professional quality |
| **Scheduling** | APScheduler (Python) | In-process scheduling for syntheses |
| **Backup** | rsync | Efficient, incremental backup to NAS |
| **Frontend** | HTML/CSS/JavaScript | Simple, responsive design |
| **Search** | SQLite FTS (full-text search) | Built-in, no external dependency |

---

## 8. Domain-Specific Extraction Rules

### 8.1 Photography

**Extraction rules:**
- What counts as wisdom:
  - Compositional principles + reasoning
  - Technical mastery (exposure, focus, etc.)
  - Philosophical approaches to vision development
  - Creator-specific methodologies
- Creator attribution: **ENABLED** (understanding different approaches matters)
- Key tags: composition, exposure, light, technique, vision, consistency

**Sources (initial):**
- Vault: `Photography/Sean Tuck/`, `Photography/Thomas Heaton Photo/`, etc.
- YouTube channels: Sean Tucker, Thomas Heaton, That Icelandic Guy
- Creator voices matter for learning different philosophies

### 8.2 AI

**Extraction rules:**
- What counts as wisdom:
  - Conceptual breakdowns (RAG, agents, fine-tuning, etc.)
  - Capability maps (what AI is/isn't good at)
  - Practical use cases + constraints
  - Building patterns + workflows
  - Hype filter (separating novelty from substance)
- Creator attribution: **OPTIONAL** (principles more important than who said it)
- Key tags: concepts, use-cases, limitations, practical-patterns, building

**Sources (initial):**
- Vault: `AI-Insights/Nate B Jones/`, `AI-Insights/Matthew Berman/`, etc.
- YouTube channels: Nate B Jones, Matthew Berman, etc.
- Focus: Clear explanations (not speculation)

### 8.3 ADHD / Resilience

**Extraction rules:**
- What counts as wisdom:
  - Frameworks + methodologies
  - Actionable strategies
  - Neuroscience-backed insights
  - Real-world applications
  - Acceptance + self-compassion principles
- Creator attribution: **OPTIONAL**
- Key tags: frameworks, strategies, acceptance, resilience, self-compassion

**Sources (initial):**
- Vault: `ADHD-Productivity/` (deep existing notes)
- External: Brené Brown (vulnerability), ADHD coaches, lived experience

---

## 8.5 Approval & Editing Workflow

**Podcast Track Synthesis Approval:**

1. **Generation Phase**
   - System generates script (original version)
   - Stored in database as "pending_approval"
   - User notified: "Podcast script ready for review"

2. **Review Phase** (in web UI)
   - User opens "Podcast Scripts - Pending Approval"
   - Reads through script (2-person dialogue format)
   - Sees metadata: sources used, creators referenced, tags

3. **Decision Phase** (user chooses one):
   - **Approve as-is** → Proceed to TTS
   - **Edit script** → Opens inline editor
     - Can modify dialogue, add/remove sections
     - Changes tracked in database
     - Save and re-review if needed
   - **Reject & regenerate** → Script discarded, ask system to regenerate

4. **Finalization Phase**
   - User marks script as "Approved"
   - System converts to MP3 (TTS)
   - Exports to `~/Documents/Audio_Exports/[Domain]/`
   - Status updates: draft → approved → published
   - Original + final scripts stored for comparison

**Learning Series Course Approval:**

Same workflow but applied to each of 10 lessons:
- Generate all 10 lesson scripts
- User reviews lessons 1-10 (in order or as time permits)
- Can edit individual lessons
- Once lesson approved, can process to TTS
- Final approval only after all lessons reviewed + approved

**Database tracking:**
- `original_script` — As generated by system
- `final_script` — After user editing (if any)
- `status` — draft / pending_approval / approved / published
- `edits_made` — BOOLEAN flag
- `edit_summary` — User notes on changes
- `approval_date` — When user approved

---

## 9. Prompt Engineering (Ollama Instructions)

### 9.0 Transcript Sanitization Prompt Template

```
You are a transcription cleaner. Your goal is to take a raw, unpunctuated transcript (often with errors) and make it readable for wisdom extraction.

Rules:
1. Add proper punctuation and sentence structure.
2. Correct domain-specific terms for [DOMAIN] (e.g., "RAG", "Ollama", "Aperture").
3. Remove filler words (um, uh, you know) but keep the full meaning.
4. If a word is clearly a hallucination/error, use [SIC] or best-guess correction.
5. Do NOT summarize yet; just clean the text.

Transcript:
[RAW_TRANSCRIPT]
```

### 9.1 Extraction Prompt Template

```
You are extracting wisdom from educational content. Target: ELI13 clarity.

Domain: [DOMAIN]
Creator: [CREATOR]
Content title: [TITLE]
Content: [TRANSCRIPT]

Extract:
1. Key Ideas (3-5 core concepts, clearly explained)
2. Practical Takeaways (actionable insights)
3. Surprising/Counterintuitive Points (challenge assumptions)
4. Quotes Worth Keeping (1-3 direct quotes)
5. One-Sentence Takeaway
6. If You Only Have 2 Minutes (summary)

Rules:
- Define technical terms as you use them
- Show reasoning, not just conclusions
- Cut speculation; keep substance
- Use concrete examples
- Format as markdown
```

### 9.2 Podcast Synthesis Prompt Template

```
You are generating a conversational podcast script (2-person dialogue).

Speakers: Host (you) + Expert (conversational, knowledgeable)
Target length: 10-15 minutes (~2000-2500 words)
Tone: Warm, clear, ELI13 level
Domain: [DOMAIN]
Track name: [TRACK_NAME]

Source material (wisdom extracted):
[EXTRACTED_POINTS_FROM_SOURCES]

Theme for this episode: [THEME]

Generate a script where:
- Host asks clear questions
- Expert explains (with examples)
- They reference specific creators/sources where relevant
- They build on previous episodes (mention lesson X if applicable)
- Dialogue feels natural, not scripted
- Each section is a learning unit

Format as markdown with speaker names:
## [TITLE]
**Host:** ...
**Expert:** ...
```

### 9.3 Course Lesson Prompt Template

```
You are generating an educational lesson for a 10-lesson course.

Course: [COURSE_NAME]
Lesson: [LESSON_NUMBER] of 10
Title: [LESSON_TITLE]
Learning objective: [OBJECTIVE]

[SUMMARY_OF_LESSONS_1_TO_N-1]

**Lesson Ledger (Cumulative Context):**
[LEDGER_CONTENT]

This lesson should:
- Build on previous learning
- Introduce [MAIN_TOPIC]
- Go deeper into [SPECIFIC_AREA]
- Reference lesson [N-1] concepts where applicable
- Set up for lesson [N+1]

Source material:
[EXTRACTED_WISDOM]

Generate a 15-minute lesson script (conversational, clear, examples).
Format as markdown dialogue.
```

---

## 10. MVP Scope

**In MVP (v1.0):**
- ✅ Core architecture (Python agent, SQLite, Flask web UI)
- ✅ Podcast track configuration + auto-generation
- ✅ Learning series / course generation (on-demand)
- ✅ Library with search + filtering
- ✅ AI assistant / chat interface
- ✅ Dashboard
- ✅ Backup to NAS (rsync)
- ✅ System TTS output (free)
- ✅ ElevenLabs voice cloning (optional, requires API key)
- ✅ Web UI (basic but functional)

**Not in MVP (future iterations):**
- ❌ Video generation (focus: audio only)
- ❌ Mobile app (web UI on local network sufficient)
- ❌ Advanced analytics (engagement tracking, etc.)
- ❌ Multi-user support (single-user system)
- ❌ Public publishing (internal only for now)
- ❌ Custom voice models beyond ElevenLabs
- ❌ Advanced semantic search (basic full-text sufficient for MVP)

---

## 10.5 Error Handling & Alerting

**Error scenarios & responses:**

| Scenario | Alert Type | Message | Action |
|----------|-----------|---------|--------|
| Ollama unavailable | Error | "Ollama not responding. Check if running: `ollama serve`. Auto-retry in 5 min." | Log, retry, continue monitoring |
| TTS engine fails | Error | "System TTS failed on lesson 3. Details: [error]. Try ElevenLabs or retry." | Pause job, notify, wait for action |
| NAS backup unreachable | Warning | "Synology NAS (192.168.1.5) unreachable. Last backup: 2 days ago. Check network." | Log, retry at next scheduled backup |
| Source feed timeout | Warning | "YouTube feed for [channel] timed out. Using cached data. Will retry tomorrow." | Log, use cached, retry |
| Insufficient space | Error | "Storage full. System/exports using [X]GB. Delete old versions or expand storage." | Notify, pause synthesis |
| Creator name conflict | Warning | "[Creator1] appears as both 'Name1' and 'Name2'. Add mapping in settings." | Normalize automatically or prompt user |

**All errors logged to:** `~/Library/Application Support/AudioCurator/logs/error.log`

**Notification delivery:**
- Dashboard alerts (sticky until cleared)
- Detailed error log in Settings > Error Handling
- System logs available for inspection

---

## 11. Implementation Notes

### 11.1 Development Approach

**Build strategy:**
- Single Python package (self-contained)
- Local Ollama for all AI work (no cloud API calls except ElevenLabs if used)
- SQLite for simplicity (no need for complex database)
- Flask web server (lightweight, runs on Mac mini)
- APScheduler for background jobs

**Key libraries:**
- `flask` — Web framework
- `sqlite3` — Database
- `apscheduler` — Job scheduling
- `requests` — HTTP requests (for feed ingestion)
- `markdown2` — Script formatting
- `pyttsx3` — System TTS
- `elevenlabs` — ElevenLabs API (optional)
- `ollama` — Local Ollama integration

### 11.2 Deployment

**Local network access:**
- Flask runs on `http://[mac-mini-ip]:5000` (or configured port)
- Accessible from any device on home network
- No internet required (except ElevenLabs API if used)

**Automatic startup:**
- macOS LaunchAgent to start app at boot
- Continuous background process
- Scheduled jobs run automatically

### 11.3 Maintenance & Iteration

**Logging:**
- Synthesis logs (success/errors)
- Extraction logs
- Backup logs
- Viewable in web UI (optional) or via `~/Library/Application Support/AudioCurator/logs/`

**Monitoring:**
- Dashboard shows last synthesis date
- Backup status visible
- Error alerts in system logs

**Iteration points:**
- Extraction rules per domain (tune based on quality)
- Prompt templates (refine for better output)
- TTS voice selection (experiment with ElevenLabs)
- Synthesis frequency (adjust based on workload)

---

## 13. Success Criteria

**The system is working well if:**

1. ✅ System notifies you when tracks are ready to regenerate (smart alerts, not overwhelming)
2. ✅ You can review & edit scripts before audio generation (approve/reject workflow works)
3. ✅ Podcasts are generated on your schedule (Monday 9am, Wednesday 6pm, etc.)
4. ✅ You listen to podcasts without friction (available in web UI player + library, searchable)
5. ✅ Course lessons generated on-demand, sequential context preserved across all 10 lessons
6. ✅ You can edit individual lesson scripts before final approval
7. ✅ AI chat answers your questions with relevant, cited sources from vault + generated content
8. ✅ Library is organized by domain (Photography, AI, ADHD folders) with flat naming
9. ✅ Courses stored in their own folder structure with proper ID3 tags + transcripts paired
10. ✅ Dual backup working: NAS has everything, iCloud syncs exports folder
11. ✅ Mac rebuild recovery works: restore from NAS, everything restored
12. ✅ Creator names normalized (Sean Tuck / Sean Tucker handled correctly)
13. ✅ Source deduplication working (no duplicate extraction from multiple sources)
14. ✅ Error handling alerts clear & actionable (know what failed and why)
15. ✅ Audio quality acceptable (TTS is clear, transcripts accurate)
16. ✅ You're actually using it (learning from it, acting on insights, not abandoned)

---

## 14. Decisions Locked

✅ **Approval Workflow** — Manual review & edit before TTS (quality control)
✅ **Manual Regeneration** — User triggers, not automatic (control + intentional)
✅ **Smart Notifications** — "Track ready to regenerate when X+ new sources" (not pushy)
✅ **Version Handling** — Date-stamped files, keep all versions (can compare/revert)
✅ **Export Structure** — By domain (Photography, AI, ADHD) + separate Courses folder
✅ **Backup Strategy** — NAS (full system) + iCloud (exports only)
✅ **Feed Refresh** — Daily (small incremental checks, no large downloads)
✅ **Creator Normalization** — Handle variants automatically + manual mappings
✅ **Source Deduplication** — Automatically avoid processing same content twice
✅ **Error Handling** — Detailed alert messages (what, when, action)
✅ **Web UI Playback** — Listen directly in browser + download option
✅ **Scheduling Granularity** — Per-track day/time scheduling (Monday 9am, Wed 6pm, etc.)
✅ **Database Tracking** — All actions logged (scripts, approvals, edits, regenerations)
✅ **Transcript Sanitization** — Pre-processing step to add punctuation and fix typos
✅ **Lesson Ledger** — Context chaining to maintain narrative thread across courses
✅ **Persona Mapping** — Distinct voices for Host and Expert roles
✅ **Deduplication** — Title + Duration hashing to avoid processing repeats
✅ **Diff/Redline View** — UI comparison of original vs. edited scripts

## 15. Open Questions / Decisions Pending

1. **Transcript ingestion:**
   - YouTube: Use auto-captions or transcript API?
   - Podcasts: Use podcast transcript services, or manual?
   - Decision: Start with YouTube auto-captions + manual podcast transcripts

2. **Voice cloning:**
   - Record sample now or wait until system is built?
   - Decision: Record sample after system is functional, then integrate

3. **Search sophistication:**
   - Start with basic full-text search, add semantic search later?
   - Decision: MVP with FTS, iterate if needed

4. **Scheduling approach:**
   - Run syntheses in-process, or separate background worker?
   - Decision: APScheduler in-process (simpler for single machine)

5. **First domain priority:**
   - Which track/course to build first to validate concept?
   - Suggestion: Start with Photography (clear sources, you have existing vault)

---

## 16. Timeline & Next Steps

### Phase 0: Specification & Planning (COMPLETE)
- ✅ System design locked (architecture, features, philosophy)
- ✅ Specification document complete
- ✅ All decisions finalized
- ✅ Export structure defined
- ✅ Backup strategy defined
- ✅ Approval workflow designed
- ⏳ **Ready for build planning**

### Phase 1: Build Planning (Next)
- Scope MVP (which features for v1.0)
- Define build order (what builds first?)
- Estimate effort per phase
- Decide: Claude Code for development? Timeline?
- Set up development environment
- Create project structure + git repo

### Phase 2: Core Development (Foundation)
- Python agent + SQLite backend
- Database initialization + schema
- File system management (storage, exports)
- NAS backup automation + iCloud sync
- Feed ingestion pipeline (YouTube, podcasts, vault)
- Ollama integration (extraction + prompts)

### Phase 3: Podcast Generation (MVP Feature 1)
- Track configuration UI
- Synthesis scheduling (APScheduler)
- Script generation + approval workflow
- TTS integration (system + ElevenLabs)
- Export to ~/Documents/Audio_Exports/
- Basic library view

### Phase 4: Course Generation (MVP Feature 2)
- Course configuration
- Sequential lesson generation (with context)
- Approval workflow (per-lesson)
- Export course structure
- Course library view

### Phase 5: Advanced Features (Post-MVP)
- AI assistant / chat interface
- Advanced library search + filtering
- Dashboard + notifications
- Creator name normalization
- Source deduplication improvements
- Playback history tracking

### Phase 6: Polish & Iteration
- Testing + bug fixes
- Performance optimization
- UI refinement
- Error handling robustness
- Documentation + user guide
- Voice cloning integration (once sample recorded)

---

## 15. Appendix: File Templates

### 15.1 Podcast Script Structure (Markdown)

```markdown
# [Track Name] - [Date]

**Duration:** ~[minutes] minutes
**Speakers:** Host + Expert
**Theme:** [Topic]
**Sources:** [Creators mentioned]

---

## Opening (1 min)

**Host:** [Introduction, what we're covering today]

**Expert:** [Context-setting]

---

## Section 1: [Main Topic] (3-4 min)

**Host:** [Question]

**Expert:** [Explanation with examples]

---

## Key Takeaway

[Summary of main learning]

---

## What's Next?

**Host:** [Preview of next episode if applicable]

---

*Generated: [Date]*
*Sources: [Creator names, episode titles]*
```

### 15.2 Course Lesson Structure (Markdown)

```markdown
# [Course Name] - Lesson [N]: [Title]

**Learning objective:** [What you'll understand by the end]

**Building on:** Lesson [N-1] covered [topic]; we're now [going deeper/expanding to/building toward]

---

## Opening

**Host:** [Context about why this lesson matters]

---

## [Main Topic]

**Expert:** [Explanation]

---

## Practical Application

[How to use this in practice]

---

## Bridging to Next Lesson

[This sets up lesson [N+1] where we'll explore...]

---

*Lesson [N] of 10*
*Generated: [Date]*
*Duration: ~15 minutes*
```

---

**END OF SPECIFICATION**

---

**Document Status:** Ready for review & feedback  
**Next action:** User review + feedback → refinement → development planning
