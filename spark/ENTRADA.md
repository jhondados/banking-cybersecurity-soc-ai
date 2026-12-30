# Ligar os dados de um banco

O módulo recebe os arquivos do banco com os nomes de coluna que ele já usa. Tudo roda no ambiente do banco. **Nunca publique o mapa gerado com dados reais.**

## Teste em cinco minutos, com um banco inventado

```bash
export SOC_CHAVE="troque-por-uma-chave-do-seu-cofre"
python spark/plugar.py exemplo minha-pasta
python spark/plugar.py mapa minha-pasta/config.json
python -m http.server -d minha-pasta/mapa
```

## Golpes contra clientes: duas tabelas

| Tabela | Campo | O que é |
|---|---|---|
| contas | `conta` | Número ou código da conta |
| contas | `municipio` | Código IBGE de sete dígitos |
| ocorrencias | `id` | Código único do caso |
| ocorrencias | `conta` | A mesma conta da outra tabela |
| ocorrencias | `quando` | Data do fato |
| ocorrencias | `tipo` | Tipo de golpe no vocabulário do banco |
| ocorrencias | `valor` | Perda em reais |
| ocorrencias | `deu_certo` | Se o golpe funcionou |

No `config.json`, o banco diz qual coluna é qual, o separador, o formato da data e a que golpe cada código corresponde. O comando `exemplo` cria um arquivo completo para copiar. `formato` aceita `csv`, `json`, `parquet` ou `tabela`, para ler do catálogo.

O painel usa três anos completos. Se faltar um mês, o módulo para e diz qual.

## O que ele faz para proteger as pessoas

- A conta vira um código com chave. A chave vem do ambiente, e sem ela nada roda.
- O mapa recebe só somas por município, golpe e mês.
- Cidade com menos clientes que `minimo_clientes` não aparece. O mínimo aceito é 5.
- Cada linha recusada entra no relatório com o motivo, sem mostrar a conta.

Isso reduz o risco e não substitui a análise de LGPD do banco. Uma soma pequena ainda pode revelar alguém para quem conhece o caso.

## Registros de segurança: detecção de ataques

```bash
python spark/plugar.py registros PASTA_DE_ENTRADA PASTA_DE_SAIDA 2026-06-01
```

Um registro por linha, em JSON, dentro de pastas `chegada=AAAA-MM-DD`:

```json
{"id": "a1", "quando": "2026-08-25T01:56:00-03:00", "fonte": "cofre_de_chaves", "entidade": "forn-009", "tipo": "fornecedor", "ip": "10.52.4.65", "dados": {"chave_fora": 2}}
```

As fontes e os sinais aceitos estão em [`eventos.py`](soc_spark/eventos.py) e [`cenario.py`](../bancosec/cenario.py). As dez regras funcionam desde o primeiro dia. O costume de cada conta usa os primeiros 50 dias.

## O que ainda depende do banco

1. Converter os registros dos sistemas dele para esse formato.
2. Treinar os dois modelos com casos revisados por analistas. Os modelos deste repositório aprenderam com ataques simulados.
3. Medir de novo os acertos e os alarmes falsos, e ajustar os limites das regras.
4. Aprovar segurança, base legal, prazo de guarda e acesso.
