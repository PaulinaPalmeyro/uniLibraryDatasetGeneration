#!/usr/bin/env python3
"""Parche de correcciones puntuales tras revisión manual."""
import csv
import json
from build_dataset import CATEGORIAS
from collections import Counter

# idx -> (categoria_correcta, confianza)
PARCHES = {
    119: ("Informática e Ingeniería en Sistemas", 0.82),
    354: ("Administración y Ciencias Económicas", 0.82),
    591: ("Física y Química", 0.82),
    724: ("Administración y Ciencias Económicas", 0.82),  # administración servicios alimentación
    984: ("Psicología y Ciencias Sociales", 0.82),
    987: ("Psicología y Ciencias Sociales", 0.82),
    1261: ("Física y Química", 0.82),
    1262: ("Física y Química", 0.82),
    1263: ("Física y Química", 0.82),
    1264: ("Física y Química", 0.82),
    1271: ("Física y Química", 0.82),
    1290: ("Psicología y Ciencias Sociales", 0.82),
    1295: ("Física y Química", 0.82),
    1329: ("Física y Química", 0.82),
    1477: ("Literatura y Humanidades", 0.82),
    1483: ("Literatura y Humanidades", 0.82),
    1509: ("Literatura y Humanidades", 0.82),
    1510: ("Administración y Ciencias Económicas", 0.82),
    1526: ("Literatura y Humanidades", 0.82),
    1545: ("Biología y Medio Ambiente", 0.82),
    1546: ("Biología y Medio Ambiente", 0.82),
    1612: ("Biología y Medio Ambiente", 0.82),  # diagnóstico microbiológico
    1665: ("Biología y Medio Ambiente", 0.82),
    923: ("Psicología y Ciencias Sociales", 0.82),
    1035: ("Psicología y Ciencias Sociales", 0.82),
    1460: ("Derecho", 0.82),
    1464: ("Derecho", 0.82),
}

with open("dataset_biblirapiro.json", encoding="utf-8") as f:
    data = json.load(f)

for idx, (cat, conf) in PARCHES.items():
    data[idx]["categoria"] = cat
    data[idx]["confianza_categoria"] = conf
    data[idx]["metodo_asignacion"] = "revision_manual"

with open("dataset_biblirapiro.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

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

conteo = Counter(b["categoria"] for b in data)
with open("resumen_categorias.txt", "w", encoding="utf-8") as f:
    f.write("BiblioRAPIRO — Resumen del Dataset\n")
    f.write("=" * 50 + "\n\n")
    f.write(f"Total de libros: {len(data)}\n\n")
    f.write("Distribución por categoría:\n")
    max_count = max(conteo.values())
    for cat in CATEGORIAS:
        n = conteo.get(cat, 0)
        barra = "█" * int(n / max_count * 70)
        f.write(f"  {cat:<45} {n:>4} {barra}\n")
    metodos = Counter(b.get("metodo_asignacion", "") for b in data)
    f.write("\nMétodos de asignación de categoría:\n")
    for m, n in metodos.most_common():
        f.write(f"  {m:<25} {n}\n")

print(f"Aplicados {len(PARCHES)} parches")
