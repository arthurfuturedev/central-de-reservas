"""
Central de Reservas — Grupo 9 (Estrutura de Dados II, UNASP EC)
main.py: menu numerado no terminal. Execução: python main.py
"""
import sys

import tads
import arvore
import arvoreb
import heap
from cadastro import Central, NOMES_CLASSE, TIPOS_RECURSO
from relatorio import gerar as gerar_relatorio

sys.setrecursionlimit(20000)

central = None


def _pergunta(texto, padrao=None):
    sufixo = f" [{padrao}]" if padrao is not None else ""
    resposta = input(f"{texto}{sufixo}: ").strip()
    if resposta == "" and padrao is not None:
        return str(padrao)
    return resposta


def _inteiro(texto, padrao=None):
    return int(_pergunta(texto, padrao))


def _mostrar_contadores(cont, titulo="contadores"):
    print(f"  {titulo}: {cont}")


def _mostrar_reserva(r):
    print(f"  id={r.id} recurso={r.recurso} classe={r.prioridade} "
          f"inicio={r.inicio} fim={r.fim} pessoas={r.numero_pessoas} estado={r.estado}")


# ------------------------------------------------------------------ opções
def opcao_carregar():
    pasta = _pergunta("Pasta com inventario.json, trechos.csv e pedidos.csv", "dados")
    erros = central.carregar_inventario(f"{pasta}/inventario.json")
    central.carregar_trechos(f"{pasta}/trechos.csv")
    recusados = central.importar_pedidos(f"{pasta}/pedidos.csv")
    print(f"  recursos com erro: {len(erros)}   pedidos recusados: {len(recusados)}")
    for id_, motivo in recusados[:10]:
        print(f"    {id_}: {motivo}")


def opcao_ficha():
    caminho = _pergunta("Arquivo da ficha de campo (campos separados por ;)")
    erros = central.importar_ficha(caminho)
    print(f"  erros: {len(erros)}")
    for cod, motivo in erros:
        print(f"    {cod}: {motivo}")


def opcao_cadastrar():
    codigo = _pergunta("Código do recurso")
    tipo = _pergunta(f"Tipo {TIPOS_RECURSO}")
    capacidade = _inteiro("Capacidade contada")
    local = _pergunta("Local")
    central.cadastrar_recurso(codigo, tipo, capacidade, local)
    print("  recurso cadastrado.")


def opcao_editar():
    codigo = _pergunta("Código do recurso")
    cap = _pergunta("Nova capacidade (vazio = manter)", "")
    local = _pergunta("Novo local (vazio = manter)", "")
    central.editar_recurso(codigo,
                           capacidade=int(cap) if cap else None,
                           local=local if local else None)
    print("  recurso editado.")


def opcao_remover():
    codigo = _pergunta("Código do recurso")
    central.remover_recurso(codigo)
    print("  recurso removido.")


def opcao_pedido():
    print(f"  classes: 1 {NOMES_CLASSE[0]}, 2 {NOMES_CLASSE[1]}, 3 {NOMES_CLASSE[2]}, 4 {NOMES_CLASSE[3]}")
    id_ = _inteiro("Id do pedido")
    instante = _inteiro("Instante do pedido (min)")
    recurso = _pergunta("Recurso")
    inicio = _inteiro("Início (min)")
    fim = _inteiro("Fim (min)")
    tipo = _pergunta("Classe do solicitante (texto)")
    pessoas = _inteiro("Número de pessoas")
    resultado = central.registrar_pedido(id_, instante, recurso, inicio, fim, tipo, pessoas)
    print(f"  resultado: {resultado}")
    _mostrar_contadores(central.historico.cont, "contadores da Árvore B")


def opcao_agenda():
    recurso = _pergunta("Recurso")
    inicio = _inteiro("Início da faixa (min)")
    fim = _inteiro("Fim da faixa (min)")
    metodo = _pergunta("Método (BST, AVL ou VARREDURA)", "AVL").upper()
    achados = central.consultar_agenda(recurso, inicio, fim, metodo)
    print(f"  {len(achados)} reserva(s) na faixa:")
    for r in achados:
        _mostrar_reserva(r)
    _mostrar_contadores(central.cont_consulta, f"contadores ({metodo})")


def opcao_disponibilidade():
    recurso = _pergunta("Recurso")
    inicio = _inteiro("Início (min)")
    fim = _inteiro("Fim (min)")
    livre, conflitos = central.disponibilidade(recurso, inicio, fim)
    print("  LIVRE" if livre else f"  OCUPADO: {len(conflitos)} conflito(s)")
    for r in conflitos:
        _mostrar_reserva(r)


def opcao_espera():
    recurso = _pergunta("Recurso")
    print("  1) listar fila de espera  2) atender próximo")
    if _pergunta("Escolha", "1") == "2":
        atendido = central.atender_proximo(recurso)
        if atendido is None:
            print("  nenhum pedido pôde ser atendido agora.")
        else:
            print("  atendido:")
            _mostrar_reserva(atendido)
    else:
        for r in central.listar_espera(recurso):
            _mostrar_reserva(r)


def opcao_desfazer():
    desc = central.desfazer()
    print("  nada a desfazer." if desc is None else f"  desfeito: {desc}")


def opcao_historico():
    id_ = _inteiro("Id do pedido")
    r = central.historico_buscar(id_)
    if r is None:
        print("  não encontrado.")
    else:
        _mostrar_reserva(r)
    _mostrar_contadores(central.historico.cont, "contadores da Árvore B")


def opcao_gargalos():
    achados = central.gargalos()
    print(f"  pares analisados: {len(achados)}")
    for a, b, folga, necessario in achados:
        if necessario is None or folga < necessario:
            precisa = "sem medição" if necessario is None else f"precisa {necessario} min"
            print(f"  {a.id} ({a.local}) -> {b.id} ({b.local}): folga {folga} min, {precisa}")


def opcao_salvar():
    caminho = _pergunta("Arquivo JSON de saída", "dados/inventario.json")
    central.salvar_inventario(caminho)
    print("  inventário salvo.")


def opcao_relatorio():
    pasta = _pergunta("Pasta com a base usada", "dados")
    origem = _pergunta("Origem da base (simulada ou observada)", "simulada")
    saida = _pergunta("Arquivo de saída", "relatorio.txt")
    gerar_relatorio(pasta, saida, origem)
    print(f"  relatório gravado em {saida}")


def opcao_testes():
    """Executa os testes de invariantes e as rotinas de regras. Cada chamada
    de coerente() interrompe o programa se algum invariante falhar."""
    etapas = [
        ("tads (Fila e Pilha)", tads._testes),
        ("arvore (BST e AVL, coerente() após inserções e remoções)", arvore._testes),
        ("arvoreb (m = 3, 5, 10)", arvoreb._testes),
        ("heap (min-heap e heapsort)", heap._testes),
        ("cadastro (regras de validação, deslocamento, espera, desfazer)", _testes_cadastro),
    ]
    for nome, fn in etapas:
        try:
            fn()
            print(f"  OK   {nome}")
        except AssertionError as e:
            print(f"  FALHA {nome}: {e}")
            return
    print("  todos os testes passaram.")


def _testes_cadastro():
    from cadastro import _testes
    return _testes()


MENU = [
    ("Carregar base (inventario.json, trechos.csv, pedidos.csv)", opcao_carregar),
    ("Importar ficha de campo (;)", opcao_ficha),
    ("Cadastrar recurso", opcao_cadastrar),
    ("Editar recurso", opcao_editar),
    ("Remover recurso", opcao_remover),
    ("Registrar pedido de reserva", opcao_pedido),
    ("Consultar agenda por faixa de horário", opcao_agenda),
    ("Disponibilidade de um recurso", opcao_disponibilidade),
    ("Lista de espera (listar ou atender próximo)", opcao_espera),
    ("Desfazer última operação", opcao_desfazer),
    ("Histórico de pedidos por id (Árvore B)", opcao_historico),
    ("Gargalos de deslocamento", opcao_gargalos),
    ("Salvar inventário em JSON", opcao_salvar),
    ("Gerar relatorio.txt", opcao_relatorio),
    ("Rodar testes de invariantes (coerente())", opcao_testes),
]


def main():
    global central
    print("Central de Reservas · Grupo 9 · Estrutura de Dados II")
    espera = _pergunta("Lista de espera: 1) FIFO  2) Heap de prioridade", "1")
    escolha_politica = _pergunta("Política: 1) grupo  2) chegada pura  3) mais pessoas", "1")
    if escolha_politica == "2":
        politica = "CHEGADA"
    elif escolha_politica == "3":
        politica = "PESSOAS"
    else:
        politica = "POLITICA"
    central = Central(modo_espera="FIFO" if espera == "1" else "HEAP", politica=politica)
    while True:
        print("\n=== MENU ===")
        for i, (titulo, _) in enumerate(MENU, start=1):
            print(f"  {i:>2}) {titulo}")
        print("   0) Sair")
        escolha = _pergunta("Opção", "0")
        if escolha == "0":
            print("Até logo.")
            return
        try:
            idx = int(escolha)
            if idx < 1 or idx > len(MENU):
                print("  opção inválida.")
                continue
            MENU[idx - 1][1]()
        except (ValueError, KeyError, IndexError) as e:
            print(f"  erro: {e}")


if __name__ == "__main__":
    main()
