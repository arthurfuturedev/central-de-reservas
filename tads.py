"""
Central de Reservas — Grupo 9 (Estrutura de Dados II, UNASP EC)
tads.py: Fila (FIFO) e Pilha (LIFO) com nós encadeados.
Sem collections.deque e sem list/dict como armazenamento.
"""


class Contadores:
    """Contadores de desempenho exigidos pelo RF10."""

    def __init__(self):
        self.comparacoes = 0
        self.rotacoes = 0
        self.divisoes = 0
        self.trocas = 0
        self.nos_visitados = 0

    def zerar(self):
        self.comparacoes = 0
        self.rotacoes = 0
        self.divisoes = 0
        self.trocas = 0
        self.nos_visitados = 0

    def __str__(self):
        return (
            f"comparacoes={self.comparacoes} rotacoes={self.rotacoes} "
            f"divisoes={self.divisoes} trocas={self.trocas} "
            f"nos_visitados={self.nos_visitados}"
        )


class _No:
    __slots__ = ("valor", "prox")

    def __init__(self, valor, prox=None):
        self.valor = valor
        self.prox = prox


class Fila:
    """Fila FIFO com ponteiros para início e fim."""

    def __init__(self):
        self._ini = None
        self._fim = None
        self._tam = 0
        self.cont = Contadores()

    def __len__(self):
        return self._tam

    def vazia(self):
        return self._tam == 0

    def enfileirar(self, valor):
        no = _No(valor)
        if self._fim is None:
            self._ini = no
            self._fim = no
        else:
            self._fim.prox = no
            self._fim = no
        self._tam += 1

    def desenfileirar(self):
        if self._ini is None:
            raise IndexError("fila vazia")
        no = self._ini
        self._ini = no.prox
        if self._ini is None:
            self._fim = None
        self._tam -= 1
        self.cont.nos_visitados += 1
        return no.valor

    def frente(self):
        if self._ini is None:
            raise IndexError("fila vazia")
        return self._ini.valor

    def percorrer(self):
        """Gera os valores do início ao fim, sem remover. Conta nós visitados."""
        atual = self._ini
        while atual is not None:
            self.cont.nos_visitados += 1
            yield atual.valor
            atual = atual.prox

    def coerente(self):
        """Invariantes: _tam igual ao número de nós; _fim é o último nó."""
        n = 0
        atual = self._ini
        ultimo = None
        while atual is not None:
            n += 1
            if n > self._tam:
                return False
            ultimo = atual
            atual = atual.prox
        if n != self._tam:
            return False
        return ultimo is self._fim


class Pilha:
    """Pilha LIFO, usada para Desfazer (RF07)."""

    def __init__(self):
        self._topo = None
        self._tam = 0
        self.cont = Contadores()

    def __len__(self):
        return self._tam

    def vazia(self):
        return self._tam == 0

    def empilhar(self, valor):
        self._topo = _No(valor, self._topo)
        self._tam += 1

    def desempilhar(self):
        if self._topo is None:
            raise IndexError("pilha vazia")
        no = self._topo
        self._topo = no.prox
        self._tam -= 1
        self.cont.nos_visitados += 1
        return no.valor

    def topo(self):
        if self._topo is None:
            raise IndexError("pilha vazia")
        return self._topo.valor

    def coerente(self):
        """Invariante: _tam igual ao número de nós encadeados, sem ciclo."""
        n = 0
        atual = self._topo
        while atual is not None:
            n += 1
            if n > self._tam:
                return False
            atual = atual.prox
        return n == self._tam


def _testes():
    """Testes automatizados do módulo."""
    f = Fila()
    assert f.vazia() and f.coerente()
    for i in range(5):
        f.enfileirar(i)
    assert f.coerente() and len(f) == 5
    assert f.desenfileirar() == 0
    assert f.desenfileirar() == 1
    assert f.frente() == 2
    assert f.coerente() and len(f) == 3
    assert list(f.percorrer()) == [2, 3, 4]
    while not f.vazia():
        f.desenfileirar()
    assert f.coerente() and f.vazia()
    try:
        f.desenfileirar()
        raise AssertionError("esperava IndexError em fila vazia")
    except IndexError:
        pass

    p = Pilha()
    assert p.vazia() and p.coerente()
    for i in range(4):
        p.empilhar(i)
    assert p.coerente() and len(p) == 4 and p.topo() == 3
    assert p.desempilhar() == 3
    assert p.desempilhar() == 2
    assert p.coerente() and len(p) == 2
    p.desempilhar()
    p.desempilhar()
    assert p.coerente() and p.vazia()
    return True


if __name__ == "__main__":
    _testes()
    print("tads.py: todos os testes passaram.")
