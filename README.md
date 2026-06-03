# Chrissy AI - Medical Assistant

Chrissy AI is an advanced, voice-enabled, local AI medical and wellness assistant. It is designed to provide immediate health information, guide you through breathing exercises for relaxation, and offer a dedicated consultation view for finding local clinics.

Built with a **FastAPI** Python backend and a beautiful, glassmorphic **HTML/CSS/JS** frontend, Chrissy AI operates entirely locally on your machine, leveraging the power of **Ollama** for privacy-focused AI responses.

## Features
- 🎙️ **Real-time Voice Interaction:** Ask questions using your voice (wake-word enabled).
- 🧠 **Local LLM Processing:** Powered by Ollama (`gemma3:1b`) for complete data privacy.
- 🧘‍♀️ **Breathe Mode:** Immersive 4-7-8 breathing exercises with animated ethereal visuals and lo-fi audio.
- 🏥 **Consultation Mode:** View recommended local clinics directly in the app.
- 🔐 **Local Authentication:** Built-in SQLite database for secure user registration and login, including OTP-based password resets.

## Prerequisites
- Python 3.9+
- [Ollama](https://ollama.com/) installed and running on your system.

## Setup Instructions

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/chrissy-ai.git
   cd chrissy-ai
   ```

2. **Install dependencies:**
   It is recommended to use a virtual environment.
   ```bash
   pip install -r requirements.txt
   ```

3. **Start the Ollama AI Server:**
   Ensure Ollama is running and has the required model pulled:
   ```bash
   ollama pull gemma3:1b
   ollama serve
   ```

4. **Start the FastAPI Backend:**
   Run the main server file:
   ```bash
   python main.py
   ```

5. **Access the Application:**
   Open your browser and navigate to `http://127.0.0.1:7860`.

## Important Notes
- The SQLite database (`users.db`) is automatically created upon the first launch.
- If you intend to make this application public using tools like Ngrok, keep in mind that the AI processing relies on your local machine's hardware.
