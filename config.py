# --- Medical AI Configuration ---

import os
from typing import Dict, Any

# Environment-based configuration
ENV = os.getenv("ENVIRONMENT", "development")  # development, production

# Base configuration
BASE_CONFIG = {
    # Memory and Context
    "memory_file": "memory.json",
    "max_memory_turns": 10,
    "response_cache_size": 100,
    
    # Audio Configuration
    "audio_sample_rate": 16000,
    "audio_duration": 5,
    "audio_chunk_duration": 0.1,
    "silence_threshold": 0.01,
    "silence_timeout": 1.5,
    
    # Model Configuration
    "whisper_model_size": "small",  # tiny, base, small, medium, large
    "tts_model": "tts_models/en/ljspeech/glow-tts",
    "llm_model": "gemma:1b",
    "embedding_model": "all-MiniLM-L6-v2",
    
    # RAG Configuration
    "vector_db_path": "./medical_knowledge_db",
    "chunk_size": 500,
    "chunk_overlap": 50,
    "retrieval_k": 3,

    # Dataset Configuration (NEW)
    "dataset_path": "./bioasq_dataset.json",  # Path to your dataset file
    "dataset_cache_file": "./bioasq_dataset_cache.pkl",  # Optional: cache embeddings
    
    # Performance
    "max_workers": 3,
    "use_gpu": True,
    "model_compute_type": "float16",  # float16, int8, float32
    
    # Safety and Medical
    "medical_disclaimer": "⚕️ MEDICAL DISCLAIMER: I am an AI assistant and cannot provide medical diagnosis or treatment advice. For medical emergencies, contact emergency services immediately.",
    "emergency_phone_numbers": {
        "US": "911",
        "UK": "999", 
        "EU": "112",
        "Canada": "911",
        "Australia": "000"
    },
    
    # Logging
    "log_level": "INFO",
    "log_file": "medical_ai.log"
}

# Development configuration
DEVELOPMENT_CONFIG = {
    **BASE_CONFIG,
    "whisper_model_size": "tiny",  # Faster for development
    "model_compute_type": "int8",
    "max_workers": 2,
    "log_level": "DEBUG"
}

# Production configuration  
PRODUCTION_CONFIG = {
    **BASE_CONFIG,
    "whisper_model_size": "small",
    "model_compute_type": "float16",
    "max_workers": 4,
    "log_level": "WARNING",
    "use_response_caching": True
}

# Medical Emergency Configuration
EMERGENCY_CONFIG = {
    "keywords": [
        "chest pain", "heart attack", "stroke", "difficulty breathing", "severe pain",
        "unconscious", "bleeding", "overdose", "suicide", "emergency", "911", "ambulance",
        "severe headache", "high fever", "allergic reaction", "anaphylaxis", "seizure",
        "can't breathe", "choking", "severe bleeding", "overdose", "poisoning"
    ],
    "priority_response": """🚨 MEDICAL EMERGENCY DETECTED! 🚨

⚠️ This sounds like a medical emergency. Please take the following steps IMMEDIATELY:

1. 📞 Call Emergency Services:
   • US/Canada: 911
   • UK: 999
   • EU: 112
   • Australia: 000

2. 🏥 Go to the nearest emergency room if possible.
3. ⏳ Stay calm and do not delay seeking professional help.

I am an AI and CANNOT replace professional medical assistance. 
Your safety is the top priority!"""
}

# Active configuration selection
if ENV == "production":
    CONFIG = PRODUCTION_CONFIG
else:
    CONFIG = DEVELOPMENT_CONFIG

# Add emergency config
CONFIG["emergency_keywords"] = EMERGENCY_CONFIG["keywords"]
CONFIG["emergency_response"] = EMERGENCY_CONFIG["priority_response"]
