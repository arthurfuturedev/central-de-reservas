"""
Central de Reservas — Grupo 9
arvoreb.py: Árvore B de ordem m (m >= 3), indexando o histórico de pedidos por id.
Cada nó tem no máximo m-1 chaves. Um nó que chega a m chaves é dividido
(overflow tratado de baixo para cima). Contadores (RF10): comparações,
divisões (splits) e nós visitados.
"""
from tads import Contadores


class _NoB:
    __slots__ = ("chaves", "valores", "filhos")

    def __init__(self):
        self.chaves = []
        self.valores = []
        self.filhos = []

    def folha(self):
        return len(self.filhos) == 0


class ArvoreB:
    def __init__(self, m=3):
        if not isinstance(m, int) or m < 3:
            raise ValueError("a ordem m deve ser inteiro >= 3")
        self.m = m
        self._raiz = _NoB()
        self._tam = 0
        self.cont = Contadores()

    def __len__(self):
        return self._tam

    def altura(self):
        n = self._raiz
        h = 1
        while not n.folha():
            n = n.filhos[0]
            h += 1
        return h

    # ----- busca ----------------------------------------------------------
    def buscar(self, chave):
        """Retorna o valor associado à chave ou None. Conta comparações e nós."""
        no = self._raiz
        while True:
            self.cont.nos_visitados += 1
            i = 0
            while i < len(no.chaves):
                self.cont.comparacoes += 1
                if chave == no.chaves[i]:
                    return no.valores[i]
                if chave < no.chaves[i]:
                    break
                i += 1
            if no.folha():
                return None
            no = no.filhos[i]

    def valores(self):
        """Todos os valores em ordem de chave (percurso em ordem simétrica)."""
        out = []
        self._val(self._raiz, out)
        return out

    def _val(self, no, out):
        if no.folha():
            for v in no.valores:
                out.append(v)
            return
        for i in range(len(no.chaves)):
            self._val(no.filhos[i], out)
            out.append(no.valores[i])
        self._val(no.filhos[len(no.chaves)], out)

    # ----- inserção -------------------------------------------------------
    def inserir(self, chave, valor):
        if self.buscar(chave) is not None:
            raise KeyError(f"chave repetida: {chave}")
        res = self._ins(self._raiz, chave, valor)
        if res is not None:
            mk, mv, direito = res
            nova = _NoB()
            nova.chaves = [mk]
            nova.valores = [mv]
            nova.filhos = [self._raiz, direito]
            self._raiz = nova
        self._tam += 1

    def _ins(self, no, chave, valor):
        self.cont.nos_visitados += 1
        i = 0
        while i < len(no.chaves):
            self.cont.comparacoes += 1
            if chave < no.chaves[i]:
                break
            i += 1
        if no.folha():
            no.chaves.insert(i, chave)
            no.valores.insert(i, valor)
        else:
            res = self._ins(no.filhos[i], chave, valor)
            if res is None:
                return None
            mk, mv, direito = res
            no.chaves.insert(i, mk)
            no.valores.insert(i, mv)
            no.filhos.insert(i + 1, direito)
        if len(no.chaves) >= self.m:
            return self._dividir(no)
        return None

    def _dividir(self, no):
        self.cont.divisoes += 1
        meio = len(no.chaves) // 2
        direito = _NoB()
        direito.chaves = no.chaves[meio + 1:]
        direito.valores = no.valores[meio + 1:]
        if not no.folha():
            direito.filhos = no.filhos[meio + 1:]
            no.filhos = no.filhos[:meio + 1]
        mk = no.chaves[meio]
        mv = no.valores[meio]
        no.chaves = no.chaves[:meio]
        no.valores = no.valores[:meio]
        return mk, mv, direito

    # ----- invariantes ----------------------------------------------------
    def coerente(self):
        """Verifica: chaves ordenadas em cada nó, limites de chaves por nó
        (mínimo ceil(m/2)-1 exceto raiz, máximo m-1), filhos = chaves + 1 nos
        internos, todas as folhas na mesma profundidade, faixas de chaves
        respeitadas entre pais e filhos, e total de chaves igual a len()."""
        minimo = (self.m + 1) // 2 - 1
        ok, total, _ = self._chk(self._raiz, None, None, True, minimo)
        return ok and total == self._tam

    def _chk(self, no, lo, hi, raiz, minimo):
        """Retorna (ok, total_de_chaves, profundidade_das_folhas)."""
        falha = (False, 0, None)
        n = len(no.chaves)
        if n > self.m - 1:
            return falha
        if not raiz and n < minimo:
            return falha
        if len(no.valores) != n:
            return falha
        for i in range(n):
            if i > 0 and not (no.chaves[i - 1] < no.chaves[i]):
                return falha
            if lo is not None and not (lo < no.chaves[i]):
                return falha
            if hi is not None and not (no.chaves[i] < hi):
                return falha
        if no.folha():
            return True, n, 0
        if len(no.filhos) != n + 1:
            return falha
        total = n
        prof = None
        for i in range(n + 1):
            lo_i = lo if i == 0 else no.chaves[i - 1]
            hi_i = hi if i == n else no.chaves[i]
            ok, c, p = self._chk(no.filhos[i], lo_i, hi_i, False, minimo)
            if not ok:
                return falha
            if prof is None:
                prof = p
            elif prof != p:
                return falha
            total += c
        return True, total, prof + 1


def _testes():
    """Testes automatizados para m = 3, 5 e 10: inserções, buscas e coerente()."""
    import random

    rng = random.Random(11)
    for m in (3, 5, 10):
        arv = ArvoreB(m)
        chaves = []
        for _ in range(400):
            k = rng.randint(1, 100000)
            if arv.buscar(k) is None:
                chaves.append(k)
                arv.inserir(k, k * 2)
                assert arv.coerente(), f"m={m}: incoerente após inserção"
        for k in chaves[:50]:
            assert arv.buscar(k) == k * 2, f"m={m}: chave não encontrada"
        assert len(arv) == len(chaves)
        assert arv.cont.divisoes > 0
    return True


if __name__ == "__main__":
    _testes()
    print("arvoreb.py: todos os testes passaram.")
