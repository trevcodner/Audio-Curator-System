# 🎙️ Audio Curator System (Stellar Studio)
**Professional Knowledge Synthesis & Audio Production Suite**

[![Project Status: Active](https://img.shields.io/badge/Status-Active-brightgreen.svg)](https://github.com/trevcodner/Audio-Curator-System)
[![Version](https://img.shields.io/badge/Version-2.0-blue.svg)](https://github.com/trevcodner/Audio-Curator-System)
[![OS](https://img.shields.io/badge/OS-macOS-black.svg)](https://github.com/trevcodner/Audio-Curator-System)

The **Audio Curator System** is a professional-grade, personal learning and content generation suite. It aggregates knowledge from your local Obsidian vault, YouTube transcripts, and RSS feeds, then uses local AI (Ollama) to extract key insights and synthesize them into high-fidelity, conversational audio podcasts and structured courses.

---

## 🌟 Core Features

### 🎙️ Multi-Track Podcasts
Automated conversational deep-dives (Host & Expert format) generated from your trusted source channels.
*   **Auto-Mining**: Automatically pulls relevant knowledge from your Obsidian Vault.
*   **Express Lane**: 1-click synthesis for high-velocity production.

### 🎓 Learning Series (Courses)
Structured, 10-lesson educational series where each lesson builds on the last.
*   **Context Chaining**: Lessons are aware of previous content via a "Lesson Ledger."
*   **Sequential Mastery**: Designed for ADHD-friendly, chunked learning.

### 🚥 Executive Briefings
High-density knowledge summaries mined directly from your private knowledge base.

### 📜 Master Review Deck
A surgical script editor that allows you to refine AI-generated logic before committing to final audio synthesis.
*   **Voice Personas**: Choose between Kokoro, System TTS, or ElevenLabs voices.
*   **Voice Previews**: Hear your Host and Expert before you ignite the production.

### 📂 Portable Studio (Self-Installing)
Built to be portable. Re-install your entire production environment on any Mac in minutes with the **Stellar Installer**.

---

## 🛠️ Technology Stack

*   **Core**: Python 3.9+ / Flask
*   **Intelligence**: [Ollama](https://ollama.ai/) (**Local Requirements**: Must be installed and running on your Mac)
*   **Voice**: [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) (Local TTS) / ElevenLabs API
*   **Database**: SQLite (Portable & Searchable)
*   **UI**: Modern Vanilla CSS + HTML5 (Zero Dependencies)
*   **Backup**: Automated Synology NAS Sync (Rsync)

---

## 🚀 Quick Start

### 0. Prerequisites
**Local Ollama**: You must have [Ollama](https://ollama.ai/) installed and running locally. The system uses local models (Gemma2, Llama3) to ensure 100% data privacy.

### 1. Installation
Run the **Stellar Installer** to set up your environment, virtual dependencies, and health checks:
```bash
bash install.sh
```

### 2. Launch the Studio
Double-click the **Studio Launcher** or run it from the terminal:
```bash
./Studio.command
```
*The Studio will automatically initialize the server and open your Dashboard in the default browser.*

---

## 🚦 Flight Simulator (Testing)
Ensure your system is 100% "Battle Ready" by running the diagnostic suite:
```bash
bash run_tests.sh
```

---

## 🛡️ License
Private Repository. Developed by [Trev](mailto:trevor@clancodner.co.uk).

---

> *"Clarity first. Signal over noise. Practical mastery over theory."* 🏟️🔥✨
