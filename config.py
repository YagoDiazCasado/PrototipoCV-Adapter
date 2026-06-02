"""Configuración central del proyecto (rutas, modelos y parámetros)."""
from pathlib import Path

# ── Rutas ─────────────────────────────────────────────────
BASE_DIR    = Path(__file__).resolve().parent
CARPETA_CVS = BASE_DIR / "currículums"        # PDFs de entrada
BD_FILE     = BASE_DIR / "cv_base_datos.json"  # "Base de datos" de CVs procesados

# ── Modelos de Ollama ─────────────────────────────────────
LLM_MODEL   = "llama3.1"           # Análisis y redacción
EMBED_MODEL = "nomic-embed-text"   # Embeddings (ollama pull nomic-embed-text)

# ── Parámetros ────────────────────────────────────────────
UMBRAL_SIMILITUD = 0.50   # Mínimo de similitud coseno para considerar match directo
MAX_CHARS_WEB    = 6000   # Recorte del texto de la oferta enviado al LLM
