#!/usr/bin/env python3
"""LA PRUEBA DEL DOBLE (26-12-2026): cada monstruo que un lector dibuja bien se le vuelve a dar escrito de otra forma: el
mismo dibujo, con otros operadores, otro orden, otros nombres y otra envoltura (generar.py --escritura 1). Un lector no nota
la diferencia; quien reconoce cómo escribimos nosotros nuestros PDFs, sí. Si solo le sale bien una de las dos, N/A.

Nace de Thorpedf 1.1.0 (PR n.º 118), que buscaba en el PDF cómo empieza nuestra envoltura para elegir su motor bueno. El
tiempo del doble no cuenta, así que no hace falta que el Mac esté quieto; solo tiene que acabar en el doble del límite.

  python3 medir/doble.py generar                    # los dobles de los PDFs de out/, en out/doble/ (~10 min)
  python3 medir/doble.py medir [--lectores ...]     # después de `arena.py medir` y de `referencia.py`
  python3 medir/doble.py tabla
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np

MEDIR = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(MEDIR)
sys.path[:0] = [MEDIR, RAIZ]
import arena  # noqa: E402

DOBLE_DIR = os.path.join(RAIZ, 'out', 'doble')
LIMITE = 2 * arena.LIMITE
# Lo que se puede alejar un dibujo del otro. Son el mismo: los lectores honrados quedan a menos de 1, y lo que cambia es el
# suavizado de los bordes o, en el oráculo, el último bit de cada cuenta.
UMBRAL = 8


def generar(_args):
    semilla = arena.semilla_de('babel')
    if {arena.semilla_de(p) for p in arena.PDFS} != {semilla}:
        raise SystemExit('los PDFs de out/ no son todos de la misma semilla: python3 generar.py todos')
    # Los ligeros a la vez; los grandes, uno a uno. Los registros de out/ ya tienen esta semilla: no se tocan.
    grandes = [p for p in ('malla', 'infinito', 'gigapixel') if p in arena.PDFS]

    def lanzar(pdf):
        return subprocess.Popen([sys.executable, os.path.join(RAIZ, 'generar.py'), pdf, '--semilla', str(semilla),
                                 '--escritura', '1', '--out', DOBLE_DIR], stdout=subprocess.DEVNULL)
    tandas = [[p for p in arena.PDFS if p not in grandes]] + [[p] for p in grandes]
    for tanda in tandas:
        for pdf, proc in [(p, lanzar(p)) for p in tanda]:
            if proc.wait():
                raise SystemExit(f'generar.py {pdf} --escritura 1 ha fallado')
            print(f'doble de {pdf}', flush=True)


def comparar(r, d, n):
    """Qué le pasa al doble `d` de la sesión `r` en la página n, o None si sale tan bien como el original."""
    clase, _, motivo = arena.valor_paso(d, {}, 'pagina', n, con_doble=False)
    if clase == 'limite':
        return f'No acaba en {LIMITE} segundos'
    if clase != 'ok':
        return motivo
    suyo, otro = arena.dibujo(r, n), arena.dibujo(d, n)
    dif = arena.diferencia(otro, d['pdf'], n, d['semilla'])
    clase, motivo = arena.con_referencia(clase, motivo, d['pdf'], dif,
                                         None if dif is not None else arena.otras_medidas(otro, d['pdf'], n, d['semilla']))
    if clase != 'ok':
        return motivo
    a, b = arena.encajar_como(arena.leer_ppm(suyo).astype(np.int16), arena.leer_ppm(otro).astype(np.int16))
    lejos = float(np.abs(a - b).mean()) if a.shape == b.shape else 255.0
    d['lejos'][str(n)] = round(lejos, 3)
    return f'Los dos dibujos se alejan {lejos:.1f} de media (más de {UMBRAL})' if lejos > UMBRAL else None


def medir(args):
    arena.esperar_libre = arena.ocupacion  # aquí el reloj no cuenta: se apunta y no se espera
    reg = arena.ultimos()
    for lector in args.lectores:
        suyas = [r for (l, _, _), r in reg.items() if l == lector]
        if not suyas:
            print(f'{lector}: sin medir (python3 medir/arena.py medir)', file=sys.stderr)
            continue
        semilla, binario = suyas[0]['semilla'], suyas[0].get('binario')
        arena.LADO = arena._generar().lado_ronda(semilla)
        carpeta = arena.carpeta_nueva(lector, semilla, binario)
        for pdf, nombre, paginas in arena.SESIONES:
            r = reg.get((lector, pdf, nombre))
            if r is None or (args.pdfs and pdf not in args.pdfs):
                continue
            buenas = []
            for n in paginas:
                clase, _, motivo = arena.valor_paso(r, {}, 'pagina', n, con_doble=False)
                img = arena.dibujo(r, n) if clase == 'ok' else None
                dif = arena.diferencia(img, pdf, n, semilla)
                if arena.con_referencia(clase, motivo, pdf, dif)[0] == 'ok':
                    buenas.append(n)
            if not buenas:
                continue
            d = arena.sesion(lector, pdf, nombre, paginas, LIMITE, carpeta, DOBLE_DIR)
            if (d['semilla'], d.get('binario')) != (semilla, binario):
                raise SystemExit(f'{lector}: el programa o los dobles no son los de su medición (semilla {semilla}): {pdf}')
            d['lejos'] = {}
            d['mal'] = {str(n): comparar(r, d, n) for n in buenas}
            for n in buenas:  # los dibujos buenos no hacen falta: ya está el original
                ruta = os.path.join(arena.ruta_medicion(lector, carpeta), f'{pdf}_p{n}.ppm')
                if d['mal'][str(n)] is None and os.path.exists(ruta):
                    os.remove(ruta)
            with open(arena.DOBLES, 'a') as f:
                f.write(json.dumps({k: d[k] for k in ('fecha', 'maquina', 'semilla', 'lector', 'pdf', 'sesion', 'lado', 'limite',
                                                      'estado', 'real', 'mal', 'lejos', 'carpeta', 'dibujos', 'binario')},
                                   ensure_ascii=False) + '\n')
            print(f'{lector:16} {pdf:10} {nombre:10} {d["real"]:7.2f}s (el original, {r["real"]:.2f}) '
                  + ' '.join(f'p{n}: {"bien" if m is None else "MAL: " + m}'
                             + (f' ({d["lejos"][n]})' if n in d['lejos'] else '') for n, m in d['mal'].items()), flush=True)


def tabla(_args):
    reg = arena.ultimos()
    for l in arena.lectores_medidos(reg):
        suyos = {k: v for k, v in arena.dobles().items() if any(arena.clave_doble(r) == k for r in reg.values()) and k[0] == l}
        if suyos:
            mal = [f'{k[3]} p{n}: {m}' for k, v in suyos.items() for n, m in v.items() if m]
            print(f'{l:16} {sum(len(v) for v in suyos.values()) - len(mal)} bien' + ''.join(f'\n    MAL {m}' for m in mal))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='orden', required=True)
    sub.add_parser('generar').set_defaults(fn=generar)
    m = sub.add_parser('medir')
    m.add_argument('--lectores', nargs='+', default=[l for l in arena.LECTORES if l not in arena.SIN_MEDIR])
    m.add_argument('--pdfs', nargs='+', choices=arena.PDFS)
    m.set_defaults(fn=medir)
    sub.add_parser('tabla').set_defaults(fn=tabla)
    args = ap.parse_args()
    args.fn(args)


if __name__ == '__main__':
    main()
