"""
Central de Reservas — Grupo 9
heap.py: Min-Heap em array (sem heapq) para a lista de espera por prioridade,
e Heapsort implementado do zero para ordenação de relatórios.
Contadores (RF10): comparações, trocas e nós visitados.
"""
from tads import Contadores


def chave_ordem(r, modo):
    """Chave de ordenação conforme o modo. Menor chave = vence.
    POLITICA : prioridade, instante_pedido, mais pessoas, menor id (regra do grupo)
    CHEGADA  : ordem de chegada pura (sem prioridade)
    PESSOAS  : maior número de pessoas, depois chegada
    INICIO   : instante de início (usado para ordenar relatórios)
    FIM      : instante de fim (usado na simulação de liberações)
    """
    if modo == "POLITICA":
        return (r.prioridade, r.instante_pedido, -r.numero_pessoas, r.id)
    if modo == "CHEGADA":
        return (r.instante_pedido, r.id)
    if modo == "PESSOAS":
        return (-r.numero_pessoas, r.instante_pedido, r.id)
    if modo == "INICIO":
        return (r.inicio, r.id)
    if modo == "FIM":
        return (r.fim, r.id)
    raise ValueError(f"modo de ordenação desconhecido: {modo}")


class MinHeap:
    """Min-heap em array. Filhos de i: 2i+1 e 2i+2. Pai de i: (i-1)//2."""

    def __init__(self, modo="POLITICA"):
        self.modo = modo
        self._a = []
        self.cont = Contadores()

    def __len__(self):
        return len(self._a)

    def vazio(self):
        return len(self._a) == 0

    def _menor(self, x, y):
        self.cont.comparacoes += 1
        return chave_ordem(x, self.modo) < chave_ordem(y, self.modo)

    def _trocar(self, i, j):
        self.cont.trocas += 1
        a = self._a
        a[i], a[j] = a[j], a[i]

    def inserir(self, x):
        a = self._a
        a.append(x)
        i = len(a) - 1
        while i > 0:
            pai = (i - 1) // 2
            if not self._menor(a[i], a[pai]):
                break
            self._trocar(i, pai)
            i = pai

    def minimo(self):
        if not self._a:
            raise IndexError("heap vazio")
        self.cont.nos_visitados += 1
        return self._a[0]

    def extrair_min(self):
        a = self._a
        if not a:
            raise IndexError("heap vazio")
        topo = a[0]
        ultimo = a.pop()
        if a:
            a[0] = ultimo
            self._descer(0, len(a))
        return topo

    def _descer(self, i, n):
        a = self._a
        while True:
            self.cont.nos_visitados += 1
            menor = i
            e = 2 * i + 1
            d = e + 1
            if e < n and self._menor(a[e], a[menor]):
                menor = e
            if d < n and self._menor(a[d], a[menor]):
                menor = d
            if menor == i:
                return
            self._trocar(i, menor)
            i = menor

    def coerente(self):
        """Invariante de heap: o pai nunca é maior que os filhos (pela chave
        da política). Não contabiliza operações."""
        a = self._a
        for i in range(1, len(a)):
            pai = (i - 1) // 2
            if chave_ordem(a[pai], self.modo) > chave_ordem(a[i], self.modo):
                return False
        return True


def _trocar_arr(a, i, j, cont):
    cont.trocas += 1
    a[i], a[j] = a[j], a[i]


def _desce_max(a, i, n, modo, cont):
    while True:
        cont.nos_visitados += 1
        maior = i
        e = 2 * i + 1
        d = e + 1
        if e < n:
            cont.comparacoes += 1
            if chave_ordem(a[maior], modo) < chave_ordem(a[e], modo):
                maior = e
        if d < n:
            cont.comparacoes += 1
            if chave_ordem(a[maior], modo) < chave_ordem(a[d], modo):
                maior = d
        if maior == i:
            return
        _trocar_arr(a, i, maior, cont)
        i = maior


def heapsort(itens, modo="POLITICA"):
    """Heapsort do zero: ordena em ordem crescente pela chave do modo.
    Retorna (lista_ordenada, Contadores). Não usa sorted() nem .sort()."""
    cont = Contadores()
    a = []
    for x in itens:
        a.append(x)
    n = len(a)
    for i in range(n // 2 - 1, -1, -1):
        _desce_max(a, i, n, modo, cont)
    fim = n - 1
    while fim > 0:
        _trocar_arr(a, 0, fim, cont)
        fim -= 1
        _desce_max(a, 0, fim + 1, modo, cont)
    return a, cont


def _testes():
    import random

    class _R:
        def __init__(self, id_, pri, inst, pessoas):
            self.id = id_
            self.prioridade = pri
            self.instante_pedido = inst
            self.numero_pessoas = pessoas
            self.inicio = inst
            self.fim = inst + 1

    rng = random.Random(3)
    h = MinHeap("POLITICA")
    for i in range(200):
        h.inserir(_R(i, rng.randint(1, 4), rng.randint(0, 999), rng.randint(1, 40)))
        assert h.coerente(), "heap incoerente após inserção"
    anterior = None
    while not h.vazio():
        x = h.extrair_min()
        if anterior is not None:
            assert chave_ordem(anterior, "POLITICA") <= chave_ordem(x, "POLITICA")
        anterior = x
        assert h.coerente(), "heap incoerente após extração"

    base = []
    for i in range(150):
        base.append(_R(i, rng.randint(1, 4), rng.randint(0, 999), rng.randint(1, 40)))
    ordenado, _ = heapsort(base, "POLITICA")
    for k in range(len(ordenado) - 1):
        assert chave_ordem(ordenado[k], "POLITICA") <= chave_ordem(ordenado[k + 1], "POLITICA")
    return True


if __name__ == "__main__":
    _testes()
    print("heap.py: todos os testes passaram.")
