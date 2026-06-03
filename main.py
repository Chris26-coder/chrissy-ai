# main.py - Chrissy AI Medical Assistant

import os
import sys
import io
import json
import random
import re
import asyncio
import threading
import urllib.request
from datetime import datetime
from typing import List, Dict, Optional, Tuple
import sqlite3
import bcrypt
import smtplib
from email.mime.text import MIMEText

# Enable UTF-8 encoding on Windows to prevent console emoji print crashes
if sys.platform.startswith("win"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

import numpy as np
import torch
import soundfile as sf
import edge_tts
from pydantic import BaseModel
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

from langchain_ollama import OllamaLLM
from rag_system import MedicalRAGSystem, is_medical_emergency, get_emergency_response

CONFIG = {
    "memory_file": "memory.json",
    "max_memory_turns": 10,
    "audio_sample_rate": 16000,
    "medical_disclaimer": (
        "⚕️ MEDICAL DISCLAIMER: I am an AI assistant and cannot provide medical "
        "diagnosis or treatment advice. For medical emergencies, contact emergency services immediately."
    ),
    "medical_docs": [
        # --- HEAD / NEUROLOGICAL ---
        "Headache: Potential causes include tension, dehydration, eye strain, sinusitis, migraine, high blood pressure, stress, lack of sleep, or caffeine withdrawal. Solutions: drink water, rest in a dark quiet room, apply a cold compress to the forehead, take OTC painkillers like ibuprofen or acetaminophen, manage stress, maintain regular sleep, limit screen time. See a doctor if headaches are sudden and severe, recurrent, or accompanied by fever, stiff neck, confusion, or vision changes.",
        "Migraine: Potential causes include genetic factors, hormonal changes, certain foods (aged cheese, alcohol, MSG), stress, bright lights, weather changes, or irregular sleep. Solutions: identify and avoid triggers, take prescribed triptans or OTC analgesics early, rest in a dark room, apply cold packs, stay hydrated, practice relaxation techniques. Seek medical help for migraines lasting over 72 hours or with neurological symptoms.",
        "Dizziness or vertigo: Potential causes include inner ear problems (BPPV, labyrinthitis), low blood pressure, dehydration, anemia, low blood sugar, anxiety, medication side effects, or cervical spine issues. Solutions: sit or lie down immediately, drink water, eat something if blood sugar is low, avoid sudden head movements, perform Epley maneuver for BPPV. See a doctor if dizziness is recurrent, severe, or accompanied by hearing loss, double vision, or fainting.",

        # --- CHEST / CARDIOVASCULAR ---
        "Chest pain: Potential causes include muscle strain, acid reflux (GERD), costochondritis, anxiety or panic attacks, pneumonia, pleurisy, angina, or heart-related issues. Solutions: if mild and suspected muscular, rest and apply heat; for acid reflux, take antacids and avoid spicy or fatty foods; for anxiety, practice deep breathing. IMPORTANT: if chest pain is severe, crushing, radiating to arm or jaw, or accompanied by shortness of breath and sweating, call emergency services immediately as it may indicate a heart attack.",
        "Heart palpitations: Potential causes include caffeine, stress, anxiety, dehydration, lack of sleep, anemia, thyroid disorders, or electrolyte imbalances. Solutions: reduce caffeine and alcohol intake, practice deep breathing and relaxation, stay hydrated, get adequate sleep, manage stress. See a doctor if palpitations are frequent, prolonged, or accompanied by chest pain, fainting, or shortness of breath.",
        "High blood pressure (hypertension): Potential causes include genetics, high sodium diet, obesity, lack of exercise, chronic stress, excessive alcohol, smoking, kidney disease, or sleep apnea. Solutions: reduce salt intake, eat more fruits, vegetables, and whole grains (DASH diet), exercise regularly (30 min most days), maintain healthy weight, limit alcohol, quit smoking, manage stress, take prescribed medications consistently.",

        # --- RESPIRATORY ---
        "Cough: Potential causes include common cold, flu, allergies, postnasal drip, asthma, acid reflux, bronchitis, pneumonia, or smoking. Solutions: stay hydrated, use honey and warm liquids for soothing, use a humidifier, try OTC cough suppressants or expectorants, avoid irritants and smoke. See a doctor if cough persists over 3 weeks, produces blood, or is accompanied by high fever or difficulty breathing.",
        "Sore throat: Potential causes include viral infections (common cold, flu), bacterial infections (strep throat), allergies, dry air, acid reflux, or vocal strain. Solutions: gargle with warm salt water, drink warm fluids (tea with honey), use throat lozenges, stay hydrated, use a humidifier, rest your voice. See a doctor if sore throat is severe, lasts more than a week, or is accompanied by high fever, rash, or difficulty swallowing.",
        "Shortness of breath: Potential causes include asthma, anxiety, anemia, obesity, pneumonia, COPD, heart failure, or allergic reactions. Solutions: practice pursed-lip breathing, sit upright, use a fan for airflow, take prescribed inhalers for asthma, manage anxiety with breathing exercises. Seek immediate medical attention if shortness of breath is sudden, severe, or accompanied by chest pain, blue lips, or confusion.",

        # --- STOMACH / DIGESTIVE ---
        "Stomach pain or abdominal pain: Potential causes include indigestion, gas, acid reflux, gastritis, food poisoning, constipation, IBS, ulcers, appendicitis, or gallstones. Solutions: eat smaller meals, avoid spicy and greasy foods, try antacids for acid reflux, drink peppermint or ginger tea, apply a warm compress, stay hydrated. See a doctor if pain is severe, persistent, localized to lower right abdomen, or accompanied by fever, vomiting blood, or inability to eat.",
        "Nausea and vomiting: Potential causes include food poisoning, stomach flu (gastroenteritis), motion sickness, pregnancy, migraines, medication side effects, overeating, or stress. Solutions: sip clear fluids slowly, try ginger tea or ginger candies, eat bland foods (BRAT diet: bananas, rice, applesauce, toast), avoid strong smells, rest. See a doctor if vomiting persists over 24 hours, contains blood, or is accompanied by severe abdominal pain or signs of dehydration.",
        "Acid reflux or heartburn (GERD): Potential causes include eating large meals, lying down after eating, spicy or fatty foods, obesity, pregnancy, smoking, certain medications, or hiatal hernia. Solutions: eat smaller frequent meals, avoid eating 2-3 hours before bed, elevate head of bed, avoid trigger foods (citrus, tomato, chocolate, coffee, alcohol), take OTC antacids or H2 blockers, maintain healthy weight.",
        "Constipation: Potential causes include low fiber diet, dehydration, lack of exercise, ignoring urge to go, certain medications (opioids, iron supplements), stress, or IBS. Solutions: increase fiber intake (fruits, vegetables, whole grains), drink plenty of water (8+ glasses daily), exercise regularly, establish a routine bathroom schedule, try OTC stool softeners or fiber supplements.",
        "Diarrhea: Potential causes include viral or bacterial infections, food intolerance (lactose, gluten), IBS, stress, medication side effects, or contaminated food/water. Solutions: stay well hydrated with water and oral rehydration solutions, eat bland foods (BRAT diet), avoid dairy, caffeine, and fatty foods, take OTC loperamide for non-infectious diarrhea. See a doctor if diarrhea lasts over 3 days, contains blood, or shows signs of dehydration.",

        # --- MUSCULOSKELETAL ---
        "Back pain: Potential causes include poor posture, muscle strain, herniated disc, sedentary lifestyle, heavy lifting, arthritis, sciatica, kidney problems, or stress. Solutions: maintain good posture, apply ice (first 48h) then heat, do gentle stretching and core strengthening exercises, take OTC anti-inflammatories (ibuprofen), use ergonomic furniture, stay active, maintain healthy weight. See a doctor if pain radiates down legs, is accompanied by numbness or weakness, or follows an injury.",
        "Joint pain: Potential causes include osteoarthritis, rheumatoid arthritis, gout, bursitis, tendinitis, injury, overuse, autoimmune conditions, or infections. Solutions: rest the affected joint, apply ice to reduce swelling, use compression wraps, elevate the joint, take OTC anti-inflammatories, do gentle range-of-motion exercises, maintain healthy weight. See a doctor if joint is red, hot, swollen, or if pain is severe and persistent.",
        "Neck pain: Potential causes include poor posture (especially from screens), sleeping position, muscle strain, whiplash, cervical spondylosis, herniated disc, or stress. Solutions: apply heat or ice, do gentle neck stretches and exercises, improve posture, adjust monitor to eye level, use a supportive pillow, take OTC painkillers, try massage. See a doctor if pain radiates to arms, causes numbness, or follows trauma.",
        "Hand or wrist pain: Potential causes include carpal tunnel syndrome, repetitive strain injury (RSI), arthritis, tendinitis, fracture, ganglion cyst, or de Quervain's tenosynovitis. Solutions: rest the hand, apply ice, use a wrist splint (especially at night), take OTC anti-inflammatories, do gentle stretching exercises, take breaks from repetitive tasks, use ergonomic equipment. See a doctor if numbness, tingling, or weakness persists.",

        # --- SKIN ---
        "Skin rash or itching: Potential causes include allergic reactions (contact dermatitis), eczema, fungal infections, insect bites, dry skin, psoriasis, stress, or medication reactions. Solutions: identify and avoid allergens, moisturize regularly, use OTC hydrocortisone cream for mild rashes, take antihistamines for itching, wear loose cotton clothing, avoid hot showers. See a doctor if rash is widespread, painful, blistering, or accompanied by fever.",
        "Acne: Potential causes include hormonal changes, excess oil production, clogged pores, bacteria, stress, diet (dairy, high-glycemic foods), or certain medications. Solutions: wash face twice daily with gentle cleanser, avoid touching face, use non-comedogenic products, try OTC benzoyl peroxide or salicylic acid treatments, maintain balanced diet, manage stress. See a dermatologist for severe or cystic acne.",

        # --- EYE / EAR ---
        "Eye strain or tired eyes: Potential causes include prolonged screen use, reading in poor light, incorrect prescription glasses, dry eyes, or lack of sleep. Solutions: follow the 20-20-20 rule (every 20 min, look at something 20 feet away for 20 seconds), adjust screen brightness, use artificial tears, blink frequently, ensure proper lighting, get eyes checked regularly.",
        "Ear pain: Potential causes include ear infection (otitis media or externa), earwax buildup, sinus infection, TMJ disorder, referred pain from teeth or throat, or changes in pressure. Solutions: apply warm compress to affected ear, take OTC pain relievers, use OTC ear drops for wax softening, keep ear dry, chew gum during altitude changes. See a doctor if pain is severe, accompanied by discharge or hearing loss, or persists over 2-3 days.",

        # --- MENTAL HEALTH ---
        "Anxiety: Potential causes include chronic stress, genetics, trauma, medical conditions (thyroid disorders), caffeine, substance use, or major life changes. Solutions: practice deep breathing and grounding techniques (5-4-3-2-1 method), exercise regularly, limit caffeine and alcohol, maintain regular sleep schedule, try mindfulness meditation, talk to trusted people, consider professional therapy (CBT) or medication if severe.",
        "Depression: Potential causes include genetics, brain chemistry imbalances, traumatic events, chronic illness, social isolation, hormonal changes, substance use, or major life stressors. Solutions: maintain daily routine, exercise regularly (even short walks help), eat nutritious food, maintain social connections, get adequate sleep, practice gratitude journaling, seek professional help (therapy and/or medication). Reach out to crisis helplines if having thoughts of self-harm.",
        "Insomnia or sleep problems: Potential causes include stress, anxiety, irregular sleep schedule, screen use before bed, caffeine, alcohol, chronic pain, medications, or sleep apnea. Solutions: maintain consistent sleep and wake times, create a dark and cool bedroom, avoid screens 1 hour before bed, limit caffeine after noon, try relaxation techniques or guided meditation, exercise earlier in the day, avoid heavy meals before bed.",
        "Stress: Potential causes include work pressure, financial worries, relationship issues, health concerns, major life changes, or information overload. Solutions: identify stressors and prioritize tasks, practice deep breathing and progressive muscle relaxation, exercise regularly, maintain social connections, set healthy boundaries, take regular breaks, consider mindfulness or yoga, seek professional counseling if overwhelmed.",

        # --- FATIGUE / GENERAL ---
        "Fatigue or tiredness: Potential causes include poor sleep, anemia, thyroid disorders (hypothyroidism), depression, dehydration, poor nutrition, diabetes, chronic fatigue syndrome, or sedentary lifestyle. Solutions: ensure 7-9 hours of quality sleep, eat balanced meals with iron-rich foods, stay hydrated, exercise regularly, manage stress, limit caffeine late in the day. See a doctor if fatigue is persistent, unexplained, or accompanied by weight changes, fever, or pain.",
        "Fever: Potential causes include viral infections (flu, COVID-19), bacterial infections, urinary tract infections, ear infections, inflammatory conditions, or heat exhaustion. Solutions: rest, drink plenty of fluids, take OTC fever reducers (acetaminophen or ibuprofen), use cool compresses, wear light clothing. See a doctor if fever exceeds 103F (39.4C), lasts more than 3 days, or is accompanied by severe headache, stiff neck, rash, or confusion.",
        "Dehydration: Potential causes include insufficient water intake, excessive sweating, diarrhea, vomiting, fever, diabetes, or diuretic medications. Solutions: drink water regularly throughout the day (aim for 8 glasses), consume foods with high water content (watermelon, cucumber), use oral rehydration solutions if moderately dehydrated, avoid excessive caffeine and alcohol. Seek medical help for severe dehydration (dark urine, dizziness, rapid heartbeat, confusion).",

        # --- ALLERGIES ---
        "Allergies (seasonal or food): Potential causes include pollen, dust mites, pet dander, mold, certain foods (nuts, shellfish, dairy, gluten), insect stings, or medications. Solutions: identify and avoid triggers, take OTC antihistamines (cetirizine, loratadine), use nasal corticosteroid sprays for seasonal allergies, keep windows closed during high pollen, shower after outdoor exposure, carry an epinephrine auto-injector if prescribed for severe allergies.",

        # --- URINARY ---
        "Urinary tract infection (UTI): Potential causes include bacteria entering the urethra, dehydration, holding urine too long, sexual activity, certain birth control methods, or weakened immune system. Solutions: drink plenty of water to flush bacteria, urinate frequently, take prescribed antibiotics, use OTC pain relievers for discomfort, drink unsweetened cranberry juice, avoid irritants (caffeine, alcohol, spicy food). See a doctor promptly for proper diagnosis and treatment.",

        # --- DIABETES ---
        "Diabetes symptoms and management: Potential causes of diabetes include genetics, obesity, sedentary lifestyle, poor diet, and pancreatic issues. Type 1 is autoimmune; Type 2 is often lifestyle-related. Symptoms include increased thirst, frequent urination, unexplained weight loss, fatigue, blurred vision, and slow-healing wounds. Solutions: monitor blood sugar regularly, follow a balanced low-glycemic diet, exercise regularly, take prescribed medications (insulin or metformin), maintain healthy weight, stay hydrated, get regular medical checkups.",

        # --- WEIGHT ---
        "Weight management: Potential causes of weight gain include overeating, sedentary lifestyle, hormonal imbalances (thyroid, PCOS), stress eating, poor sleep, medications (steroids, antidepressants), or metabolic conditions. Solutions: eat balanced meals with portion control, increase physical activity (150 min moderate exercise per week), drink water before meals, get adequate sleep, manage stress, keep a food diary, consult a nutritionist or doctor for persistent issues.",

        # --- NUTRITION ---
        "Nutritional deficiency: Common deficiencies include iron (causing anemia and fatigue), vitamin D (causing bone weakness and mood issues), vitamin B12 (causing fatigue and neurological symptoms), calcium (causing bone loss), and magnesium (causing muscle cramps). Solutions: eat a varied balanced diet, consider targeted supplements after blood tests, eat iron-rich foods (spinach, red meat, legumes), get safe sun exposure for vitamin D, consume dairy or fortified foods for calcium."
    ]
}

class MedicalMemoryManager:
    def __init__(self, memory_file: str = CONFIG["memory_file"]):
        self.memory_file = memory_file
        self.conversation_history = self._load_memory()

    def _load_memory(self) -> List[Dict]:
        try:
            if os.path.exists(self.memory_file):
                with open(self.memory_file, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception as e:
            print(f"⚠ Error loading memory: {e}")
        return []

    def _save_memory(self):
        try:
            with open(self.memory_file, "w", encoding="utf-8") as f:
                json.dump(self.conversation_history, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"⚠ Error saving memory: {e}")

    def add(self, user_text: str, ai_text: str):
        now = datetime.now().isoformat()
        self.conversation_history.append({"role": "user", "content": user_text, "timestamp": now})
        self.conversation_history.append({"role": "assistant", "content": ai_text, "timestamp": now})
        self._save_memory()

    def context_prompt(self, current_input: str) -> str:
        # Only inject recent context if it is clearly related to the current question
        # This prevents stale topic pollution (e.g. old chest pain answers leaking into a "hello" query)
        return f"The user says: {current_input}"

# Fallback LLM if Ollama is not installed or running
class FallbackMedicalLLM:
    def invoke(self, prompt: str) -> str:
        # Extract RAG context
        contexts = re.findall(r'-\s*(.*)', prompt)
        if contexts:
            main_context = contexts[0]
            # Strip prompt tags if any
            main_context = re.sub(r'\[.*?\]', '', main_context).strip()
            return (
                "💬 **[Local Knowledge Base Mode]**\n\n"
                f"According to our verified medical references:\n"
                f"* {main_context}\n\n"
                "⚠️ *Note: Ollama is currently offline. For custom clinical insights, please run 'ollama serve' with the gemma3:1b model.*"
            )
        else:
            return (
                "💬 **[Local Knowledge Base Mode]**\n\n"
                "I am running in local offline reference mode. I can provide verified guidelines on general wellness, nutrition, "
                "exercise, sleep hygiene, and symptoms of common conditions like colds, diabetes, and blood pressure.\n\n"
                "⚠️ *To enable complete conversational AI, please start Ollama ('ollama serve') and pull 'gemma3:1b'.*"
            )

# Initialize thread pool for async operations
import concurrent.futures
executor = concurrent.futures.ThreadPoolExecutor(max_workers=2)

# Initialize subsystems
print("🔄 Initializing medical knowledge base...")
rag_system = MedicalRAGSystem()

# Build the medical knowledge index
print("📚 Building medical knowledge index...")
try:
    rag_system.build_index(CONFIG["medical_docs"])
    print("✅ Knowledge base initialized successfully")
except Exception as e:
    print(f"⚠ Error building knowledge index: {e}")
    print("⚠ System will continue with basic functionality")

def is_ollama_running() -> bool:
    try:
        with urllib.request.urlopen("http://localhost:11434/", timeout=1) as response:
            return response.status == 200
    except Exception:
        return False

print("🔄 Loading LLM...")
if is_ollama_running():
    print("✅ Ollama detected. Loading gemma3:1b model...")
    try:
        llm = OllamaLLM(model="gemma3:1b", temperature=0.7)
    except Exception as e:
        print(f"⚠ Failed to load Ollama model, using local fallback: {e}")
        llm = FallbackMedicalLLM()
else:
    print("⚠ Ollama is not running. Activating fallback local medical database...")
    llm = FallbackMedicalLLM()

memory_manager = MedicalMemoryManager()
_last_llm_response: Optional[str] = None

# Helpers
AUDIO_DIR = "audio_responses"
os.makedirs(AUDIO_DIR, exist_ok=True)

def unique_filename(prefix="file", ext=".wav") -> str:
    return os.path.join(AUDIO_DIR, f"{prefix}_{random.randint(100000, 999999)}{ext}")

def ask_llm(user_text: str) -> str:
    global _last_llm_response

    # Emergency check
    if is_medical_emergency(user_text):
        return get_emergency_response()

    # Greeting check — respond formally without involving the LLM
    greeting_words = [
        "hello", "hi", "hey", "greetings", "good morning", "good afternoon",
        "good evening", "good day", "howdy", "hiya", "what's up", "whats up",
        "sup", "yo", "hola", "bonjour", "namaste", "salaam", "how are you",
        "how's it going", "how do you do", "nice to meet you", "pleased to meet you",
        "hey there", "hi there", "hello there", "good to see you", "what's going on",
        "how have you been", "long time no see", "morning", "evening", "afternoon"
    ]
    cleaned = user_text.strip().lower().rstrip("!?.,'\"")
    # Match if the entire input is a greeting, or starts with a greeting phrase
    is_greeting = (
        cleaned in greeting_words
        or any(cleaned.startswith(g) for g in greeting_words)
        or any(cleaned == g for g in greeting_words)
    )
    if is_greeting:
        import random as _rng
        greetings = [
            "Hello! I'm Chrissy, your personal health and wellness assistant. How may I assist you today?",
            "Good day! I'm Chrissy, here to help with your health and wellness questions. What can I do for you?",
            "Greetings! I'm Chrissy, your dedicated medical wellness assistant. Please feel free to share any health concerns you may have.",
            "Hello there! Welcome — I'm Chrissy, your health assistant. How can I help you today?",
            "Hi! It's wonderful to hear from you. I'm Chrissy, ready to assist with any health or wellness questions you might have.",
        ]
        return _rng.choice(greetings)

    # Build context + RAG
    context_prompt = memory_manager.context_prompt(user_text)
    enhanced = rag_system.enhance_prompt_with_rag(context_prompt, user_text)

    # Prompt Engineering — structured medical assistant output
    prompt_engineered = (
        "You are Chrissy, an expert and friendly medical wellness assistant.\n\n"
        "INSTRUCTIONS — follow this output format EXACTLY for any health or symptom query:\n"
        "1. Start with a single sentence acknowledging the user's specific symptom or concern.\n"
        "2. Then write a section called **Potential Causes:** with a short bullet list of 3-5 likely causes for their specific issue.\n"
        "3. Then write a section called **What You Can Do:** with a short bullet list of 3-5 practical home remedies, lifestyle changes, or OTC treatments.\n"
        "4. End with one sentence advising them to see a doctor if symptoms are severe or persistent.\n\n"
        "RULES:\n"
        "- Focus ONLY on the user's specific symptom. Do NOT give generic unrelated health advice.\n"
        "- Keep the total response under 120 words so it reads and speaks quickly.\n"
        "- Do NOT include greetings, meta-comments, prompt text, or repetitive disclaimers.\n"
        "- If the query is a simple greeting (hello, hi, hey), respond warmly in 1 sentence and ask how you can help.\n"
        "- Use **bold** for section headers only.\n\n"
        f"{enhanced}"
    )

    try:
        resp = llm.invoke(prompt_engineered)

        # Reinvoke if response repeats previous answer
        if _last_llm_response and resp.strip() == _last_llm_response.strip() and not isinstance(llm, FallbackMedicalLLM):
            resp = llm.invoke(prompt_engineered + "\n\n(Please rephrase concisely.)")

        # Light post-processing — only strip obviously unwanted LLM filler lines
        if not isinstance(llm, FallbackMedicalLLM):
            lines = resp.splitlines()
            filtered_lines = []
            for line in lines:
                stripped = line.strip()
                if not stripped:
                    continue
                skip_patterns = [
                    "i hope this helps", "hope this information",
                    "let me know if", "to summarize", "you asked about",
                    "regarding your question", "concerning the question"
                ]
                if any(pattern in stripped.lower() for pattern in skip_patterns):
                    continue
                filtered_lines.append(line)
            resp = "\n".join(filtered_lines)

    except Exception as e:
        return f"⚠ LLM error: {e}\n\n{CONFIG['medical_disclaimer']}"

    # Append disclaimer if needed
    health_terms = ["health", "medical", "doctor", "medication", "symptoms", 
                     "pain", "treatment", "condition", "disease", "allergy"]
    if any(t in user_text.lower() for t in health_terms) and "medical disclaimer" not in resp.lower():
        resp += f"\n\n{CONFIG['medical_disclaimer']}"

    _last_llm_response = resp
    return resp

def clean_text_for_tts(text: str) -> str:
    """Clean markdown and format text for TTS with natural pauses between list items"""
    # Remove markdown formatting
    text = text.replace('**', '')
    text = text.replace('[', '')
    text = text.replace(']', '')
    text = text.replace('(', '')
    text = text.replace(')', '')
    text = text.replace('#', '')
    
    # Remove HTML headers/notes
    text = re.sub(r'💬\s*\[Local Knowledge Base Mode\]', '', text)
    text = re.sub(r'⚠️\s*\*Note:.*\*', '', text)
    text = re.sub(r'⚠️\s*\*To enable.*\*', '', text)
    
    # Remove URLs
    text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\(\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)
    
    # Insert natural pauses between bullet points and numbered list items
    # Replace bullet markers (-, *, •) at the start of lines with a pause-inducing period + space
    text = re.sub(r'\n\s*[-*•]\s+', '. \n', text)
    # Replace numbered list markers (1., 2., 3., etc.) with a pause
    text = re.sub(r'\n\s*\d+\.\s+', '. \n', text)
    # Also handle section headers like "Potential Causes:" or "What You Can Do:" — add a longer pause
    text = re.sub(r'(Potential Causes|What You Can Do|Solutions|Remedies|When to See a Doctor)\s*:?', r'... \1: ...', text, flags=re.IGNORECASE)
    
    # Clean up extra whitespace
    text = ' '.join(text.split())
    return text

def tts_to_file(text: str, max_retries: int = 3) -> str:
    """Convert text to speech using edge-tts, with retries on failure"""
    text = clean_text_for_tts(text)
    if not text.strip():
        text = "I am ready."
    
    final_audio = unique_filename("response", ".mp3")
    
    async def run_tts():
        communicate = edge_tts.Communicate(text, "en-US-EmmaNeural")
        await communicate.save(final_audio)
        
    for attempt in range(max_retries):
        try:
            # Execute async code safely in a background thread to prevent loop collision
            exception = None
            def worker():
                nonlocal exception
                try:
                    new_loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(new_loop)
                    new_loop.run_until_complete(run_tts())
                    new_loop.close()
                except Exception as ex:
                    exception = ex
            
            t = threading.Thread(target=worker)
            t.start()
            t.join()
            
            if exception:
                raise exception
                
            if os.path.exists(final_audio) and os.path.getsize(final_audio) > 0:
                return final_audio
        except Exception as e:
            print(f"⚠ TTS attempt {attempt + 1} failed: {e}")
            if attempt < max_retries - 1:
                import time
                time.sleep(1)
                continue
    return ""

# ----------------- FASTAPI APPLICATION WEB LAYER -----------------
app = FastAPI(title="Chrissy AI – Medical Assistant Web Server")

# Ensure static directories exist
os.makedirs("static", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

# ----------------- DATABASE & AUTHENTICATION -----------------
DB_PATH = "users.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT NOT NULL,
            dob TEXT NOT NULL,
            address TEXT NOT NULL,
            city TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            reset_otp TEXT,
            otp_expiry REAL
        )
    ''')
    conn.commit()
    conn.close()

init_db()

class RegisterRequest(BaseModel):
    first_name: str
    last_name: str
    email: str
    phone: str
    dob: str
    address: str
    city: str
    password: str

class LoginRequest(BaseModel):
    email: str
    password: str

class ForgotPasswordRequest(BaseModel):
    email: str

class ResetPasswordRequest(BaseModel):
    email: str
    otp: str
    new_password: str

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

@app.post("/api/register")
async def register_user(req: RegisterRequest):
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (first_name, last_name, email, phone, dob, address, city, password_hash) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", 
            (req.first_name, req.last_name, req.email, req.phone, req.dob, req.address, req.city, hash_password(req.password))
        )
        conn.commit()
        return {"success": True, "message": "Registered successfully"}
    except sqlite3.IntegrityError:
        return JSONResponse(status_code=400, content={"error": "Email already exists"})
    finally:
        conn.close()

@app.post("/api/login")
async def login_user(req: LoginRequest):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT password_hash FROM users WHERE email = ?", (req.email,))
    row = cursor.fetchone()
    conn.close()
    if not row or not verify_password(req.password, row[0]):
        return JSONResponse(status_code=401, content={"error": "Invalid email or password"})
    return {"success": True, "message": "Login successful"}

@app.post("/api/forgot-password")
async def forgot_password(req: ForgotPasswordRequest):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users WHERE email = ?", (req.email,))
    if not cursor.fetchone():
        conn.close()
        # To prevent email enumeration, still return success but do nothing
        return {"success": True, "message": "If the email exists, an OTP was sent."}
    
    otp = str(random.randint(100000, 999999))
    expiry = datetime.now().timestamp() + 600 # 10 mins
    cursor.execute("UPDATE users SET reset_otp = ?, otp_expiry = ? WHERE email = ?", (otp, expiry, req.email))
    conn.commit()
    conn.close()
    
    print(f"\n[SECURITY] Password reset requested for {req.email}. OTP: {otp}\n")
    
    # -------------------------------------------------------------
    # SMTP Email logic (Requires user to provide credentials)
    # -------------------------------------------------------------
    # SENDER_EMAIL = "your-email@gmail.com"
    # SENDER_PASS = "your-app-password"
    # try:
    #     msg = MIMEText(f"Your password reset OTP is: {otp}\nIt expires in 10 minutes.")
    #     msg['Subject'] = 'Chrissy AI - Password Reset'
    #     msg['From'] = SENDER_EMAIL
    #     msg['To'] = req.email
    #     server = smtplib.SMTP('smtp.gmail.com', 587)
    #     server.starttls()
    #     server.login(SENDER_EMAIL, SENDER_PASS)
    #     server.send_message(msg)
    #     server.quit()
    #     print(f"OTP email sent to {req.email}")
    # except Exception as e:
    #     print(f"Failed to send email: {e}")
        
    return {"success": True, "message": "If the email exists, an OTP was sent (and printed to console for testing)."}

@app.post("/api/reset-password")
async def reset_password(req: ResetPasswordRequest):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT reset_otp, otp_expiry FROM users WHERE email = ?", (req.email,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return JSONResponse(status_code=400, content={"error": "Invalid request"})
    
    db_otp, expiry = row
    if not db_otp or db_otp != req.otp:
        conn.close()
        return JSONResponse(status_code=400, content={"error": "Invalid OTP"})
        
    if datetime.now().timestamp() > float(expiry):
        conn.close()
        return JSONResponse(status_code=400, content={"error": "OTP has expired"})
        
    cursor.execute("UPDATE users SET password_hash = ?, reset_otp = NULL, otp_expiry = NULL WHERE email = ?", 
                  (hash_password(req.new_password), req.email))
    conn.commit()
    conn.close()
    return {"success": True, "message": "Password reset successfully"}


class ChatRequest(BaseModel):
    text: str

class TTSRequest(BaseModel):
    text: str

@app.get("/", response_class=HTMLResponse)
async def get_index():
    return FileResponse("index.html")

@app.post("/api/chat")
async def chat_endpoint(request: ChatRequest):
    user_text = request.text.strip()
    if not user_text:
        return JSONResponse(status_code=400, content={"error": "Query text cannot be empty."})
    
    # Process LLM query in executor threadpool to keep server non-blocking
    loop = asyncio.get_running_loop()
    answer = await loop.run_in_executor(executor, ask_llm, user_text)
    
    # Add turn to memory manager
    memory_manager.add(user_text, answer)
    
    # Return text immediately for maximum response speed!
    return JSONResponse(content={
        "text": answer
    })

@app.post("/api/tts")
async def tts_endpoint(request: TTSRequest):
    text = request.text.strip()
    if not text:
        return JSONResponse(status_code=400, content={"error": "Text cannot be empty."})
    
    # Process TTS generation asynchronously in the background
    loop = asyncio.get_running_loop()
    audio_path = await loop.run_in_executor(executor, tts_to_file, text)
    
    audio_url = None
    if audio_path and os.path.exists(audio_path):
        audio_url = f"/api/audio/{os.path.basename(audio_path)}"
        
    return JSONResponse(content={
        "audio_url": audio_url
    })

@app.get("/api/audio/{filename}")
async def get_audio(filename: str):
    # Safety checks to prevent directory traversal
    if "/" in filename or "\\" in filename or ".." in filename:
        return HTMLResponse(status_code=400, content="Invalid filename path.")
    
    file_path = os.path.join(AUDIO_DIR, filename)
    if os.path.exists(file_path):
        return FileResponse(file_path, media_type="audio/mpeg")
    return HTMLResponse(status_code=404, content="Requested audio response was not found.")

if __name__ == "__main__":
    print("🚀 Starting Chrissy AI Web Application on http://127.0.0.1:7860...")
    try:
        uvicorn.run(app, host="127.0.0.1", port=7860, log_level="info")
    finally:
        executor.shutdown(wait=True)
