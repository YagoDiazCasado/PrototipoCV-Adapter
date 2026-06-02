"""
EJERCICIO 3 — Emparejamiento semántico y CV adaptado.

1. Aplana el CV del usuario en fragmentos buscables.
2. Búsqueda semántica vectorial (embeddings + similitud coseno) entre los
   tags de la oferta y los datos del usuario.
3. El LLM genera el mapa de habilidades (terminología ATS de la oferta,
   con permiso para usar sinónimos) y redacta la descripción adaptada.
4. Pinta un boceto de currículum estructurado en consola.
"""
import json
import textwrap

from config import UMBRAL_SIMILITUD
from servicios import (chat_json, get_embedding, similitud_coseno, banner)


PROMPT_SISTEMA = """
Eres un experto en redacción de CVs y optimización ATS (Applicant Tracking System).
Recibirás los requisitos de una oferta, los matches semánticos entre esos requisitos
y el CV del usuario, y las descripciones y experiencias REALES del usuario.

Produce un JSON con dos claves:

1. "mapa_habilidades": lista donde cada entrada transforma el término del usuario
   al TÉRMINO EXACTO que usa la oferta para maximizar el score ATS.
   - Oferta pide "BD" y el usuario tiene "base de datos" → termino_final = "BD".
   - Oferta pide "Machine Learning" y el usuario tiene "ML" → termino_final = "Machine Learning".
   - Marca "es_sinonimo": true cuando el término del usuario y el de la oferta
     son distintos pero significan lo mismo.

2. "descripcion_generada": 2-3 párrafos que:
   - Se basen EXCLUSIVAMENTE en las descripciones y experiencias reales del usuario.
   - Usen las palabras clave EXACTAS de la oferta en los lugares correctos.
   - Tengan el tono adecuado al puesto y NO inventen nada.

Estructura EXACTA:
{
  "mapa_habilidades": [
    { "termino_oferta": "", "termino_usuario": "", "termino_final": "", "es_sinonimo": true }
  ],
  "descripcion_generada": "Párrafo 1...\\n\\nPárrafo 2..."
}
"""


# ══════════════════════════════════════════════════════════
# APLANAR CV
# ══════════════════════════════════════════════════════════
def aplanar_cv(cv: dict) -> list:
    """Convierte el JSON del CV en fragmentos de texto buscables con metadatos."""
    frags = []

    def add_skills(clave, categoria):
        for nombre, sins in cv.get(clave, {}).items():
            sins = sins if isinstance(sins, list) else []
            frags.append({
                "texto": f"{nombre} {' '.join(sins)}",
                "categoria": categoria, "detalle": nombre, "sinonimos": sins,
            })

    add_skills("skills",            "Habilidad técnica")
    add_skills("additional_Skills", "Habilidad adicional")
    add_skills("soft_skills",       "Habilidad blanda")

    for d in cv.get("descriptions", []):
        frags.append({
            "texto": f"{d.get('texto','')} {' '.join(d.get('tags', []))}",
            "categoria": "Descripción", "detalle": d.get("texto", ""), "sinonimos": [],
        })

    for e in cv.get("experience", []):
        frags.append({
            "texto": f"{e.get('cargo','')} {e.get('empresa','')} "
                     f"{e.get('descripcion_tareas','')} {' '.join(e.get('tags', []))}",
            "categoria": "Experiencia",
            "detalle": f"{e.get('cargo','—')} en {e.get('empresa','—')} ({e.get('fechas','—')})",
            "sinonimos": [],
        })

    for ed in cv.get("education", []):
        frags.append({
            "texto": f"{ed.get('titulo','')} {ed.get('institucion','')} {' '.join(ed.get('tags', []))}",
            "categoria": "Educación",
            "detalle": f"{ed.get('titulo','—')} — {ed.get('institucion','—')} ({ed.get('fechas','—')})",
            "sinonimos": [],
        })

    return frags


# ══════════════════════════════════════════════════════════
# BÚSQUEDA SEMÁNTICA VECTORIAL
# ══════════════════════════════════════════════════════════
def busqueda_semantica(tags: list, fragmentos: list) -> list:
    """Empareja cada tag de la oferta con el fragmento del CV más similar."""
    print("⚙️  Calculando embeddings del CV...", end="", flush=True)
    for f in fragmentos:
        f["emb"] = get_embedding(f["texto"])
    print(" ✅")

    resultados = []
    print(f"🔍 Emparejando {len(tags)} tags...")
    for i, tag in enumerate(tags, 1):
        print(f"   [{i}/{len(tags)}] \"{tag}\"".ljust(55), end="\r", flush=True)
        emb = get_embedding(tag)

        mejor = max(fragmentos, key=lambda f: similitud_coseno(emb, f["emb"]))
        score = similitud_coseno(emb, mejor["emb"])

        resultados.append({
            "tag_oferta":    tag,
            "tag_usuario":   mejor["detalle"],
            "categoria":     mejor["categoria"],
            "sinonimos":     mejor["sinonimos"],
            "similitud":     round(score, 3),
            "match_directo": score >= UMBRAL_SIMILITUD,
        })
    print(" " * 60, end="\r")
    return resultados


# ══════════════════════════════════════════════════════════
# GENERACIÓN FINAL (mapa ATS + descripción)
# ══════════════════════════════════════════════════════════
def generar_resultado(requisitos: dict, matches: list, cv: dict) -> dict:
    descripciones = [d.get("texto", "") for d in cv.get("descriptions", [])]
    experiencias  = [
        f"{e.get('cargo','')} en {e.get('empresa','')} ({e.get('fechas','')}): "
        f"{e.get('descripcion_tareas','')}"
        for e in cv.get("experience", [])
    ]
    resumen = [
        {k: m[k] for k in ("tag_oferta", "tag_usuario", "sinonimos", "similitud", "match_directo")}
        for m in matches
    ]

    contexto = f"""
PUESTO: {requisitos.get('puesto', '—')}
EMPRESA: {requisitos.get('empresa', '—')}
EXPERIENCIA REQUERIDA: {requisitos.get('experiencia_requerida', '—')}
TAGS DE LA OFERTA: {', '.join(requisitos.get('tags_requeridos', []))}

MATCHES SEMÁNTICOS (oferta vs. usuario):
{json.dumps(resumen, ensure_ascii=False, indent=2)}

DESCRIPCIONES REALES DEL USUARIO:
{chr(10).join('- ' + d for d in descripciones)}

EXPERIENCIAS REALES DEL USUARIO:
{chr(10).join('- ' + e for e in experiencias)}
"""
    print("✍️  Generando mapa ATS y descripción...")
    return chat_json(PROMPT_SISTEMA, contexto, temperature=0.3)


# ══════════════════════════════════════════════════════════
# BOCETO DE CV EN CONSOLA
# ══════════════════════════════════════════════════════════
def imprimir_boceto(cv: dict, resultado: dict, requisitos: dict):
    W, INNER = 66, 62

    def linea(t="", c=False):
        t = str(t)
        if len(t) > INNER:
            t = t[:INNER - 1] + "…"
        print(f"║  {t.center(INNER) if c else t.ljust(INNER)}  ║")

    def regla(ch="═"):  print("╠" + ch * (W - 2) + "╣")
    def vacia():        print("║" + " " * (W - 2) + "║")
    def seccion(t):     regla(); linea(f"  {t.upper()}"); regla()
    def parrafo(t, s="  "):
        for ln in textwrap.wrap(t, width=INNER - len(s)):
            linea(s + ln)

    info = cv.get("personal_info", {})
    contacto = "  |  ".join(filter(None, [
        info.get("email", ""), info.get("telefono", ""), info.get("ubicacion", "")]))
    habilidades = [h.get("termino_final", "").strip()
                   for h in resultado.get("mapa_habilidades", []) if h.get("termino_final")]

    print("╔" + "═" * (W - 2) + "╗")
    vacia()
    linea((info.get("nombre") or "CANDIDATO").upper(), c=True)
    if contacto:                linea(contacto, c=True)
    if info.get("linkedin"):    linea(info["linkedin"], c=True)
    vacia()
    linea(f"Candidato/a para: {requisitos.get('puesto','—')} — {requisitos.get('empresa','—')}", c=True)
    vacia()

    seccion("Perfil profesional")
    vacia()
    for p in resultado.get("descripcion_generada", "—").split("\n\n"):
        parrafo(p.strip()); vacia()

    seccion("Habilidades clave · ATS")
    vacia()
    for i in range(0, len(habilidades), 4):
        linea("  " + "   ·   ".join(habilidades[i:i + 4]))
    if not habilidades:
        linea("  —")
    vacia()

    seccion("Experiencia profesional")
    for e in cv.get("experience", []):
        vacia()
        linea(f"  ▸ {e.get('cargo','—')} | {e.get('empresa','—')} | {e.get('fechas','—')}")
        if e.get("descripcion_tareas"):
            parrafo(e["descripcion_tareas"], s="    ")
    vacia()

    seccion("Educación")
    for ed in cv.get("education", []):
        vacia()
        linea(f"  ▸ {ed.get('titulo','—')}")
        linea(f"    {ed.get('institucion','—')} | {ed.get('fechas','—')}")
    vacia()

    soft = list(cv.get("soft_skills", {}).keys())
    if soft:
        seccion("Habilidades blandas")
        vacia()
        for i in range(0, len(soft), 4):
            linea("  " + "   ·   ".join(soft[i:i + 4]))
        vacia()

    print("╚" + "═" * (W - 2) + "╝")


# ══════════════════════════════════════════════════════════
# ORQUESTACIÓN DEL EJERCICIO 3
# ══════════════════════════════════════════════════════════
def adaptar_cv(cv: dict, requisitos: dict):
    """Ejecuta match semántico + generación + boceto para un CV y una oferta."""
    banner("🎯 EJERCICIO 3 — Emparejamiento y CV adaptado")

    tags = requisitos.get("tags_requeridos", [])
    fragmentos = aplanar_cv(cv)
    if not fragmentos or not tags:
        print("\n⚠️  No hay datos suficientes para emparejar.\n")
        return

    print("\n🧠 Búsqueda semántica vectorial...")
    matches = busqueda_semantica(tags, fragmentos)
    directos = sum(m["match_directo"] for m in matches)
    print(f"✅ {directos} matches directos · {len(matches) - directos} por sinónimo.\n")

    resultado = generar_resultado(requisitos, matches, cv)

    print("\n🗺️  MAPA DE HABILIDADES (CV → terminología ATS):")
    for h in resultado.get("mapa_habilidades", []):
        if h.get("es_sinonimo"):
            print(f"  🔄 \"{h.get('termino_usuario','—')}\" → \"{h.get('termino_final','—')}\"")
        else:
            print(f"  ✅ \"{h.get('termino_final','—')}\" (directa)")

    print("\n\n" + "═" * 66)
    print("  📄 BOCETO DE CURRÍCULUM ADAPTADO")
    print("═" * 66 + "\n")
    imprimir_boceto(cv, resultado, requisitos)
    print()
