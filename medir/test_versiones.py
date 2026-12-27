"""Las versiones de los monstruos: python3 medir/test_versiones.py"""
import argparse
import os
import sys
import unittest

MEDIR = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [MEDIR, os.path.dirname(MEDIR)]
import arena  # noqa: E402
import figuras  # noqa: E402


def rasgos(semilla, monstruo, v):
    return figuras.envoltura(argparse.Namespace(semilla=semilla, escritura=v), monstruo)


class Versiones(unittest.TestCase):
    def test_nadie_tiene_una_ronda_facil(self):
        """Con cualquier semilla, cada rasgo sale puesto y sin poner, y el monstruo va de las tres formas."""
        for semilla in range(200):
            for m in figuras.MONSTRUOS:
                vs = [rasgos(semilla, m, v) for v in range(1, figuras.VERSIONES + 1)]
                self.assertEqual({e['forma'] for e in vs}, set(figuras.FORMAS))
                for k in figuras.RASGOS:
                    self.assertEqual({e[k] for e in vs}, {True, False}, (semilla, m, k))

    def test_la_del_reloj_es_la_dificil(self):
        for semilla in range(50):
            e = rasgos(semilla, 'abismo', 0)
            self.assertTrue(e['pinta'] and e['doble_q'])
            self.assertEqual(e['forma'], 'suelto')

    def test_limite(self):
        """El del original, y el doble de lo que tarda él si ya va justo; también en lo medido con más margen."""
        def mal(original, s, m=None):
            r = arena.version_al_limite({'original': original, 'mal': {'1': m}, 'tiempos': {'1': s}})
            return r['mal']['1'], r['tiempos']['1']
        self.assertEqual(mal(0.1, 89), (None, 89))
        self.assertEqual(mal(0.1, 140), ('No acaba en 90 segundos', None))
        self.assertEqual(mal(0.1, None, 'No acaba en 180 segundos'), ('No acaba en 90 segundos', None))
        self.assertEqual(mal(89.9, 90.7), (None, 90.7))
        self.assertEqual(mal(0.1, 5, 'Página en blanco'), ('Página en blanco', 5))

    def test_que_version_se_ensena(self):
        r = {'lector': 'x', 'semilla': 7, 'binario': 'b', 'pdf': 'abismo', 'sesion': 'portada', 'cpu': 1, 'rss_mb': 1}

        def con(*vs):
            arena.versiones = lambda: {arena.clave_version(r): {
                i: {'version': i, 'mal': {'1': m}, 'tiempos': {'1': s}, 'cpu': 9, 'rss_mb': 9} for i, (s, m) in enumerate(vs, 1)}}
            return arena.version_a_mostrar(r, 1, 0.3, 'na' if any(m for _, m in vs) else 'ok')
        guardada = arena.versiones
        try:
            self.assertEqual((lambda v: (v['n'], v['pagina'], v['original'], v['cpu']))(con((0.2, None), (20, None), (5, None))),
                             (2, 20, 0.3, 9))
            self.assertEqual((lambda v: (v['n'], v['pagina']))(con((0.1, None), (0.2, None), (0.1, None))), (0, 0.3))
            self.assertEqual(con((50, None), (1, 'Página en blanco'), (None, 'No acaba en 90 segundos'))['n'], 2)
            arena.versiones = lambda: {}
            self.assertIsNone(arena.version_a_mostrar(r, 1, 0.3, 'ok'))
        finally:
            arena.versiones = guardada


if __name__ == '__main__':
    unittest.main()
