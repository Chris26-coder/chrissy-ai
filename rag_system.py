import os
import json
import numpy as np
import concurrent.futures
from typing import List, Dict, Any, Optional
from sentence_transformers import SentenceTransformer
from config import CONFIG  # load settings from config.py

# ----------------- RAG SYSTEM -----------------
class MedicalRAGSystem:
    def __init__(self):
        """
        Initialize the RAG system:
        - Load cached docs and embeddings from JSON 
        - Set up the embedding model
        - Initialize vector storage
        """
        # Load settings from config
        self.chunk_size = CONFIG.get("rag_chunk_size", 400)
        self.top_k = CONFIG.get("rag_top_k", 3)
        self.embedding_model_name = CONFIG.get(
            "embedding_model", "ibm-granite/granite-embedding-small-english-r2"
        )
        
        # Initialize paths - ensure vector_db_path exists
        self.vector_db_path = CONFIG.get("vector_db_path", "./medical_knowledge_db")
        if not os.path.exists(self.vector_db_path):
            os.makedirs(self.vector_db_path)
            
        self.cache_file = os.path.join(self.vector_db_path, "cache.json")
        self.index_file = os.path.join(self.vector_db_path, "index.json")

        # Initialize embedding model
        self.model = SentenceTransformer(self.embedding_model_name)
        
        # Load cache (docs + embeddings)
        self.cache = self._load_cache()
        self.docs = self.cache.get("docs", [])
        self.embeddings = self.cache.get("embeddings", {})
        
        # Load or initialize index
        self.index = self._load_index()
        
        # Thread pool for async operations
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=2)

    def _load_cache(self) -> Dict[str, Any]:
        """
        Loads docs + embeddings from cache.json
        Returns a dict, never a tuple.
        """
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                print(f"[!] Failed to load cache: {e}")
                return {"docs": [], "embeddings": {}}
        return {"docs": [], "embeddings": {}}

    def _save_cache(self) -> None:
        """Save docs + embeddings to cache.json"""
        cache_data = {
            "docs": self.docs,
            "embeddings": self.embeddings
        }
        try:
            with open(self.cache_file, "w", encoding="utf-8") as f:
                json.dump(cache_data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[!] Failed to save cache: {e}")

    def _load_index(self) -> Dict[str, Any]:
        """Load the vector index from disk"""
        if os.path.exists(self.index_file):
            try:
                with open(self.index_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                print(f"[!] Failed to load index: {e}")
        return {"vectors": [], "metadata": []}

    def _save_index(self) -> None:
        """Save the vector index to disk"""
        try:
            with open(self.index_file, "w", encoding="utf-8") as f:
                json.dump(self.index, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[!] Failed to save index: {e}")

    def build_index(self, documents: List[str]) -> None:
        """
        Build the vector index from a list of documents.
        Chunks documents and creates embeddings.
        """
        print(f"📚 Processing {len(documents)} documents...")
        
        # Chunk documents
        chunks = []
        for doc in documents:
            words = doc.split()
            for i in range(0, len(words), self.chunk_size):
                chunk = " ".join(words[i:i + self.chunk_size])
                if chunk.strip():
                    chunks.append(chunk)
        
        if not chunks:
            print("[!] No chunks created from documents")
            return
            
        # Create embeddings
        print(f"🔢 Creating embeddings for {len(chunks)} chunks...")
        embeddings = self.model.encode(chunks, show_progress_bar=True)
        
        # Store in index
        self.index = {
            "vectors": embeddings.tolist(),
            "metadata": [{"text": chunk, "index": i} for i, chunk in enumerate(chunks)]
        }
        self.docs = chunks
        
        # Save to disk
        self._save_index()
        self._save_cache()
        print(f"✅ Index built with {len(chunks)} chunks")

    def retrieve_relevant_context(self, query: str, k: int = None) -> List[str]:
        """
        Retrieve the top-k most relevant document chunks for a query.
        Uses cosine similarity.
        """
        if k is None:
            k = self.top_k
            
        if not self.index.get("vectors"):
            return []
        
        # Encode query
        query_embedding = self.model.encode([query])[0]
        
        # Calculate similarities
        vectors = np.array(self.index["vectors"])
        query_vec = np.array(query_embedding)
        
        # Cosine similarity
        similarities = np.dot(vectors, query_vec) / (
            np.linalg.norm(vectors, axis=1) * np.linalg.norm(query_vec) + 1e-8
        )
        
        # Get top-k indices
        top_indices = np.argsort(similarities)[-k:][::-1]
        
        # Return relevant texts
        results = []
        for idx in top_indices:
            if idx < len(self.index["metadata"]):
                results.append(self.index["metadata"][idx]["text"])
        
        return results

    def enhance_prompt_with_rag(self, prompt: str, query: str) -> str:
        """
        Enhance a prompt with relevant context from the RAG system.
        """
        contexts = self.retrieve_relevant_context(query)
        
        if contexts:
            context_text = "\n".join([f"- {ctx}" for ctx in contexts])
            enhanced = (
                f"{prompt}\n\n"
                f"Relevant medical knowledge:\n{context_text}\n\n"
                f"Use the above knowledge to provide an informed response."
            )
            return enhanced
        
        return prompt

    @property
    def vectorstore(self):
        """Check if vectorstore has been initialized"""
        return bool(self.index.get("vectors"))


# ----------------- EMERGENCY DETECTION -----------------
def is_medical_emergency(text: str) -> bool:
    """Check if the user's text indicates a medical emergency."""
    emergency_keywords = CONFIG.get("emergency_keywords", [
        "chest pain", "heart attack", "stroke", "difficulty breathing", "severe pain",
        "unconscious", "bleeding", "overdose", "suicide", "emergency", "911", "ambulance",
        "severe headache", "high fever", "allergic reaction", "anaphylaxis", "seizure",
        "can't breathe", "choking", "severe bleeding", "poisoning"
    ])
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in emergency_keywords)


def get_emergency_response() -> str:
    """Return the emergency response message."""
    return CONFIG.get("emergency_response", """🚨 MEDICAL EMERGENCY DETECTED! 🚨

⚠️ This sounds like a medical emergency. Please take the following steps IMMEDIATELY:

1. 📞 Call Emergency Services:
   • US/Canada: 911
   • UK: 999
   • EU: 112
   • Australia: 000

2. 🏥 Go to the nearest emergency room if possible.
3. ⏳ Stay calm and do not delay seeking professional help.

I am an AI and CANNOT replace professional medical assistance. 
Your safety is the top priority!""")
