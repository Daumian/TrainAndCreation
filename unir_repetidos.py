# -*- coding: utf-8 -*-
r"""
🧹 Une los repetidos: una sola imagen, con TODAS sus categorías.

Se corre parado en la carpeta book-covers:
    python unir_repetidos.py

Lee:
  - AAA Portadas Fotos\   (las fotos únicas que quedaron)
  - AAA Repetidas\        (las repetidas que movimos)
  - portadas_todas.csv    (una fila por foto original, primera columna = archivo)
Escribe:
  - portadas_unicas.csv   (una fila por foto única; las categorías repetidas quedan juntas: "art|bio|hor")
  - AAA Mini.csv          (si existe la carpeta AAA Mini: lo mismo, solo para esas fotos)
No borra ni mueve nada 👍
"""
import csv, hashlib, os, sys

UNICAS, REPETIDAS, CSV_TODAS = 'AAA Portadas Fotos', 'AAA Repetidas', 'portadas_todas.csv'
SALIDA, MINI = 'portadas_unicas.csv', 'AAA Mini'
COLUMNAS_A_UNIR = ['category']          # estas juntan todos sus valores distintos con "|"
FOTOS = ('.jpg', '.jpeg', '.png', '.bmp', '.webp')


def huella(ruta):
    h = hashlib.md5()
    with open(ruta, 'rb') as f:
        for pedazo in iter(lambda: f.read(1 << 20), b''):
            h.update(pedazo)
    return h.hexdigest()


def hashear(carpeta):
    if not os.path.isdir(carpeta):
        print(f'⚠️ No encontramos la carpeta "{carpeta}", la salteamos')
        return {}
    nombres = sorted(n for n in os.listdir(carpeta) if n.lower().endswith(FOTOS))
    resultado = {}
    for j, n in enumerate(nombres, 1):
        resultado[n] = huella(os.path.join(carpeta, n))
        if j % 1000 == 0 or j == len(nombres):
            print(f'   🔎 {carpeta}: {j:,}/{len(nombres):,}', end='\r')
    print()
    return resultado


def leer_csv(ruta):
    for codificacion in ('utf-8-sig', 'latin-1'):
        try:
            with open(ruta, newline='', encoding=codificacion) as f:
                lector = csv.DictReader(f)
                return lector.fieldnames, list(lector)
        except UnicodeDecodeError:
            pass
    sys.exit('❌ No pudimos leer ' + ruta)


def escribir(ruta, columnas, filas):
    with open(ruta, 'w', newline='', encoding='utf-8-sig') as f:
        escritor = csv.DictWriter(f, columnas)
        escritor.writeheader()
        escritor.writerows(filas)


print('🧹 Uniendo repetidos...')
unicas = hashear(UNICAS)                       # nombre → hash
repetidas = hashear(REPETIDAS)
if not unicas:
    sys.exit(f'❌ La carpeta "{UNICAS}" está vacía o no existe. ¿Estamos parados en book-covers?')

queda = {h: n for n, h in unicas.items()}      # hash → la foto que quedó
hash_de = {**repetidas, **unicas}              # cualquier nombre → su hash

columnas, filas = leer_csv(CSV_TODAS)
col_id = columnas[0]
unir = [c for c in COLUMNAS_A_UNIR if c in columnas]

grupos, sin_foto = {}, 0
for fila in filas:
    h = hash_de.get(os.path.basename(fila[col_id].strip()))
    if h is None or h not in queda:
        sin_foto += 1
        continue
    grupos.setdefault(queda[h], []).append(fila)

salida = []
for nombre in sorted(grupos):
    grupo = grupos[nombre]
    nueva = dict(grupo[0])                     # el resto de los datos: los de la primera fila
    nueva[col_id] = nombre
    for c in unir:
        valores = []
        for fila in grupo:
            v = fila[c].strip()
            if v and v not in valores:
                valores.append(v)
        nueva[c] = '|'.join(valores)
    nueva['repeticiones'] = len(grupo)
    nueva['archivos_originales'] = '|'.join(f[col_id] for f in grupo)
    salida.append(nueva)

columnas_salida = columnas + ['repeticiones', 'archivos_originales']
escribir(SALIDA, columnas_salida, salida)
varias = sum(1 for f in salida if '|' in f.get(unir[0], '')) if unir else 0
print(f'✅ {SALIDA}: {len(salida):,} fotos únicas, {varias:,} con más de una categoría')
if sin_foto:
    print(f'ℹ️ {sin_foto:,} filas del CSV no tenían foto y quedaron afuera')

if os.path.isdir(MINI):
    en_mini = {n for n in os.listdir(MINI) if n.lower().endswith(FOTOS)}
    por_nombre = {f[col_id]: f for f in salida}
    mini = []
    for n in sorted(en_mini):
        fila = por_nombre.get(n)
        if fila is None:                       # puede ser una repetida: la buscamos por hash
            h = huella(os.path.join(MINI, n))
            fila = por_nombre.get(queda.get(h, ''))
            if fila is not None:
                fila = {**fila, col_id: n}
        if fila is not None:
            mini.append(fila)
    escribir(MINI + '.csv', columnas_salida, mini)
    print(f'✅ {MINI}.csv: {len(mini):,} de {len(en_mini):,} fotos de la mini con sus datos')
print('🎉 Listo')
