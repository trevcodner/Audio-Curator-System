import ollama
from config import Config
from database import get_connection

class Processor:
    def __init__(self):
        self.reasoning_model = Config.get("model_reasoning")
        self.fast_model = Config.get("model_fast")
        self.client = ollama.Client(host=Config.get("ollama_url"))

    def sanitize_transcript(self, raw_transcript, domain):
        prompt = f"Clean and punctuate this transcript for {domain}:\n\n{raw_transcript}"
        response = self.client.generate(model=self.fast_model, prompt=prompt)
        return response['response']

    def chat_with_knowledge(self, query):
        conn = get_connection()
        cursor = conn.cursor()
        search_query = f"%{query}%"
        cursor.execute("SELECT name, url_or_path FROM sources WHERE name LIKE ? OR url_or_path LIKE ? LIMIT 3", (search_query, search_query))
        sources = cursor.fetchall()
        context = "".join([f"\nSource: {s['name']}\nReference: {s['url_or_path']}\n" for s in sources])
        prompt = f"Using context:\n{context}\n\nUser Query: {query}"
        response = self.client.generate(model=self.reasoning_model, prompt=prompt)
        return response['response']

    def generate_briefing_script(self, name, topic, extracted_wisdom):
        """Generate a high-density, executive discussion script."""
        prompt = f"""
        Generate a professional, high-density executive briefing discussion script for "{name}" on the topic: {topic}.
        
        WISDOM SOURCE MATERIAL:
        {extracted_wisdom}
        
        STRICT SCRIPT GUIDELINES:
        1. Only use two speakers: "Host" (summarizer) and "Expert" (analyst).
        2. The tone should be punchy, fact-dense, and executive-ready.
        3. Break down complex insights into actionable "briefs."
        4. Refer to the knowledge curatially: e.g., "The data suggests..." or "One key insight from the vault...".
        5. The format MUST be exactly "Speaker: Text" on each line.
        
        Generate a concise but powerful educational briefing.
        """
        response = self.client.generate(model=self.reasoning_model, prompt=prompt)
        return response['response']

    def generate_podcast_script(self, theme, track_name, domain, extracted_wisdom):
        prompt = f"""
        Generate a professional 2-person podcast script for {track_name} on the theme: {theme} ({domain}).
        
        WISDOM SOURCE MATERIAL:
        {extracted_wisdom}
        
        STRICT SCRIPT GUIDELINES:
        1. Only use two speakers: "Host" and "Expert".
        2. DO NOT use the name of the source author (e.g. {track_name}) as a speaker label.
        3. The Host should lead the conversation and the Expert should deep-dive into the wisdom.
        4. Refer to the knowledge curatially: e.g., "As the source notes..." or "There is a great point here about...".
        5. The format MUST be exactly "Speaker: Text" on each line.
        6. Interject [SFX: Subtle studio ambient] sparingly.
        
        Generate a compelling, high-density educational discussion.
        """
        response = self.client.generate(model=self.reasoning_model, prompt=prompt)
        return response['response']

    def extract_wisdom(self, content, creator, title, domain):
        prompt = f"Extract high-density, actionable wisdom from {title} by {creator} in the domain of {domain}. Focus on unique insights, specific techniques, and core philosophies. Content: {content}"
        response = self.client.generate(model=self.reasoning_model, prompt=prompt)
        return response['response']

    def generate_course_lesson(self, course_name, domain, lesson_num, lesson_title, objective, extracted_wisdom, ledger):
        prompt = f"""
        Generate a high-density course lesson for {course_name} (Lesson {lesson_num}: {lesson_title}).
        Domain: {domain}
        Lesson Objective: {objective}
        
        WISDOM SOURCE:
        {extracted_wisdom}
        
        PREVIOUS CONTEXT (Ledger):
        {ledger}
        
        STRICT SCRIPT GUIDELINES:
        1. Only use two speakers: "Host" (facilitator) and "Expert" (instructor).
        2. DO NOT use the source author's name as a speaker.
        3. Structure: Quick hook, core teaching from the wisdom, actionable recap.
        4. Format MUST be exactly "Speaker: Text" on each line.
        
        Generate educational content that feels personal and professional.
        """
        response = self.client.generate(model=self.reasoning_model, prompt=prompt)
        return response['response']

    def generate_ledger_summary(self, script):
        prompt = f"Summarize this for the ledger:\n\n{script}"
        response = self.client.generate(model=self.fast_model, prompt=prompt)
        return response['response']
