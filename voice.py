import os
import subprocess
import requests
import re
from mutagen.id3 import ID3, TIT2, TALB, TPE1, TRCK, COMM
from config import Config
from database import log_activity

class VoiceGenerator:
    def __init__(self):
        self.elevenlabs_api_key = Config.get("elevenlabs_api_key")
        self.default_engine = Config.get("default_tts_engine")
        self._kokoro_pipeline = None

    def generate_preview(self, voice_id, engine=None):
        """Generate a small audio preview for a specific voice."""
        engine = engine or self.default_engine
        temp_dir = "static/previews"
        os.makedirs(temp_dir, exist_ok=True)
        output_path = os.path.join(temp_dir, f"{voice_id}.mp3")
        
        # If preview exists, don't regenerate
        if os.path.exists(output_path): return f"/static/previews/{voice_id}.mp3"

        temp_wav = output_path.replace(".mp3", ".wav")
        text = "Hello, I am ready to host your production."
        
        try:
            if engine == "kokoro":
                pipeline = self._get_kokoro()
                generator = pipeline(text, voice=voice_id)
                import soundfile as sf
                import numpy as np
                all_audio = []
                for _, _, audio in generator: all_audio.append(audio)
                if all_audio:
                    combined = np.concatenate(all_audio)
                    sf.write(temp_wav, combined, 24000)
                    subprocess.run(["ffmpeg", "-y", "-i", temp_wav, "-b:a", "128k", output_path], check=True)
                    if os.path.exists(temp_wav): os.remove(temp_wav)
                    return f"/static/previews/{voice_id}.mp3"
            else:
                subprocess.run(["say", "-v", voice_id, "-o", temp_wav, text], check=True)
                subprocess.run(["ffmpeg", "-y", "-i", temp_wav, "-b:a", "128k", output_path], check=True)
                if os.path.exists(temp_wav): os.remove(temp_wav)
                return f"/static/previews/{voice_id}.mp3"
        except Exception as e:
            print(f"Preview Gen Error: {e}")
            return None
        return None

    def generate_audio(self, script_text, output_path, engine=None, metadata=None):
        """Generate audio from a multi-speaker script."""
        engine = engine or self.default_engine
        cleaned_lines = self._parse_script(script_text)
        
        if not cleaned_lines:
            log_activity("Voice", "Aborting: No spoken lines found in script.", "ERROR")
            return False

        # Generate the primary speech track
        speech_temp = output_path.replace(".mp3", "_speech.mp3")
        success = False
        if engine == "kokoro":
            success = self._generate_kokoro(cleaned_lines, speech_temp, metadata)
        else:
            success = self._generate_system_tts(cleaned_lines, speech_temp, metadata)

        if not success:
            if os.path.exists(speech_temp): os.remove(speech_temp)
            return False

        # Apply Music Bed if enabled
        if Config.get("enable_music_bed"):
            final_success = self._mix_music_bed(speech_temp, output_path)
            if os.path.exists(speech_temp): os.remove(speech_temp)
            if final_success:
                if metadata: self._add_metadata(output_path, metadata)
                return True
        else:
            os.rename(speech_temp, output_path)
            if metadata: self._add_metadata(output_path, metadata)
            return True
            
        return False

    def _mix_music_bed(self, speech_path, output_path):
        """Overlay background music with auto-ducking using FFmpeg sidechain compression."""
        music_path = Config.get("music_bed_path")
        volume = Config.get("music_volume") or 0.1
        
        if not music_path or not os.path.exists(music_path):
            log_activity("Voice", f"Music bed file not found: {music_path}. Proceeding with clean audio.")
            os.rename(speech_path, output_path)
            return True

        try:
            log_activity("Voice", "Mixing studio background track with auto-ducking...")
            # FFmpeg Command for Sidechain Ducking:
            # [1:a] as music, [0:a] as speech. 
            # sidechaincompress threshold determines when to duck.
            cmd = [
                "ffmpeg", "-y",
                "-i", speech_path,
                "-stream_loop", "-1", "-i", music_path, # Loop music infinitely
                "-filter_complex",
                f"[1:a]volume={volume}[music];[music][0:a]sidechaincompress=threshold=0.1:ratio=20[bg];[bg][0:a]amix=inputs=2:duration=shortest",
                "-b:a", "192k",
                output_path
            ]
            subprocess.run(cmd, check=True)
            return True
        except Exception as e:
            log_activity("Voice", f"Mixing Error: {e}", "ERROR")
            os.rename(speech_path, output_path)
            return True

    def _generate_kokoro(self, cleaned_lines, output_path, metadata):
        try:
            import soundfile as sf
            import numpy as np
        except ImportError:
            return self._generate_system_tts(cleaned_lines, output_path, metadata)

        pipeline = self._get_kokoro()
        if not pipeline: return False
        
        all_audio = []
        try:
            for speaker, text in cleaned_lines:
                voice = 'af_heart' if speaker.lower() == 'host' else 'am_adam'
                generator = pipeline(text, voice=voice)
                for _, _, audio in generator:
                    all_audio.append(audio)
            
            if all_audio:
                combined = np.concatenate(all_audio)
                temp_wav = output_path.replace(".mp3", ".wav")
                sf.write(temp_wav, combined, 24000)
                subprocess.run(["ffmpeg", "-y", "-i", temp_wav, "-b:a", "192k", output_path], check=True)
                if os.path.exists(temp_wav): os.remove(temp_wav)
                return True
        except Exception as e:
            log_activity("Voice", f"Kokoro Error: {e}", "ERROR")
            return False
        return False

    def _generate_system_tts(self, cleaned_lines, output_path, metadata):
        temp_files = []
        try:
            for i, (speaker, text) in enumerate(cleaned_lines):
                temp_file = f"{output_path}_seg_{i}.aiff"
                voice = "Siri" if speaker.lower() == "host" else "Daniel"
                subprocess.run(["say", "-v", voice, "-o", temp_file, text], check=True)
                temp_files.append(temp_file)
            if temp_files:
                filter_str = "".join([f"[{i}:a]" for i in range(len(temp_files))])
                concat_cmd = ["ffmpeg", "-y"]
                for f in temp_files: concat_cmd.extend(["-i", f])
                concat_cmd.extend(["-filter_complex", f"{filter_str}concat=n={len(temp_files)}:v=0:a=1[a]", "-map", "[a]", "-b:a", "192k", output_path])
                subprocess.run(concat_cmd, check=True)
                for f in temp_files: os.remove(f)
            return True
        except Exception as e:
            log_activity("Voice", f"System TTS Error: {e}", "ERROR")
            return False

    def _parse_script(self, script):
        """Clean the script and map any speaker name to available voices (Host/Expert)."""
        lines = script.split("\n")
        parsed = []
        speaker_map = {} # Maps any random name to 'host' or 'expert'
        
        for line in lines:
            # 1. Strip SFX markers
            line = re.sub(r'(\*\*)?\[SFX:[^\]]*\](\*\*)?', '', line).strip()
            if not line: continue

            # 2. Match speaker segments: "Name: Text" or "**Name:** Text"
            match = re.match(r"(?:\*\*)?([^:\*]+)(?:\*\*)?[:：]\s*(.*)", line)
            if match:
                raw_speaker, text = match.group(1).strip(), match.group(2).strip()
                if not text: continue
                
                # Dynamic Mapping: Keep things moving even if AI hallu-names
                lower_speaker = raw_speaker.lower()
                
                if lower_speaker not in speaker_map:
                    if "host" in lower_speaker or not speaker_map: # First speaker or Host-like
                        speaker_map[lower_speaker] = "host"
                    elif "expert" in lower_speaker or "expert" not in speaker_map.values(): # Second speaker or Expert-like
                        speaker_map[lower_speaker] = "expert"
                    else:
                        speaker_map[lower_speaker] = "host" # Fallback loop
                
                parsed.append((speaker_map[lower_speaker], text))
                
        return parsed

    def _add_metadata(self, file_path, metadata):
        if not file_path.endswith(".mp3"): return
        try:
            audio = ID3(file_path)
            if 'title' in metadata: audio['TIT2'] = TIT2(encoding=3, text=metadata['title'])
            if 'album' in metadata: audio['TALB'] = TALB(encoding=3, text=metadata['album'])
            if 'artist' in metadata: audio['TPE1'] = TPE1(encoding=3, text=metadata['artist'])
            if 'track' in metadata: audio['TRCK'] = TRCK(encoding=3, text=str(metadata['track']))
            audio.save(file_path)
        except Exception: pass
