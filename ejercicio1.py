"""
EJERCICIO 1 — Extracción de currículums.

Lee todos los PDFs de la carpeta 'currículums/', extrae su información
estructurada con el LLM y la acumula en una base de datos JSON
(sin reprocesar los CVs ya guardados).
"""
from datetime import date

import fitz  # PyMuPDF

from config import CARPETA_CVS, BD_FILE
from servicios import chat_json, cargar_json, guardar_json, banner


PROMPT_SISTEMA = """
Eres un experto analizador de currículums (ATS). Tu única tarea es leer el texto
y extraer la información estrictamente en el formato JSON especificado.
NO añadas explicaciones, saludos ni texto fuera del JSON.

REGLAS ESTRICTAS:
1. NO INVENTES DATOS. Si un dato no aparece claramente, déjalo en blanco ("").
2. NO CRUCES INFORMACIÓN. Las fechas deben corresponder a su empresa o institución.
3. Extrae proyectos, tecnologías y repositorios como skills.
4. Los TAGS deben ser palabras clave categóricas, listas para una base de datos.

ESTRUCTURA OBLIGATORIA:
{
  "personal_info": {
    "nombre": "Nombre completo", "email": "", "telefono": "",
    "ubicacion": "Ciudad, País", "linkedin": ""
  },
  "skills":            { "NombreSkill": ["sinonimo1", "sinonimo2"] },
  "additional_Skills": { "NombreSkill": ["sinonimo1"] },
  "soft_skills":       { "NombreSkill": ["sinonimo1"] },
  "descriptions": [
    { "texto": "descripción literal", "tono": "profesional", "tags": ["tag1"] }
  ],
  "experience": [
    { "empresa": "", "cargo": "", "fechas": "",
      "descripcion_tareas": "", "tags": ["tag1"] }
  ],
  "education": [
    { "institucion": "", "titulo": "", "fechas": "", "tags": ["tag1"] }
  ]
}
"""


def extraer_texto_pdf(ruta) -> str:
    """Extrae el texto plano de un PDF."""
    try:
        with fitz.open(ruta) as doc:
            return "".join(pagina.get_text() for pagina in doc)
    except Exception as e:
        print(f"  ❌ Error leyendo '{ruta.name}': {e}")
        return ""


def analizar_cv(texto: str) -> dict | None:
    """Estructura el texto del CV en JSON usando el LLM."""
    return chat_json(PROMPT_SISTEMA, f"Extrae los datos de este CV:\n\n{texto}")


def procesar_cvs() -> dict:
    """
    Procesa todos los PDFs nuevos de la carpeta y los acumula en la BD.
    Devuelve la base de datos completa.
    """
    banner("📁 EJERCICIO 1 — Extracción de CVs a base de datos")

    CARPETA_CVS.mkdir(exist_ok=True)
    pdfs = sorted(p for p in CARPETA_CVS.glob("*.pdf"))

    if not pdfs:
        print(f"\n⚠️  No hay PDFs en '{CARPETA_CVS.name}/'. Añade currículums y reintenta.\n")
        return cargar_json(BD_FILE, {"cvs": []})

    print(f"\n📄 {len(pdfs)} PDF(s) encontrado(s).")

    bd        = cargar_json(BD_FILE, {"cvs": []})
    ya_estan  = {cv["archivo"] for cv in bd["cvs"]}
    nuevos    = 0

    for pdf in pdfs:
        if pdf.name in ya_estan:
            print(f"  ⏭️  '{pdf.name}' ya está en la BD — omitido.")
            continue

        print(f"\n  ─ Procesando '{pdf.name}' ─")
        texto = extraer_texto_pdf(pdf)
        if not texto.strip():
            continue

        print("    🤖 Analizando con el LLM...")
        datos = analizar_cv(texto)
        if not datos:
            continue

        bd["cvs"].append({
            "id":              len(bd["cvs"]) + 1,
            "archivo":         pdf.name,
            "fecha_procesado": date.today().isoformat(),
            "datos":           datos,
        })
        guardar_json(BD_FILE, bd)
        nombre = datos.get("personal_info", {}).get("nombre") or pdf.name
        print(f"    ✅ '{nombre}' guardado (ID {bd['cvs'][-1]['id']}).")
        nuevos += 1

    print(f"\n💾 BD actualizada: {nuevos} nuevo(s) · {len(bd['cvs'])} total → '{BD_FILE.name}'\n")
    return bd


if __name__ == "__main__":
    procesar_cvs()
