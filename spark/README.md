# Módulo Spark: do registro bruto ao aviso

Este módulo faz com PySpark o que um banco precisa fazer todo dia: receber registros de vários sistemas, separar o que veio errado, proteger a identidade das pessoas e entregar uma tabela pronta para detectar ataques.

Os registros do banco são simulados. O módulo rodou em um computador, com o Spark 3.5.6, a mesma versão do AWS Glue 5.1. Nada foi implantado na AWS.

- [Ligar os dados de um banco](ENTRADA.md): quais colunas entram e como as pessoas são protegidas.
- [Desenho na AWS](AWS.md): quais serviços fariam cada parte e por quê.
- [Fontes dos dados](FONTES.md): Banco Central, IBGE, Ipea e o que foi simulado.

## O caminho dos dados

| Camada | O que guarda | Linhas nesta rodada |
|---|---|---|
| Bruta | O que chegou, sem correção | 1.348.193 |
| Recusados | Linha quebrada ou valor impossível, com o motivo | 2.659 |
| Limpa | Sem repetição, com a identidade trocada por um código | 1.338.878 |
| Pronta | Uma linha por conta e hora, com o desvio do costume e as dez regras | 243.679 |

As outras 6.656 linhas eram repetidas. Todas as contagens batem com os defeitos que o gerador colocou de propósito.

## O Spark chega ao mesmo resultado?

Comparei com o motor original do projeto, feito em NumPy.

| Conferência | Resultado |
|---|---|
| Maior diferença em um sinal | 0,000000000000015 |
| Horas com regra diferente | 0 de 243.679 |
| Avisos | 1.930 no motor e 1.928 no Spark |
| Horas com aviso diferente | 8 |
| Notas diferentes, com os sinais arredondados em 9 casas nos dois lados | 0 |

As 8 diferenças vêm de arredondamento: os modelos usam cortes exatos, e a soma em outra ordem muda as últimas casas decimais.

**O Spark foi mais lento aqui.** Ele levou 38,7 segundos para ler, limpar e gravar. O motor original levou 3,7 segundos, mas já começa com os dados limpos na memória. O Spark passa a compensar quando os registros não cabem em uma máquina.

## O que há no mapa

Pix real de cada município, população, PIB, idade e IDH, com projeção. Os golpes por cidade são simulados, porque o Banco Central só publica fraudes do país inteiro.

| Projeção, escondendo seis meses | Erro médio | Repetir o ano anterior |
|---|---|---|
| Pix real, nos 27 estados e no Brasil | 1,9% | 12,8% |
| Golpes simulados, por estado e tipo | 13,7% | 19,8% |

## Rodar

Precisa de Java 17 e Python 3.11 ou 3.12, no Linux ou no WSL. No Windows direto, o Spark não abriu no meu teste.

```bash
pip install -r spark/requirements.txt
python spark/roda.py soc                      # registros, camadas e comparação
python spark/roda.py brasil                   # golpes simulados por município
python -m unittest discover -s spark/testes   # quinze testes, em cerca de dois minutos
node mapa/teste.mjs                           # contas do mapa e da projeção
```

Para abrir o mapa: `python -m http.server -d mapa` e depois `http://localhost:8000`.
