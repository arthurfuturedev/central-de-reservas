"""
Central de Reservas — Grupo 9
cadastro.py: Central de Reservas.
  - Recursos (RF02): cadastro, edição e remoção com validação.
  - Pedidos (RF03): registro com validação e política de prioridade.
  - Disponibilidade (RF05), agenda por faixa (RF04), lista de espera (RF06).
  - Desfazer com Pilha (RF07), histórico indexado em Árvore B (RF08).
  - Malha de caminhada (trechos.csv) e gargalos de deslocamento.
  - E/S: inventario.json, ficha separada por ';', pedidos.csv e trechos.csv.

Política de prioridade (regra do grupo):
  1 aula regular | 2 evento institucional | 3 projeto ou extensão | 4 uso livre.
  Conflito: 1) menor prioridade; 2) menor instante_pedido; 3) mais pessoas;
  4) menor id. Reserva confirmada só é deslocada por aula regular (1) sobre
  reservas de classe 3 ou 4.
"""
import csv
import json
import random

from tads import Fila, Pilha, Contadores
from arvore import ArvoreAgenda
from arvoreb import ArvoreB
from heap import MinHeap, heapsort

NOMES_CLASSE = ("aula regular", "evento institucional", "projeto ou extensão", "uso livre")


def prioridade_de(nome):
    """Número da classe (1..4) a partir do nome, ou None se a classe não existir."""
    for i in range(4):
        if NOMES_CLASSE[i] == nome:
            return i + 1
    return None
TIPOS_RECURSO = ("sala", "auditorio", "laboratorio", "equipamento")
POLITICAS = ("POLITICA", "CHEGADA", "PESSOAS")


def _inteiro(x):
    return isinstance(x, int) and not isinstance(x, bool)


class Recurso:
    __slots__ = ("codigo", "tipo", "capacidade", "local")

    def __init__(self, codigo, tipo, capacidade, local):
        self.codigo = codigo
        self.tipo = tipo
        self.capacidade = capacidade
        self.local = local


class Reserva:
    __slots__ = ("id", "instante_pedido", "recurso", "local", "inicio", "fim",
                 "solicitante_tipo", "numero_pessoas", "prioridade",
                 "desfecho_observado", "estado", "decisao")

    def __init__(self, id_, instante_pedido, recurso, local, inicio, fim,
                 solicitante_tipo, numero_pessoas, desfecho_observado=""):
        self.id = id_
        self.instante_pedido = instante_pedido
        self.recurso = recurso
        self.local = local
        self.inicio = inicio
        self.fim = fim
        self.solicitante_tipo = solicitante_tipo
        self.numero_pessoas = numero_pessoas
        self.prioridade = prioridade_de(solicitante_tipo)
        self.desfecho_observado = desfecho_observado
        self.estado = "pendente"
        self.decisao = ""


class Trecho:
    __slots__ = ("origem", "destino", "minutos")

    def __init__(self, origem, destino, minutos):
        self.origem = origem
        self.destino = destino
        self.minutos = minutos


class _Registro:
    """Estado de um recurso: agendas BST e AVL com os mesmos pedidos e lista de espera."""
    __slots__ = ("recurso", "bst", "avl", "espera")

    def __init__(self, recurso, modo_espera, politica):
        self.recurso = recurso
        self.bst = ArvoreAgenda("BST")
        self.avl = ArvoreAgenda("AVL")
        self.espera = Fila() if modo_espera == "FIFO" else MinHeap(politica)


class Central:
    def __init__(self, modo_espera="FIFO", politica="POLITICA", m_historico=5):
        if modo_espera not in ("FIFO", "HEAP"):
            raise ValueError("modo_espera deve ser FIFO ou HEAP")
        if politica not in POLITICAS:
            raise ValueError("política inválida")
        self.modo_espera = modo_espera
        self.politica = politica
        self._regs = Fila()
        self._malha = Fila()
        self.historico = ArvoreB(m_historico)
        self.pilha = Pilha()
        self.eventos = Fila()

    # ================= recursos (RF02) =================
    def _buscar_reg(self, codigo):
        for reg in self._regs.percorrer():
            if reg.recurso.codigo == codigo:
                return reg
        return None

    def _reg(self, codigo):
        reg = self._buscar_reg(codigo)
        if reg is None:
            raise ValueError(f"recurso inexistente: {codigo}")
        return reg

    def codigos(self):
        return [reg.recurso.codigo for reg in self._regs.percorrer()]

    def recursos(self):
        return [reg.recurso for reg in self._regs.percorrer()]

    def cadastrar_recurso(self, codigo, tipo, capacidade, local):
        if not codigo or not isinstance(codigo, str):
            raise ValueError("código vazio ou inválido")
        if tipo not in TIPOS_RECURSO:
            raise ValueError(f"tipo inválido: {tipo}")
        if not _inteiro(capacidade) or capacidade <= 0:
            raise ValueError("capacidade deve ser inteiro maior que zero")
        if self._buscar_reg(codigo) is not None:
            raise ValueError(f"código repetido: {codigo}")
        reg = _Registro(Recurso(codigo, tipo, capacidade, local), self.modo_espera, self.politica)
        self._regs.enfileirar(reg)
        self.pilha.empilhar((f"cadastro de {codigo}", lambda: self._remover_registro(codigo)))
        return reg.recurso

    def editar_recurso(self, codigo, capacidade=None, local=None):
        reg = self._reg(codigo)
        antigo = (reg.recurso.capacidade, reg.recurso.local)
        if capacidade is not None:
            if not _inteiro(capacidade) or capacidade <= 0:
                raise ValueError("capacidade deve ser inteiro maior que zero")
            for r in reg.bst.percurso("em-ordem"):
                if r.numero_pessoas > capacidade:
                    raise ValueError("nova capacidade menor que reserva já confirmada")
            reg.recurso.capacidade = capacidade
        if local is not None:
            reg.recurso.local = local

        def desfazer():
            reg.recurso.capacidade, reg.recurso.local = antigo
        self.pilha.empilhar((f"edição de {codigo}", desfazer))
        return reg.recurso

    def remover_recurso(self, codigo):
        reg = self._reg(codigo)
        if len(reg.bst) > 0 or len(reg.espera) > 0:
            raise ValueError("recurso tem reservas ou fila de espera")
        self._remover_registro(codigo)
        self.pilha.empilhar((f"remoção de {codigo}", lambda: self._regs.enfileirar(reg)))

    def _remover_registro(self, codigo):
        nova = Fila()
        for reg in self._regs.percorrer():
            if reg.recurso.codigo != codigo:
                nova.enfileirar(reg)
        self._regs = nova

    # ================= pedidos (RF03) =================
    def registrar_pedido(self, id_, instante_pedido, recurso, inicio, fim,
                         solicitante_tipo, numero_pessoas,
                         desfecho_observado="", prioridade=None, local=None):
        if not _inteiro(id_) or id_ <= 0:
            raise ValueError("id deve ser inteiro positivo")
        if not _inteiro(instante_pedido) or instante_pedido < 0:
            raise ValueError("instante negativo ou inválido")
        if not _inteiro(inicio) or not _inteiro(fim):
            raise ValueError("início e fim devem ser inteiros em minutos")
        if fim <= inicio:
            raise ValueError("fim deve ser posterior ao início")
        if prioridade_de(solicitante_tipo) is None:
            raise ValueError(f"classe de solicitante inválida: {solicitante_tipo}")
        if prioridade is not None:
            if not _inteiro(prioridade) or prioridade not in (1, 2, 3, 4):
                raise ValueError("prioridade fora da escala 1..4")
            if prioridade != prioridade_de(solicitante_tipo):
                raise ValueError("prioridade não corresponde à classe do solicitante")
        reg = self._buscar_reg(recurso)
        if reg is None:
            raise ValueError(f"recurso inexistente: {recurso}")
        if not _inteiro(numero_pessoas) or numero_pessoas <= 0:
            raise ValueError("número de pessoas deve ser inteiro positivo")
        if numero_pessoas > reg.recurso.capacidade:
            raise ValueError("número de pessoas acima da capacidade do recurso")
        if self.historico.buscar(id_) is not None:
            raise ValueError(f"id já registrado: {id_}")

        r = Reserva(id_, instante_pedido, recurso, reg.recurso.local if local is None else local,
                    inicio, fim, solicitante_tipo, numero_pessoas, desfecho_observado)
        self.historico.inserir(id_, r)
        return self._decidir(reg, r)

    def _decidir(self, reg, r):
        conflitos = reg.bst.faixa(r.inicio, r.fim)
        if not conflitos:
            r.decisao = "confirmada"
            self._confirmar(reg, r)
            self.pilha.empilhar((f"pedido {r.id} confirmado",
                                 lambda: self._desfazer_confirmacao(reg, r)))
            return "confirmada"

        if self.politica == "POLITICA" and r.prioridade == 1 and self._so_deslocaveis(conflitos):
            for c in conflitos:
                self._remover_agendas(reg, c)
                c.estado = "deslocada"
                c.decisao = "deslocada"
                self._enfileirar(reg, c)
                self.eventos.enfileirar(("deslocamento", c.id, r.id))
            r.decisao = "confirmada"
            self._confirmar(reg, r)
            deslocadas = conflitos
            self.pilha.empilhar((f"pedido {r.id} deslocou {len(deslocadas)}",
                                 lambda: self._desfazer_deslocamento(reg, r, deslocadas)))
            return f"confirmada (deslocou {len(deslocadas)})"

        r.decisao = "em_espera"
        r.estado = "em_espera"
        self._enfileirar(reg, r)
        self.pilha.empilhar((f"pedido {r.id} em espera",
                             lambda: self._desfazer_espera(reg, r)))
        return "em_espera"

    @staticmethod
    def _so_deslocaveis(conflitos):
        for c in conflitos:
            if c.prioridade < 3:
                return False
        return True

    # ----- operações elementares sobre agendas e espera -----
    def _confirmar(self, reg, r):
        r.estado = "confirmada"
        reg.bst.inserir(r)
        reg.avl.inserir(r)

    def _remover_agendas(self, reg, r):
        reg.bst.remover(r)
        reg.avl.remover(r)

    def _enfileirar(self, reg, r):
        if self.modo_espera == "FIFO":
            reg.espera.enfileirar(r)
        else:
            reg.espera.inserir(r)

    def _primeiro_espera(self, reg):
        if self.modo_espera == "FIFO":
            return reg.espera.frente()
        return reg.espera.minimo()

    def _itens_espera(self, reg):
        """Lista da espera na ordem de atendimento, sem alterar a estrutura."""
        if self.modo_espera == "FIFO":
            return list(reg.espera.percorrer())
        tirados = []
        while len(reg.espera) > 0:
            tirados.append(reg.espera.extrair_min())
        for x in tirados:
            reg.espera.inserir(x)
        return tirados

    def _remover_espera(self, reg, r):
        if self.modo_espera == "FIFO":
            nova = Fila()
            while len(reg.espera) > 0:
                x = reg.espera.desenfileirar()
                if x is not r:
                    nova.enfileirar(x)
            reg.espera = nova
        else:
            guardados = []
            while len(reg.espera) > 0:
                x = reg.espera.extrair_min()
                if x is not r:
                    guardados.append(x)
            for x in guardados:
                reg.espera.inserir(x)

    # ----- desfazer (RF07) -----
    def _desfazer_confirmacao(self, reg, r):
        self._remover_agendas(reg, r)
        r.estado = "desfeita"

    def _desfazer_espera(self, reg, r):
        self._remover_espera(reg, r)
        r.estado = "desfeita"

    def _desfazer_deslocamento(self, reg, r, deslocadas):
        self._remover_agendas(reg, r)
        r.estado = "desfeita"
        for c in deslocadas:
            self._remover_espera(reg, c)
            self._confirmar(reg, c)

    def _desfazer_atendimento(self, reg, r):
        self._remover_agendas(reg, r)
        self._enfileirar(reg, r)
        r.estado = "em_espera"

    def desfazer(self):
        """Desfaz a última operação (RF07). Retorna a descrição ou None."""
        if self.pilha.vazia():
            return None
        descricao, acao = self.pilha.desempilhar()
        acao()
        return descricao

    # ================= consultas =================
    def disponibilidade(self, codigo, inicio, fim):
        """RF05. Retorna (livre, conflitos)."""
        reg = self._reg(codigo)
        conflitos = reg.bst.faixa(inicio, fim)
        return len(conflitos) == 0, conflitos

    def consultar_agenda(self, codigo, inicio, fim, metodo="AVL"):
        """RF04. metodo: BST, AVL ou VARREDURA. Os contadores ficam em
        self.cont_consulta, zerados a cada chamada."""
        reg = self._reg(codigo)
        arv = reg.avl if metodo == "AVL" else reg.bst
        arv.cont.zerar()
        if metodo == "VARREDURA":
            achados = arv.varredura(inicio, fim)
        elif metodo in ("BST", "AVL"):
            achados = arv.faixa(inicio, fim)
        else:
            raise ValueError("método deve ser BST, AVL ou VARREDURA")
        self.cont_consulta = arv.cont
        return achados

    def listar_espera(self, codigo):
        return self._itens_espera(self._reg(codigo))

    def atender_proximo(self, codigo):
        """RF06: tenta confirmar o primeiro da fila (FIFO) ou o mínimo (heap).
        Se o horário ainda estiver ocupado, o pedido continua na espera."""
        reg = self._reg(codigo)
        if len(reg.espera) == 0:
            return None
        candidato = self._primeiro_espera(reg)
        if len(reg.bst.faixa(candidato.inicio, candidato.fim)) > 0:
            return None
        self._remover_espera(reg, candidato)
        self._confirmar(reg, candidato)
        self.pilha.empilhar((f"atendimento de {candidato.id}",
                             lambda: self._desfazer_atendimento(reg, candidato)))
        return candidato

    def historico_buscar(self, id_):
        """RF08: busca no histórico por id. Retorna a reserva ou None."""
        return self.historico.buscar(id_)

    def confirmadas(self, codigo):
        return self._reg(codigo).bst.percurso("em-ordem")

    def todas_reservas(self):
        """Todos os pedidos aceitos, em ordem de id (histórico completo)."""
        return self.historico.valores()

    # ================= malha de caminhada =================
    def adicionar_trecho(self, origem, destino, minutos):
        if not _inteiro(minutos) or minutos <= 0:
            raise ValueError("tempo do trecho deve ser inteiro positivo, em minutos")
        self._malha.enfileirar(Trecho(origem, destino, minutos))

    def tempo_trecho(self, origem, destino):
        if origem == destino:
            return 0
        for t in self._malha.percorrer():
            if (t.origem == origem and t.destino == destino) or \
               (t.origem == destino and t.destino == origem):
                return t.minutos
        return None

    def malha_lista(self):
        return list(self._malha.percorrer())

    def gargalos(self):
        """RF/A4: para cada par de reservas consecutivas da MESMA classe de
        solicitante em locais diferentes, compara a folga (início da segunda
        menos fim da primeira) com o tempo de caminhada cadastrado.
        Premissa: a classe de solicitante representa um grupo que se desloca
        junto (ex.: uma turma). Retorna lista de (a, b, folga, necessario)."""
        todas = []
        for reg in self._regs.percorrer():
            for r in reg.bst.percurso("em-ordem"):
                todas.append(r)
        ordenadas, self.cont_gargalos = heapsort(todas, "INICIO")
        ultimo = [None, None, None, None, None]
        achados = []
        for r in ordenadas:
            anterior = ultimo[r.prioridade]
            if anterior is not None and anterior.local != r.local:
                folga = r.inicio - anterior.fim
                necessario = self.tempo_trecho(anterior.local, r.local)
                achados.append((anterior, r, folga, necessario))
            ultimo[r.prioridade] = r
        return achados

    # ================= E/S =================
    def carregar_inventario(self, caminho):
        """Lê inventario.json (lista de objetos). Retorna lista de erros."""
        erros = []
        with open(caminho, encoding="utf-8") as f:
            dados = json.load(f)
        for item in dados:
            try:
                self.cadastrar_recurso(item["codigo"], item["tipo"],
                                       int(item["capacidade"]), item["local"])
            except (ValueError, KeyError) as e:
                erros.append((item.get("codigo", "?"), str(e)))
        return erros

    def salvar_inventario(self, caminho):
        dados = []
        for rec in self.recursos():
            dados.append({"codigo": rec.codigo, "tipo": rec.tipo,
                          "capacidade": rec.capacidade, "local": rec.local})
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)

    def importar_ficha(self, caminho):
        """RF01: ficha de campo com campos separados por ';' (cabeçalho:
        codigo;tipo;capacidade;local). Retorna lista de erros."""
        erros = []
        with open(caminho, encoding="utf-8", newline="") as f:
            for linha in csv.DictReader(f, delimiter=";"):
                try:
                    self.cadastrar_recurso(linha["codigo"], linha["tipo"],
                                           int(linha["capacidade"]), linha["local"])
                except (ValueError, KeyError) as e:
                    erros.append((linha.get("codigo", "?"), str(e)))
        return erros

    def carregar_trechos(self, caminho):
        with open(caminho, encoding="utf-8", newline="") as f:
            for linha in csv.DictReader(f):
                self.adicionar_trecho(linha["origem"], linha["destino"], int(linha["minutos"]))

    def importar_pedidos(self, caminho):
        """Lê pedidos.csv. Retorna lista de (id, erro) para os pedidos recusados."""
        recusados = []
        with open(caminho, encoding="utf-8", newline="") as f:
            for linha in csv.DictReader(f):
                try:
                    self.registrar_pedido(
                        int(linha["id"]), int(linha["instante_pedido"]),
                        linha["recurso"], int(linha["inicio"]), int(linha["fim"]),
                        linha["solicitante_tipo"], int(linha["numero_pessoas"]),
                        linha.get("desfecho", ""))
                except ValueError as e:
                    recusados.append((linha.get("id", "?"), str(e)))
        return recusados


# ============================================================
# Base SIMULADA para testes do programa. NÃO é observação de campo.
# Os dados gerados servem para exercitar o código. Para o relatório
# final, o grupo deve substituir por dados observados e declará-los.
# ============================================================
_RECURSOS_SIM = [
    ("SAL-01", "sala", 40, "LOC-A"),
    ("SAL-02", "sala", 30, "LOC-A"),
    ("SAL-03", "sala", 60, "LOC-B"),
    ("SAL-04", "sala", 25, "LOC-B"),
    ("AUD-01", "auditorio", 200, "LOC-D"),
    ("LAB-01", "laboratorio", 24, "LOC-C"),
    ("LAB-02", "laboratorio", 20, "LOC-C"),
    ("EQP-01", "equipamento", 1, "LOC-E"),
    ("EQP-02", "equipamento", 4, "LOC-E"),
    ("SAL-05", "sala", 50, "LOC-E"),
]
_TRECHOS_SIM = [
    ("LOC-A", "LOC-B", 6), ("LOC-A", "LOC-C", 9), ("LOC-B", "LOC-C", 5),
    ("LOC-B", "LOC-D", 8), ("LOC-A", "LOC-D", 12), ("LOC-C", "LOC-E", 7),
    ("LOC-D", "LOC-E", 10), ("LOC-A", "LOC-E", 15), ("LOC-B", "LOC-E", 11),
    ("LOC-C", "LOC-D", 6),
]
_CLASSES_SIM = ["aula regular", "evento institucional", "projeto ou extensão", "uso livre"]


def gerar_base_simulada(pasta, n_pedidos=65, seed=20261111):
    """Gera inventario.json, pedidos.csv e trechos.csv SIMULADOS em `pasta`.
    Quatro janelas de observação (J1 a J4), com pedidos concentrados em um
    horário no dia 4 para forçar conflitos."""
    rng = random.Random(seed)
    with open(f"{pasta}/inventario.json", "w", encoding="utf-8") as f:
        json.dump([{"codigo": c, "tipo": t, "capacidade": k, "local": l}
                   for (c, t, k, l) in _RECURSOS_SIM], f, ensure_ascii=False, indent=2)
    with open(f"{pasta}/trechos.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["origem", "destino", "minutos"])
        for o, d, m in _TRECHOS_SIM:
            w.writerow([o, d, m])
    with open(f"{pasta}/pedidos.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "instante_pedido", "recurso", "inicio", "fim",
                    "solicitante_tipo", "numero_pessoas", "desfecho"])
        # Pedidos concentrados (n % 5 == 0) disputam SAL-03 no mesmo horário.
        # A ordem de chegada das classes foi escolhida para haver deslocamentos
        # (aula regular chegando depois de uso livre/projeto já confirmados).
        classes_quentes = [4, 3, 4, 3, 4, 3, 1, 4, 3, 1, 2, 4, 3]
        for n in range(1, n_pedidos + 1):
            janela = (n - 1) % 4
            if n % 5 == 0:
                h = n // 5 - 1
                cod, cap = "SAL-03", 60
                inicio = 4 * 1440 + 600
                fim = inicio + 60
                instante = (h // 4) * 1440 + 540 + (h % 4) * 10
                tipo = _CLASSES_SIM[classes_quentes[h] - 1]
            else:
                instante = janela * 1440 + 540 + rng.randint(0, 59)
                cod, _, cap, _ = _RECURSOS_SIM[rng.randint(0, 9)]
                inicio = (janela + rng.randint(1, 2)) * 1440 + rng.randint(8, 18) * 60 + rng.choice((0, 30))
                fim = inicio + rng.choice((60, 90, 120))
                r = rng.random()
                if r < 0.35:
                    tipo = _CLASSES_SIM[0]
                elif r < 0.50:
                    tipo = _CLASSES_SIM[1]
                elif r < 0.70:
                    tipo = _CLASSES_SIM[2]
                else:
                    tipo = _CLASSES_SIM[3]
            pessoas = rng.randint(1, min(cap, 40))
            w.writerow([n, instante, cod, inicio, fim, tipo, pessoas, "simulado"])


def _testes():
    """Testes de regras: validações, política de prioridade, deslocamento,
    lista de espera e desfazer. Retorna True ou levanta AssertionError."""
    c = Central(modo_espera="FIFO")
    c.cadastrar_recurso("SAL-X", "sala", 30, "LOC-A")
    try:
        c.cadastrar_recurso("SAL-X", "sala", 30, "LOC-A")
        raise AssertionError("código repetido deveria falhar")
    except ValueError:
        pass
    for args in [(2, 0, "SAL-X", 100, 90, "uso livre", 5),     # fim <= início
                 (3, 0, "SAL-X", 100, 160, "uso livre", 99),   # acima da capacidade
                 (4, -5, "SAL-X", 100, 160, "uso livre", 5),   # instante negativo
                 (5, 0, "SAL-X", 100, 160, "uso livre", 5, "", 9)]:  # prioridade fora da escala
        try:
            c.registrar_pedido(*args)
            raise AssertionError(f"deveria recusar {args}")
        except ValueError:
            pass

    assert c.registrar_pedido(10, 0, "SAL-X", 600, 660, "uso livre", 10) == "confirmada"
    assert c.registrar_pedido(11, 1, "SAL-X", 600, 660, "projeto ou extensão", 10) == "em_espera"
    assert c.registrar_pedido(12, 2, "SAL-X", 600, 660, "aula regular", 10) == "confirmada (deslocou 1)"
    assert c.historico_buscar(10).estado == "deslocada"
    assert c.historico_buscar(12).estado == "confirmada"
    assert c.desfazer() == "pedido 12 deslocou 1"
    assert c.historico_buscar(10).estado == "confirmada"
    assert c.historico_buscar(12).estado == "desfeita"
    assert c.desfazer() == "pedido 11 em espera"
    assert c.desfazer() == "pedido 10 confirmado"
    assert c.desfazer() == "cadastro de SAL-X"
    assert c.codigos() == []

    c = Central(modo_espera="HEAP")
    c.cadastrar_recurso("AUD-X", "auditorio", 100, "LOC-D")
    c.registrar_pedido(20, 0, "AUD-X", 600, 660, "uso livre", 50)
    c.registrar_pedido(21, 1, "AUD-X", 600, 660, "uso livre", 80)
    c.registrar_pedido(22, 2, "AUD-X", 600, 660, "evento institucional", 10)
    assert c.registrar_pedido(23, 3, "AUD-X", 600, 660, "aula regular", 60).startswith("confirmada")
    fila = c.listar_espera("AUD-X")
    assert [x.id for x in fila] == [22, 20, 21], [x.id for x in fila]
    assert c.atender_proximo("AUD-X") is None
    return True


if __name__ == "__main__":
    _testes()
    print("cadastro.py: testes de regras passaram.")
