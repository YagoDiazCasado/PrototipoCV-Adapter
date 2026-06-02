"""Capa de servicios compartida: Ollama, embeddings, utilidades de fichero y consola."""
import json
import math
import sys

import ollama

from config import LLM_MODEL, EMBED_MODEL


# ══════════════════════════════════════════════════════════
# OLLAMA
# ══════════════════════════════════════════════════════════
def chat_json(prompt_sistema: str, prompt_usuario: str, temperature: float = 0.1) -> dict:
    """Llama al LLM en modo JSON y devuelve el dict ya parseado."""
    try:
        respuesta = ollama.chat(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": prompt_sistema},
                {"role": "user",   "content": prompt_usuario},
            ],
            format="json",
            options={"temperature": temperature},
        )
        return json.loads(respuesta["message"]["content"])
    except json.JSONDecodeError:
        abortar("El modelo no devolvió un JSON válido.")
    except Exception as e:
        abortar(f"Error al comunicar con Ollama: {e}")


def get_embedding(texto: str) -> list:
    """Devuelve el vector de embedding de un texto."""
    return ollama.embeddings(model=EMBED_MODEL, prompt=texto)["embedding"]


def similitud_coseno(v1: list, v2: list) -> float:
    """Similitud coseno entre dos vectores (0.0 - 1.0)."""
    dot = sum(a * b for a, b in zip(v1, v2))
    n1  = math.sqrt(sum(a * a for a in v1))
    n2  = math.sqrt(sum(b * b for b in v2))
    return dot / (n1 * n2) if n1 and n2 else 0.0


# ══════════════════════════════════════════════════════════
# FICHEROS JSON
# ══════════════════════════════════════════════════════════
def cargar_json(ruta, defecto=None):
    """Carga un JSON; si no existe devuelve el valor por defecto."""
    if ruta.exists():
        with open(ruta, "r", encoding="utf-8") as f:
            return json.load(f)
    return defecto


def guardar_json(ruta, datos):
    """Guarda un dict como JSON con formato legible."""
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(datos, f, indent=2, ensure_ascii=False)


# ══════════════════════════════════════════════════════════
# CONSOLA
# ══════════════════════════════════════════════════════════
def banner(texto: str, simbolo: str = "═", ancho: int = 60):
    """Imprime un título enmarcado."""
    print(simbolo * ancho)
    print(f"  {texto}")
    print(simbolo * ancho)


def abortar(mensaje: str):
    """Imprime un error y termina el programa."""
    print(f"\n❌ {mensaje}\n")
    sys.exit(1)
