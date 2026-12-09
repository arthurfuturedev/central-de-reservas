"""
Central de Reservas — Grupo 9
relatorio.py: experimentos A1 a A5 sobre a base carregada. Grava relatorio.txt.
Todo número citado no relatório sai da execução deste módulo (RNF04).

Uso:  python relatorio.py <pasta_dos_dados> <arquivo_saida> <simulada|observada>
"""
import sys

from arvore import ArvoreAgenda
from arvoreb import ArvoreB
from heap import MinHeap, heapsort
from cadastro import Central
from tads import Fila

sys.setrecursionlimit(20000)

NOME_CLASSE = (None, "aula regular", "evento institucional", "projeto ou extensão", "uso livre")

# 20 consultas de faixa de 60 min: 5 dias x 4 horários (8h, 10h, 12h, 14h)
CONSULTAS = [(d * 1440 + h * 60, d * 1440 + h * 60 + 60)
             for d in range(1, 6) for h in (8, 10, 12, 14)]


def media(xs):
    return sum(xs) / len(xs) if xs else 0.0


def carregar(pasta, politica="POLITICA", modo_espera="FIFO", m=5):
    c = Central(modo_espera=modo_espera, politica=politica, m_historico=m)
    erros_inv = c.carregar_inventario(f"{pasta}/inventario.json")
    c.carregar_trechos(f"{pasta}/trechos.csv")
    recusados = c.importar_pedidos(f"{pasta}/pedidos.csv")
    return c, erros_inv, recusados


# ------------------------------------------------------------------ A1
def a1(res):
    linhas = []
    for modo in ("BST", "AVL"):
        arv = ArvoreAgenda(modo)
        arv.cont.zerar()
        for r in res:
            arv.inserir(r)
        comp_ins = arv.cont.comparacoes
        rot = arv.cont.rotacoes
        vis, comps = [], []
        for ini, fim in CONSULTAS:
            arv.cont.zerar()
            arv.faixa(ini, fim)
            vis.append(arv.cont.nos_visitados)
            comps.append(arv.cont.comparacoes)
        linhas.append((modo, arv.altura(), rot, comp_ins, media(comps), media(vis), arv.coerente()))
    return linhas


# ------------------------------------------------------------------ A2
def a2(res):
    bst = ArvoreAgenda("BST")
    avl = ArvoreAgenda("AVL")
    for r in res:
        bst.inserir(r)
        avl.inserir(r)
    metodos = [("Varredura", bst, True), ("BST (faixa)", bst, False), ("AVL (faixa)", avl, False)]
    tabela_faixa = []
    contagens_referencia = None
    for nome, arv, varre in metodos:
        vis, comps, cont_ach = [], [], []
        for ini, fim in CONSULTAS:
            arv.cont.zerar()
            achados = arv.varredura(ini, fim) if varre else arv.faixa(ini, fim)
            vis.append(arv.cont.nos_visitados)
            comps.append(arv.cont.comparacoes)
            cont_ach.append(len(achados))
        if contagens_referencia is None:
            contagens_referencia = cont_ach
        assert cont_ach == contagens_referencia, "métodos de faixa divergem"
        tabela_faixa.append((nome, media(comps), media(vis)))
    tabela_b = []
    for m in (3, 5, 10):
        arvb = ArvoreB(m)
        arvb.cont.zerar()
        for r in res:
            arvb.inserir(r.id, r)
        divisoes = arvb.cont.divisoes
        altura = arvb.altura()
        vis = []
        for r in res:
            arvb.cont.zerar()
            arvb.buscar(r.id)
            vis.append(arvb.cont.nos_visitados)
        tabela_b.append((m, divisoes, altura, media(vis), arvb.coerente()))
    return tabela_faixa, tabela_b, contagens_referencia


# ------------------------------------------------------------------ A3
def _simular_espera(esperas, liberacoes, politica_heap):
    """Modelo: a fila é alimentada pelas chegadas (instante_pedido) e
    esvaziada uma vez por liberação (fim de cada reserva confirmada final
    do recurso). Em cada liberação sai um pedido já chegado: FIFO usa o
    primeiro da fila; HEAP usa o mínimo pela política. Espera = t_liberação
    - instante_pedido."""
    chegadas, _ = heapsort(esperas, "CHEGADA")
    libs, _ = heapsort(liberacoes, "FIM")
    fifo = politica_heap == "FIFO"
    estrutura = Fila() if fifo else MinHeap(politica_heap)
    i = 0
    j = 0
    saida = []
    while i < len(chegadas) or j < len(libs):
        if j >= len(libs) or (i < len(chegadas) and chegadas[i].instante_pedido <= libs[j].fim):
            x = chegadas[i]
            i += 1
            if fifo:
                estrutura.enfileirar(x)
            else:
                estrutura.inserir(x)
        else:
            t = libs[j].fim
            j += 1
            if len(estrutura) > 0:
                x = estrutura.desenfileirar() if fifo else estrutura.extrair_min()
                saida.append((x, t - x.instante_pedido))
    return saida, len(estrutura)


def _esperas_e_liberacoes(c):
    esperas = []
    liberacoes = []
    for codigo in c.codigos():
        for r in c.todas_reservas():
            if r.recurso == codigo and r.decisao in ("em_espera", "deslocada"):
                esperas.append(r)
        for r in c.confirmadas(codigo):
            liberacoes.append(r)
    return esperas, liberacoes


def a3(c):
    esperas, liberacoes = _esperas_e_liberacoes(c)
    resultado = []
    for nome, modo in (("FIFO", "FIFO"), ("HEAP", "POLITICA")):
        saida, restantes = _simular_espera(esperas, liberacoes, modo)
        por_classe = [None, [], [], [], []]
        for x, espera in saida:
            por_classe[x.prioridade].append(espera)
        resultado.append((por_classe, len(saida), restantes))
    return resultado, len(esperas)


# ------------------------------------------------------------------ A4
def a4(c):
    achados = c.gargalos()
    total = len(achados)
    sem_medicao = 0
    violacoes = []
    for a, b, folga, necessario in achados:
        if necessario is None:
            sem_medicao += 1
            continue
        if folga < necessario:
            violacoes.append((a, b, folga, necessario))
    # agrega por trecho (par de locais) sem dicionário: lista de [chave, n]
    agregado = []
    for a, b, folga, necessario in violacoes:
        par = (a.local, b.local) if a.local <= b.local else (b.local, a.local)
        achou = False
        for item in agregado:
            if item[0] == par:
                item[1] += 1
                item[2] += necessario - folga
                achou = True
                break
        if not achou:
            agregado.append([par, 1, necessario - folga])
    return total, sem_medicao, len(violacoes), violacoes, agregado


# ------------------------------------------------------------------ A5
def a5(pasta):
    linhas = []
    for politica in ("POLITICA", "CHEGADA", "PESSOAS"):
        c, _, _ = carregar(pasta, politica=politica, modo_espera="HEAP")
        todas = c.todas_reservas()
        confirmados = [r for r in todas if r.estado == "confirmada"]
        pessoas = 0
        for r in confirmados:
            pessoas += r.numero_pessoas
        esperas, liberacoes = _esperas_e_liberacoes(c)
        saida, restantes = _simular_espera(esperas, liberacoes, politica)
        por_classe = [None, [], [], [], []]
        for x, espera in saida:
            por_classe[x.prioridade].append(espera)
        medias = [media(por_classe[k]) for k in (1, 2, 3, 4)]
        linhas.append((politica, len(confirmados), pessoas, len(c.eventos), medias))
    return linhas


# ------------------------------------------------------------------ relatório
def gerar(pasta, saida, origem):
    c, erros_inv, recusados = carregar(pasta)
    todas = c.todas_reservas()
    aceitos = len(todas)
    por_classe_pedidos = [0, 0, 0, 0, 0]
    for r in todas:
        por_classe_pedidos[r.prioridade] += 1
    confirmados = [r for r in todas if r.estado == "confirmada"]
    espera_final = [r for r in todas if r.estado == "em_espera"]
    deslocados = len(c.eventos)

    L = []
    L.append("Central de Reservas · Grupo 9 · Relatório de experimentos")
    L.append("Estrutura de Dados II (G00253.1) · UNASP EC · Prof. Eduardo Mendes Oliveira")
    L.append("")
    if origem == "simulada":
        L.append("ORIGEM DA BASE: SIMULADA. Estes números exercitam o programa e NÃO")
        L.append("são observação de campo. Devem ser substituídos pela base observada")
        L.append("do setor antes da entrega, e este cabeçalho deve ser atualizado.")
    else:
        L.append("ORIGEM DA BASE: observação direta no setor (ver caderno de bordo).")
    L.append("")
    L.append("BASE CARREGADA")
    L.append(f"  recursos: {len(c.codigos())}")
    L.append(f"  pedidos lidos do CSV: {aceitos + len(recusados)}")
    L.append(f"  pedidos aceitos: {aceitos}   recusados na validação: {len(recusados)}")
    for k in (1, 2, 3, 4):
        L.append(f"    classe {k} ({NOME_CLASSE[k]}): {por_classe_pedidos[k]}")
    L.append(f"  confirmados ao final: {len(confirmados)}   em espera ao final: {len(espera_final)}")
    L.append(f"  deslocamentos (aula regular sobre classes 3 e 4): {deslocados}")
    L.append(f"  trechos da malha: {len(c.malha_lista())}")
    L.append("")

    # A1
    L.append("A1 · BST vs. AVL (base completa, inserção na ordem de chegada)")
    L.append("  modo  altura  rotações  comparações_inserção  comparações_consulta_média  nós_visitados_média  coerente")
    for modo, alt, rot, cins, cmed, vmed, ok in a1(todas):
        L.append(f"  {modo:<5} {alt:>6}  {rot:>9}  {cins:>20}  {cmed:>26.2f}  {vmed:>19.2f}  {str(ok)}")
    L.append("")

    # A2
    tabela_faixa, tabela_b, n_ach = a2(todas)
    L.append("A2 · Consulta por faixa de horário (20 consultas de 60 min)")
    L.append(f"  resultados por consulta, média: {media(n_ach):.2f} reservas")
    L.append("  método          comparações_média  nós_visitados_média")
    for nome, cmed, vmed in tabela_faixa:
        L.append(f"  {nome:<15} {cmed:>17.2f}  {vmed:>19.2f}")
    L.append("")
    L.append("A2 · Ordem m da Árvore B (histórico por id)")
    L.append("  m   divisões  altura  nós_visitados_busca_média  coerente")
    for m, div, alt, vmed, ok in tabela_b:
        L.append(f"  {m:<3} {div:>9}  {alt:>6}  {vmed:>25.2f}  {str(ok)}")
    L.append("  Nota: divisões incluem o trabalho da verificação de id repetido na inserção.")
    L.append("")

    # A3
    resultado, n_esperas = a3(c)
    L.append(f"A3 · Lista de espera: FIFO vs. Heap de prioridade ({n_esperas} pedidos que entraram em espera)")
    L.append("  Espera média (minutos) por classe; modelo de liberação descrito no código.")
    L.append("  classe                  FIFO   n_FIFO   HEAP   n_HEAP")
    for k in (1, 2, 3, 4):
        pf = resultado[0][0][k]
        ph = resultado[1][0][k]
        L.append(f"  {NOME_CLASSE[k]:<22} {media(pf):>6.2f}  {len(pf):>6}  {media(ph):>6.2f}  {len(ph):>6}")
    L.append(f"  atendidos: FIFO {resultado[0][1]}, HEAP {resultado[1][1]}; "
             f"sem atendimento na janela: FIFO {resultado[0][2]}, HEAP {resultado[1][2]}")
    L.append("")

    # A4
    total, sem_med, n_viol, violacoes, agregado = a4(c)
    L.append("A4 · Gargalos de deslocamento (pares consecutivos da mesma classe em locais diferentes)")
    L.append(f"  pares analisados: {total}   sem medição de trecho: {sem_med}   insuficientes: {n_viol}")
    if agregado:
        L.append("  trecho          ocorrências  déficit_total_min")
        for par, n, deficit in agregado:
            L.append(f"  {par[0]} x {par[1]:<8} {n:>10}  {deficit:>17}")
    else:
        L.append("  nenhum par com tempo insuficiente.")
    L.append("")

    # A5
    L.append("A5 · Sensibilidade da política de prioridade")
    L.append("  política    confirmados  pessoas_atendidas  deslocamentos  espera_média_classe_1..4 (min)")
    for politica, nconf, pes, desl, medias in a5(pasta):
        med_txt = "  ".join(f"{m:.2f}" for m in medias)
        L.append(f"  {politica:<10} {nconf:>11}  {pes:>17}  {desl:>13}  {med_txt}")
    L.append("")

    if recusados:
        L.append("PEDIDOS RECUSADOS NA VALIDAÇÃO (id: motivo)")
        for id_, motivo in recusados:
            L.append(f"  {id_}: {motivo}")
        L.append("")
    if erros_inv:
        L.append("RECURSOS RECUSADOS NO CARREGAMENTO")
        for cod, motivo in erros_inv:
            L.append(f"  {cod}: {motivo}")
        L.append("")

    with open(saida, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    return saida


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("uso: python relatorio.py <pasta_dos_dados> <arquivo_saida> <simulada|observada>")
        sys.exit(1)
    print("relatório gravado em", gerar(sys.argv[1], sys.argv[2], sys.argv[3]))
