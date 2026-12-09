# Central de Reservas

[![testes](https://github.com/arthurfuturedev/central-de-reservas/actions/workflows/testes.yml/badge.svg)](https://github.com/arthurfuturedev/central-de-reservas/actions/workflows/testes.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Sem dependências](https://img.shields.io/badge/depend%C3%AAncias-nenhuma-success)

Sistema de reservas para um complexo esportivo universitário (ginásio, quadras, piscina, equipamentos), escrito em Python puro. **Todas as estruturas de dados foram implementadas do zero**, sem `heapq`, `bisect`, `collections.deque` nem listas e dicionários fazendo o papel da estrutura.

O sistema recebe pedidos de reserva, resolve conflitos de horário por uma política de prioridade, mantém lista de espera, permite desfazer operações e gera um relatório de experimentos que compara as estruturas com números medidos na execução.

> Projeto em grupo da disciplina Estrutura de Dados II (Engenharia de Computação, UNASP Engenheiro Coelho, 2026).

## Estruturas implementadas

| Estrutura | Arquivo | Para que serve no sistema |
|---|---|---|
| **BST e AVL** (com rotações simples e duplas) | `arvore.py` | Agenda de cada recurso, ordenada por horário. Consulta por faixa de horário sem varrer tudo. |
| **Árvore B** de ordem *m* (com divisão de nós) | `arvoreb.py` | Histórico de pedidos indexado por id. |
| **Min-heap** em array + **Heapsort** | `heap.py` | Lista de espera por prioridade e ordenação dos relatórios. |
| **Fila** (FIFO) e **Pilha** (LIFO) encadeadas | `tads.py` | Lista de espera por ordem de chegada e a função *Desfazer*. |

Cada estrutura tem um método `coerente()` que confere os invariantes (ordem da BST, fator de balanceamento da AVL, ocupação mínima dos nós da Árvore B, propriedade do heap, ponteiros da fila) e contadores de comparações, rotações, divisões, trocas e nós visitados.

## Regras de negócio

- **Prioridade:** aula regular > evento institucional > projeto ou extensão > uso livre. Empate decidido por ordem de chegada, depois por número de pessoas.
- **Deslocamento:** uma aula regular pode tirar do horário reservas de projeto ou uso livre, que voltam para a lista de espera.
- **Validação:** recurso inexistente, capacidade excedida e horário inválido são recusados com o motivo.
- **Desfazer:** qualquer operação (confirmar, enfileirar, deslocar, atender, editar) pode ser revertida pela pilha.
- **Gargalos:** com a malha de trechos entre os locais, o sistema aponta reservas seguidas que não dão tempo de deslocamento.

## Resultados (base simulada, 65 pedidos)

Trechos do [relatório completo](docs/relatorio-experimentos.txt), gerado por `relatorio.py`:

**BST × AVL**, com inserção na ordem de chegada:

| Árvore | Altura | Rotações | Comparações na inserção |
|---|---:|---:|---:|
| BST | 18 | 0 | 364 |
| AVL | 7 | 45 | 277 |

**Consulta por faixa de horário** (média de 20 consultas): varredura linear com 118 comparações contra cerca de 30 na árvore.

**Ordem da Árvore B:** com *m* = 3 a árvore fica com altura 5 e 51 divisões; com *m* = 10, altura 2 e 9 divisões.

**FIFO × heap de prioridade** na lista de espera: a espera média de uma aula regular cai de 650 para 50 minutos com o heap.

## Como rodar

Requer Python 3.10 ou superior. Não há dependências externas.

```bash
git clone https://github.com/arthurfuturedev/central-de-reservas.git
cd central-de-reservas

python main.py                                   # menu interativo (opção 1 carrega a base em dados/)
python relatorio.py dados relatorio.txt simulada # gera o relatório de experimentos
```

Testes:

```bash
pip install pytest
pytest -v
```

## Estrutura do projeto

```
central-de-reservas/
├── main.py          # menu no terminal
├── cadastro.py      # regras da central: recursos, pedidos, espera, desfazer
├── arvore.py        # BST e AVL
├── arvoreb.py       # Árvore B
├── heap.py          # min-heap e heapsort
├── tads.py          # fila, pilha e contadores
├── relatorio.py     # experimentos A1 a A5
├── dados/           # inventário, pedidos e trechos (base simulada)
├── docs/            # relatório gerado
└── tests/           # pytest
```
