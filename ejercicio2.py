"""
EJERCICIO 2 — Análisis de la oferta de empleo.

Descarga una página web, la limpia con BeautifulSoup y usa el LLM
para extraer los requisitos (tags, skills, educación...) en JSON.
"""
import requests
from bs4 import BeautifulSoup

from config import MAX_CHARS_WEB
from servicios import chat_json, banner, abortar


PROMPT_SISTEMA = """
Eres un experto en selección de personal y análisis de ofertas de empleo.
Tu única tarea es leer el texto de una oferta y extraer la información relevante
estrictamente en el formato JSON. NO añadas texto fuera del JSON.

ESTRUCTURA OBLIGATORIA:
{
  "puesto": "Nombre del puesto",
  "empresa": "Nombre de la empresa (si no aparece: 'No especificada')",
  "tags_requeridos": ["tag1", "tag2", "tag3"],
  "habilidades_tecnicas": ["skill1", "skill2"],
  "habilidades_blandas": ["habilidad1", "habilidad2"],
  "educacion_requerida": ["titulación o nivel educativo"],
  "experiencia_requerida": "Experiencia mínima requerida",
  "otros_requisitos": ["requisito adicional 1"]
}

"tags_requeridos" debe ser una lista EXHAUSTIVA de todas las palabras clave,
tecnologías, herramientas y conceptos que la oferta menciona.
"""


def obtener_texto_web(url: str) -> str:
    """Descarga la página y elimina el ruido HTML con BeautifulSoup."""
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        respuesta = requests.get(url, headers=headers, timeout=15)
        respuesta.raise_for_status()
    except requests.RequestException as e:
        abortar(f"No se pudo acceder a la URL: {e}")

    soup = BeautifulSoup(respuesta.text, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header",
                     "aside", "meta", "link", "noscript", "iframe"]):
        tag.decompose()

    return " ".join(soup.get_text(separator=" ", strip=True).split())


def analizar_oferta(url: str) -> dict:
    """Pipeline completo: scraping + extracción de requisitos. Devuelve el dict."""
    banner("🔎 EJERCICIO 2 — Análisis de la oferta")

    print("\n⏳ Descargando y limpiando la página...")
    texto = obtener_texto_web(url)
    print(f"✅ Texto extraído ({len(texto)} caracteres).")

    print("🤖 Extrayendo requisitos con el LLM...")
    requisitos = chat_json(
        PROMPT_SISTEMA,
        f"Extrae los requisitos de esta oferta:\n\n{texto[:MAX_CHARS_WEB]}",
    )
    print(f"✅ {len(requisitos.get('tags_requeridos', []))} tags requeridos extraídos.\n")
    return requisitos


if __name__ == "__main__":
    import json
    url = input("🌐 URL de la oferta: ").strip()
    if not url.startswith("http"):
        url = "https://" + url
    print(json.dumps(analizar_oferta(url), indent=2, ensure_ascii=False))
