#!/usr/bin/env python3
"""
Revisa libros con confianza < 0.68, corrige categorías erróneas
y actualiza JSON + CSV en sincronía.
"""
import csv
import json
import re
from build_dataset import CATEGORIAS, MAPA_GOOGLE_A_PROPIO, mapear_categoria_google

UMBRAL = 0.68
CATEGORIAS_VALIDAS = set(CATEGORIAS.keys())

# Reglas por prioridad: (patrón regex en título+desc, categoría)
# Las primeras coincidencias ganan.
REGLAS_TITULO = [
  # Medicina
    (r"periodontolog|odontolog|implantolog|enfermer[ií]a|fisioterapia|anatom[ií]a|farmacolog|cardiolog|neurolog[ií]a cl|dermatolog|ginecolog|obstetric|pediatr|nutrici[oó]n|medicina|m[eé]dic[oa]|cirug[ií]a|patolog[ií]a|salud|hospital|cl[ií]nica|epidemiolog|psiquiatr|vacuna|diagn[oó]stico|tratamiento|semana m[eé]dic|c[ií]rculo m[eé]dic", "Medicina y Ciencias de la Salud"),
    # Derecho
    (r"derecho\s+(civil|penal|laboral|constitucional|comercial|tributario|internacional|administrativo|procesal|financiero)|proceso penal|procedimiento penal|c[oó]digo (civil|penal)|legislativ|legislaci[oó]n|jurisprudencia|dep[oó]sito legal|tributari|constitucional argentino|reforma del sistema fiscal", "Derecho"),
    # Biología
    (r"biolog[ií]a|bot[aá]nica|zoolog[ií]a|ecolog[ií]a|gen[eé]tica|microbiolog|medio ambiente|forestales|agricultura ecol[oó]gica|biodiversidad|sustentabilidad|enfermedades forestales|biotecnolog", "Biología y Medio Ambiente"),
    # Matemática
    (r"matem[aá]tic|ecuaciones diferenciales|c[aá]lculo diferencial|[aá]lgebra lineal|estad[ií]stica|probabilidad|matematica discreta|an[aá]lisis matem[aá]tico|trigonometr|geometr[ií]a anal[ií]tica", "Matemática y Estadística"),
    # Física y Química
    (r"\bf[ií]sica\b|\bqu[ií]mica\b|termodin[aá]mica|electromagnetismo|mec[aá]nica cl[aá]sica|espectroscop|fisicoqu[ií]mica|qu[ií]mica org[aá]nica(?!.*farmacia)", "Física y Química"),
    # Informática
    (r"programaci[oó]n|algoritmo|estructuras?\s+de\s+datos|python|java\b|javascript|sql\b|base[s]?\s+de\s+datos|sistemas?\s+operativos?|redes?\s+inform[aá]tic|software|hardware|ciberseguridad|machine learning|inteligencia artificial|desarrollo web|devops|microservicio|trafico web|tr[aá]fico web|inform[aá]tic|computaci[oó]n|computadora|electr[oó]nica.*inform|implantaci[oó]n de sistemas operativos", "Informática e Ingeniería en Sistemas"),
    # Ingeniería Civil
    (r"ingenier[ií]a civil|obra civil|arquitectura|hormig[oó]n|estructuras?\s+(de\s+)?hormig|topograf[ií]a|urbanismo|resistencia de materiales|mec[aá]nica y resistencia|construcci[oó]n|edificaci[oó]n|geotecnia|hidr[aá]ulica|minas.*construcci", "Ingeniería Civil y Arquitectura"),
    # Administración
    (r"administraci[oó]n|gesti[oó]n empresarial|marketing|finanzas|contabilidad|econom[ií]a|microeconom|macroeconom|recursos humanos|liderazgo|management|emprendimiento|log[ií]stica|comercio exterior|negocios|empresa|comercializaci[oó]n|mercadeo|publicidad", "Administración y Ciencias Económicas"),
    # Psicología y Ciencias Sociales
    (r"psicolog[ií]a|psicoan[aá]lis|freud|lacan|sociolog[ií]a|sociol[oó]gic|trabajo social|pedagog[ií]a|educaci[oó]n(?!.*f[ií]sica)|enseñanza|desarrollo cognitivo|neuropsicolog|terapia cognitivo|conducta|ciencias sociales|antropolog", "Psicología y Ciencias Sociales"),
    # Literatura y Humanidades
    (r"literatura|novela|poes[ií]a|filosof[ií]a|historia(?!.*miner)|ling[uü][ií]stica|gram[aá]tica|humanidades|poeta|ensayo literario|cr[ií]tica literaria|ortega y gasset|debates legislativ", "Literatura y Humanidades"),
]

# Correcciones explícitas por índice o título exacto (casos ambiguos)
CORRECCIONES_EXPLICITAS = {
    # idx: (nueva_categoria, razon)
    40: ("Informática e Ingeniería en Sistemas", "electricidad/electrónica vocacional"),
    61: ("Informática e Ingeniería en Sistemas", "EDP - mantener informática"),
    83: ("Literatura y Humanidades", "directorio telefónico - no es informática"),
    85: ("Derecho", "aspectos legales TIC"),
    88: ("Administración y Ciencias Económicas", "management empresarial"),
    103: ("Informática e Ingeniería en Sistemas", "sistemas operativos mal clasificado en biología"),
    109: ("Psicología y Ciencias Sociales", "guía de estudios universitarios"),
    118: ("Informática e Ingeniería en Sistemas", "apuntes de ingeniería - búsqueda informática"),
    122: ("Literatura y Humanidades", "bibliografía"),
    126: ("Informática e Ingeniería en Sistemas", "ingeniería industrial"),
    131: ("Ingeniería Civil y Arquitectura", "ingeniería civil Uruguay"),
    197: ("Psicología y Ciencias Sociales", "índice ciencias sociales"),
    202: ("Psicología y Ciencias Sociales", "memoria ministerio educación"),
    262: ("Informática e Ingeniería en Sistemas", "tráfico web"),
    282: ("Administración y Ciencias Económicas", "RRHH empresarial"),
    325: ("Biología y Medio Ambiente", "agricultura Ecuador"),
    365: ("Administración y Ciencias Económicas", "dirigir organizaciones - management"),
    372: ("Psicología y Ciencias Sociales", "cultura de género educación"),
    373: ("Biología y Medio Ambiente", "enfermedades forestales"),
    536: ("Derecho", "derecho financiero y tributario"),
    537: ("Derecho", "derecho financiero y tributario"),
    561: ("Psicología y Ciencias Sociales", "institución libre enseñanza"),
    640: ("Medicina y Ciencias de la Salud", "periodontología"),
    663: ("Derecho", "depósito legal"),
    692: ("Medicina y Ciencias de la Salud", "programación docente enfermería"),
    707: ("Psicología y Ciencias Sociales", "guía enseñanzas universitarias"),
    730: ("Medicina y Ciencias de la Salud", "nutrición pediátrica"),
    775: ("Ingeniería Civil y Arquitectura", "servicios obra civil"),
    785: ("Administración y Ciencias Económicas", "guía comercial"),
    799: ("Derecho", "diario de debates legislativo"),
    804: ("Literatura y Humanidades", "historia colegio minería"),
    850: ("Ingeniería Civil y Arquitectura", "resistencia materiales ingeniería"),
    852: ("Ingeniería Civil y Arquitectura", "resistencia materiales ingeniería"),
    862: ("Literatura y Humanidades", "índice bibliográfico bilindex"),
    866: ("Literatura y Humanidades", "música"),
    875: ("Psicología y Ciencias Sociales", "ciencias sociales universidad"),
    893: ("Informática e Ingeniería en Sistemas", "ingeniería en el Perú"),
    921: ("Psicología y Ciencias Sociales", "terapia cognitivo-conductual"),
    952: ("Psicología y Ciencias Sociales", "Jacques Lacan psicoanálisis"),
    960: ("Psicología y Ciencias Sociales", "Freud y Lacan"),
    979: ("Psicología y Ciencias Sociales", "teoría sociológica Weber"),
    1028: ("Psicología y Ciencias Sociales", "aprendizaje cognitivo - psicología educativa"),
    1056: ("Medicina y Ciencias de la Salud", "neurología conducta"),
    1060: ("Psicología y Ciencias Sociales", "desarrollo cognitivo educación"),
    1152: ("Matemática y Estadística", "matemática discreta"),
    1168: ("Matemática y Estadística", "análisis matemático"),
    1187: ("Matemática y Estadística", "ecuaciones diferenciales"),
    1190: ("Matemática y Estadística", "ecuaciones diferenciales ingeniería"),
    1237: ("Física y Química", "física y química didáctica - correcto"),
    1238: ("Derecho", "colección legislativa"),
    1240: ("Psicología y Ciencias Sociales", "estudios universitarios España"),
    1245: ("Psicología y Ciencias Sociales", "educación superior"),
    1261: ("Física y Química", "química orgánica farmacia - sigue siendo química"),
    1264: ("Física y Química", "química orgánica"),
    1271: ("Física y Química", "química orgánica"),
    1281: ("Medicina y Ciencias de la Salud", "anales círculo médico"),
    1282: ("Psicología y Ciencias Sociales", "guía enseñanza superior"),
    1294: ("Literatura y Humanidades", "poeta"),
    1298: ("Psicología y Ciencias Sociales", "carreras universitarias"),
    1341: ("Medicina y Ciencias de la Salud", "semana médica"),
    1343: ("Ingeniería Civil y Arquitectura", "minas y construcciones"),
    1352: ("Matemática y Estadística", "análisis y control grado superior"),
    1452: ("Psicología y Ciencias Sociales", "redes sociales sociología"),
    1458: ("Literatura y Humanidades", "filosofía Ortega y Gasset"),
    1466: ("Psicología y Ciencias Sociales", "enseñanza historia educación"),
    1543: ("Biología y Medio Ambiente", "biología celular molecular"),
    1568: ("Biología y Medio Ambiente", "agricultura ecológica"),
    1626: ("Biología y Medio Ambiente", "botánica"),
    1632: ("Derecho", "colección legislativa México"),
    1636: ("Derecho", "colección legislativa México"),
    1638: ("Psicología y Ciencias Sociales", "bienestar social"),
    1665: ("Biología y Medio Ambiente", "acciones ambientales"),
}


def clasificar_por_reglas(titulo, descripcion, categorias_fuente=""):
    """Clasifica usando mapeo fuente y reglas de título."""
    if categorias_fuente:
        cat = mapear_categoria_google(categorias_fuente.split(" | "))
        if cat:
            return cat, 0.85, "mapeo_fuente"

    texto = f"{titulo} {descripcion}".lower()
    for patron, categoria in REGLAS_TITULO:
        if re.search(patron, texto, re.IGNORECASE):
            return categoria, 0.78, "revision_manual"

    return None, 0.0, "sin_match"


def categoria_correcta(idx, libro):
    """Determina la categoría correcta para un libro de baja confianza."""
    titulo = libro["titulo"]
    desc = libro.get("descripcion", "")
    fuente = libro.get("categorias_fuente_original", "")

    if idx in CORRECCIONES_EXPLICITAS:
        cat, _ = CORRECCIONES_EXPLICITAS[idx]
        return cat, 0.82, "correccion_explicita"

    cat, conf, metodo = clasificar_por_reglas(titulo, desc, fuente)
    if cat:
        return cat, conf, metodo

    # Si no hay regla, mantener categoría actual pero validar coherencia mínima
    actual = libro["categoria"]
    cat_check, conf_check, _ = clasificar_por_reglas(titulo, desc, "")
    if cat_check and cat_check == actual:
        return actual, 0.72, "categoria_confirmada"
    if cat_check and cat_check != actual and conf_check >= 0.78:
        return cat_check, conf_check, "revision_manual"

    return actual, 0.72, "categoria_mantenida"


def main():
    with open("dataset_biblirapiro.json", encoding="utf-8") as f:
        data = json.load(f)

    cambios_cat = 0
    cambios_conf = 0
    log = []

    for idx, libro in enumerate(data):
        if libro.get("confianza_categoria", 1) >= UMBRAL:
            continue

        nueva_cat, nueva_conf, nuevo_metodo = categoria_correcta(idx, libro)
        vieja_cat = libro["categoria"]
        vieja_conf = libro["confianza_categoria"]

        if nueva_cat != vieja_cat:
            libro["categoria"] = nueva_cat
            libro["confianza_categoria"] = nueva_conf
            libro["metodo_asignacion"] = nuevo_metodo
            cambios_cat += 1
            log.append(f"CAT [{idx}] {vieja_cat} -> {nueva_cat} | {libro['titulo'][:60]}")
        elif nueva_conf > vieja_conf:
            libro["confianza_categoria"] = nueva_conf
            libro["metodo_asignacion"] = nuevo_metodo
            cambios_conf += 1

    # Guardar JSON
    with open("dataset_biblirapiro.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    # Guardar CSV sincronizado
    campos = [
        "titulo", "autores", "descripcion", "isbn", "anio", "editorial",
        "paginas", "idioma", "categoria", "confianza_categoria",
        "metodo_asignacion", "categorias_fuente_original", "fuente",
        "texto_para_clasificar",
    ]
    with open("dataset_biblirapiro.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=campos, quoting=csv.QUOTE_MINIMAL)
        writer.writeheader()
        for libro in data:
            writer.writerow({k: libro.get(k, "") for k in campos})

    # Resumen categorías
    from collections import Counter
    conteo = Counter(b["categoria"] for b in data)
    with open("resumen_categorias.txt", "w", encoding="utf-8") as f:
        f.write("BiblioRAPIRO — Resumen del Dataset\n")
        f.write("=" * 50 + "\n\n")
        f.write(f"Total de libros: {len(data)}\n\n")
        f.write("Distribución por categoría:\n")
        max_count = max(conteo.values()) if conteo else 1
        for cat in CATEGORIAS:
            n = conteo.get(cat, 0)
            barra = "█" * int(n / max_count * 70)
            f.write(f"  {cat:<45} {n:>4} {barra}\n")
        metodos = Counter(b.get("metodo_asignacion", "") for b in data)
        f.write("\nMétodos de asignación de categoría:\n")
        for m, n in metodos.most_common():
            f.write(f"  {m:<25} {n}\n")

    with open("log_correcciones.txt", "w", encoding="utf-8") as f:
        f.write(f"Cambios de categoría: {cambios_cat}\n")
        f.write(f"Cambios solo de confianza: {cambios_conf}\n\n")
        f.write("\n".join(log))

    # Verificar restantes bajo umbral
    restantes = sum(1 for b in data if b.get("confianza_categoria", 1) < UMBRAL)
    print(f"Cambios de categoría: {cambios_cat}")
    print(f"Confianza actualizada (sin cambio cat): {cambios_conf}")
    print(f"Libros aún con confianza < {UMBRAL}: {restantes}")
    print("Archivos actualizados: dataset_biblirapiro.json, dataset_biblirapiro.csv, resumen_categorias.txt")


if __name__ == "__main__":
    main()
