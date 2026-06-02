"""
APP — Orquestador del prototipo.

Ejecuta de seguido los tres ejercicios:
  1. Procesa los CVs de 'currículums/' a una base de datos.
  2. Analiza la oferta de empleo de una URL.
  3. Empareja semánticamente y genera el CV adaptado a la oferta.
"""
from ejercicio1 import procesar_cvs
from ejercicio2 import analizar_oferta
from ejercicio3 import adaptar_cv
from servicios import abortar


def elegir_cv(bd: dict) -> dict:
    """Permite elegir un candidato de la base de datos."""
    cvs = bd.get("cvs", [])
    if not cvs:
        abortar("No hay ningún CV en la base de datos. Añade PDFs a 'currículums/'.")

    if len(cvs) == 1:
        return cvs[0]["datos"]

    print("\n👥 Candidatos disponibles en la BD:")
    for cv in cvs:
        nombre = cv["datos"].get("personal_info", {}).get("nombre") or cv["archivo"]
        print(f"   [{cv['id']}] {nombre}  ({cv['archivo']})")

    while True:
        sel = input("\n👉 Elige el ID del candidato a optimizar: ").strip()
        elegido = next((cv for cv in cvs if str(cv["id"]) == sel), None)
        if elegido:
            return elegido["datos"]
        print("   ⚠️  ID no válido, inténtalo de nuevo.")


def pedir_url() -> str:
    url = input("\n🌐 Introduce la URL de la oferta de empleo: ").strip()
    return url if url.startswith("http") else "https://" + url


def main():
    print("\n" + "█" * 60)
    print("  ATS OPTIMIZER — Prototipo (Ejercicios 1 · 2 · 3)")
    print("█" * 60 + "\n")

    # ── Ejercicio 1 ───────────────────────────────────────
    bd = procesar_cvs()
    cv = elegir_cv(bd)

    # ── Ejercicio 2 ───────────────────────────────────────
    url = pedir_url()
    requisitos = analizar_oferta(url)

    # ── Ejercicio 3 ───────────────────────────────────────
    adaptar_cv(cv, requisitos)

    print("═" * 60)
    print("  ✅ Proceso completado.")
    print("═" * 60 + "\n")


if __name__ == "__main__":
    main()
