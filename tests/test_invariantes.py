"""Roda as rotinas de teste de cada módulo pelo pytest (usadas também na opção 15 do menu)."""
import pathlib
import sys

import pytest

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.setrecursionlimit(20000)

import arvore  # noqa: E402
import arvoreb  # noqa: E402
import cadastro  # noqa: E402
import heap  # noqa: E402
import tads  # noqa: E402


@pytest.mark.parametrize(
    "modulo",
    [tads, arvore, arvoreb, heap, cadastro],
    ids=["fila-e-pilha", "bst-e-avl", "arvore-b", "heap-e-heapsort", "regras-da-central"],
)
def test_invariantes(modulo):
    modulo._testes()


def test_relatorio_gera_os_cinco_experimentos(tmp_path):
    import relatorio

    saida = tmp_path / "relatorio.txt"
    relatorio.gerar(str(RAIZ / "dados"), str(saida), "simulada")
    texto = saida.read_text(encoding="utf-8")
    for experimento in ("A1", "A2", "A3", "A4", "A5"):
        assert experimento in texto
