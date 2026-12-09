"""
Central de Reservas — Grupo 9
arvore.py: ArvoreAgenda, BST e AVL na mesma classe (modo="BST" | "AVL").
Indexação por instante de início. A chave é (inicio, id), o que torna
cada chave única mesmo quando dois pedidos começam no mesmo instante.
Contadores (RF10): comparações, rotações, nós visitados.
"""
from tads import Contadores


class _No:
    __slots__ = ("chave", "reserva", "esq", "dir", "altura")

    def __init__(self, reserva):
        self.reserva = reserva
        self.chave = (reserva.inicio, reserva.id)
        self.esq = None
        self.dir = None
        self.altura = 1


class _Elo:
    """Lista encadeada com todas as reservas, usada pela varredura."""
    __slots__ = ("reserva", "prox")

    def __init__(self, reserva):
        self.reserva = reserva
        self.prox = None


def _alt(n):
    return 0 if n is None else n.altura


def _atualiza(n):
    n.altura = 1 + max(_alt(n.esq), _alt(n.dir))


class ArvoreAgenda:
    def __init__(self, modo="BST"):
        if modo not in ("BST", "AVL"):
            raise ValueError("modo deve ser BST ou AVL")
        self.modo = modo
        self._raiz = None
        self._tam = 0
        self._ini = None
        self._fim = None
        self.cont = Contadores()

    def __len__(self):
        return self._tam

    def altura(self):
        return _alt(self._raiz)

    def _cmp(self, a, b):
        self.cont.comparacoes += 1
        if a < b:
            return -1
        if a > b:
            return 1
        return 0

    # ----- inserção -------------------------------------------------------
    def inserir(self, reserva):
        self._raiz = self._ins(self._raiz, reserva)
        self._tam += 1
        self._anexar(reserva)

    def _ins(self, n, reserva):
        if n is None:
            return _No(reserva)
        self.cont.nos_visitados += 1
        chave = (reserva.inicio, reserva.id)
        if self._cmp(chave, n.chave) < 0:
            n.esq = self._ins(n.esq, reserva)
        else:
            n.dir = self._ins(n.dir, reserva)
        _atualiza(n)
        return self._balancear(n) if self.modo == "AVL" else n

    # ----- remoção --------------------------------------------------------
    def remover(self, reserva):
        chave = (reserva.inicio, reserva.id)
        self._raiz = self._rem(self._raiz, chave)
        self._tam -= 1
        self._desanexar(reserva)

    def _rem(self, n, chave):
        if n is None:
            raise KeyError(f"chave ausente: {chave}")
        self.cont.nos_visitados += 1
        c = self._cmp(chave, n.chave)
        if c < 0:
            n.esq = self._rem(n.esq, chave)
        elif c > 0:
            n.dir = self._rem(n.dir, chave)
        else:
            if n.esq is None:
                return n.dir
            if n.dir is None:
                return n.esq
            s = n.dir
            while s.esq is not None:
                s = s.esq
            n.chave = s.chave
            n.reserva = s.reserva
            n.dir = self._rem(n.dir, s.chave)
        _atualiza(n)
        return self._balancear(n) if self.modo == "AVL" else n

    # ----- balanceamento AVL ----------------------------------------------
    def _fb(self, n):
        return _alt(n.esq) - _alt(n.dir)

    def _balancear(self, n):
        fb = self._fb(n)
        if fb > 1:
            if self._fb(n.esq) < 0:
                n.esq = self._rot_esq(n.esq)
            return self._rot_dir(n)
        if fb < -1:
            if self._fb(n.dir) > 0:
                n.dir = self._rot_dir(n.dir)
            return self._rot_esq(n)
        return n

    def _rot_dir(self, y):
        self.cont.rotacoes += 1
        x = y.esq
        y.esq = x.dir
        x.dir = y
        _atualiza(y)
        _atualiza(x)
        return x

    def _rot_esq(self, x):
        self.cont.rotacoes += 1
        y = x.dir
        x.dir = y.esq
        y.esq = x
        _atualiza(x)
        _atualiza(y)
        return y

    # ----- consultas ------------------------------------------------------
    def faixa(self, ini, fim):
        """Reservas que se sobrepõem a [ini, fim). Percorre a árvore podando
        a subárvore direita quando o início do nó já é >= fim."""
        out = []
        self._faixa(self._raiz, ini, fim, out)
        return out

    def _faixa(self, n, ini, fim, out):
        if n is None:
            return
        self.cont.nos_visitados += 1
        self.cont.comparacoes += 1
        r = n.reserva
        if r.inicio < fim:
            self._faixa(n.esq, ini, fim, out)
            if r.fim > ini:
                out.append(r)
            self._faixa(n.dir, ini, fim, out)
        else:
            self._faixa(n.esq, ini, fim, out)

    def varredura(self, ini, fim):
        """Linha de base: percorre todas as reservas na lista encadeada."""
        out = []
        atual = self._ini
        while atual is not None:
            self.cont.nos_visitados += 1
            self.cont.comparacoes += 2
            r = atual.reserva
            if r.inicio < fim and r.fim > ini:
                out.append(r)
            atual = atual.prox
        return out

    def percurso(self, ordem="em-ordem"):
        if ordem not in ("pre-ordem", "em-ordem", "pos-ordem"):
            raise ValueError("ordem inválida")
        out = []
        self._perc(self._raiz, ordem, out)
        return out

    def _perc(self, n, ordem, out):
        if n is None:
            return
        self.cont.nos_visitados += 1
        if ordem == "pre-ordem":
            out.append(n.reserva)
        self._perc(n.esq, ordem, out)
        if ordem == "em-ordem":
            out.append(n.reserva)
        self._perc(n.dir, ordem, out)
        if ordem == "pos-ordem":
            out.append(n.reserva)

    # ----- varredura: lista encadeada auxiliar ----------------------------
    def _anexar(self, reserva):
        e = _Elo(reserva)
        if self._fim is None:
            self._ini = e
            self._fim = e
        else:
            self._fim.prox = e
            self._fim = e

    def _desanexar(self, reserva):
        ant = None
        atual = self._ini
        while atual is not None and atual.reserva is not reserva:
            ant = atual
            atual = atual.prox
        if atual is None:
            raise KeyError("reserva ausente na varredura")
        if ant is None:
            self._ini = atual.prox
        else:
            ant.prox = atual.prox
        if atual is self._fim:
            self._fim = ant

    # ----- invariantes ----------------------------------------------------
    def coerente(self):
        """Verifica: ordem de busca, altura correta em cada nó, fator de
        balanceamento em [-1, 1] (AVL), contagem de nós e da lista auxiliar."""
        ok, _ = self._chk(self._raiz, None, None)
        if not ok:
            return False
        if self._contar(self._raiz) != self._tam:
            return False
        n = 0
        atual = self._ini
        ultimo = None
        while atual is not None:
            n += 1
            ultimo = atual
            atual = atual.prox
        if n != self._tam:
            return False
        return ultimo is self._fim

    def _chk(self, n, lo, hi):
        """Retorna (ok, altura) de cada subárvore; lo e hi são limites exclusivos."""
        if n is None:
            return True, 0
        if lo is not None and not (lo < n.chave):
            return False, 0
        if hi is not None and not (n.chave < hi):
            return False, 0
        okE, hE = self._chk(n.esq, lo, n.chave)
        if not okE:
            return False, 0
        okD, hD = self._chk(n.dir, n.chave, hi)
        if not okD:
            return False, 0
        altura = 1 + max(hE, hD)
        if n.altura != altura:
            return False, 0
        if self.modo == "AVL" and abs(hE - hD) > 1:
            return False, 0
        return True, altura

    def _contar(self, n):
        if n is None:
            return 0
        return 1 + self._contar(n.esq) + self._contar(n.dir)


def _testes():
    """Testes automatizados: inserções, remoções e coerente() nos dois modos."""
    import random

    class _R:
        def __init__(self, id_, inicio, fim):
            self.id = id_
            self.inicio = inicio
            self.fim = fim

    rng = random.Random(7)
    for modo in ("BST", "AVL"):
        arv = ArvoreAgenda(modo)
        rs = []
        for i in range(300):
            ini = rng.randint(0, 2000)
            r = _R(i, ini, ini + rng.randint(10, 90))
            rs.append(r)
            arv.inserir(r)
            assert arv.coerente(), f"{modo}: incoerente após inserção {i}"
        assert len(arv) == 300
        for r in rs[::2]:
            arv.remover(r)
            assert arv.coerente(), f"{modo}: incoerente após remoção"
        assert len(arv) == 150
        if modo == "AVL":
            assert arv.altura() <= 12, "altura AVL fora do limite"
        # faixa e varredura devem devolver o mesmo conjunto
        a = ids_em_ordem(arv.faixa(500, 700))
        b = ids_em_ordem(arv.varredura(500, 700))
        assert a == b, f"{modo}: faixa e varredura divergem"
    return True


def ids_em_ordem(lista):
    """Apenas para os testes: conjunto de ids em ordem crescente, via
    contagem de presença (sem sorted())."""
    marca = [False] * 300
    for r in lista:
        marca[r.id] = True
    return [i for i in range(300) if marca[i]]


if __name__ == "__main__":
    _testes()
    print("arvore.py: todos os testes passaram.")
