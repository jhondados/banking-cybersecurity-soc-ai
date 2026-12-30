# Desenho na AWS

Este é um desenho. **Nada aqui foi implantado, e nenhum custo foi medido.** Ele mostra como o módulo iria para a nuvem e quais escolhas eu defenderia.

```mermaid
flowchart LR
  A[Sistemas do banco e CloudTrail] --> F[Data Firehose]
  F --> B[(S3 bruta)]
  B --> G1[Glue: confere e limpa]
  G1 --> Q[(S3 recusados)]
  G1 --> L[(S3 limpa, Iceberg)]
  L --> G2[Glue: sinais por hora e regras]
  G2 --> P[(S3 pronta, Iceberg)]
  P --> M[SageMaker AI: modelos]
  M --> SF[Step Functions]
  SF --> BR[Bedrock: rascunho do resumo]
  BR --> H{Uma pessoa decide}
  H --> R[Bloqueio e registro]
  P --> AT[Athena: consultas e painel]
```

## Cada escolha e o motivo

| Parte | Serviço | Motivo | Quando eu trocaria |
|---|---|---|---|
| Entrada | Data Firehose | Recebe em fluxo e grava em arquivos sem servidor para cuidar | Kinesis ou MSK, se outro sistema precisar ler o mesmo fluxo na hora |
| Arquivo | S3, com KMS e Object Lock | Barato, cifrado e com prova que não pode ser apagada | |
| Processamento | Glue 5.1 | Roda este código em Spark 3.5.6 e cobra pelo tempo de uso | EMR Serverless, para mais controle da configuração |
| Tabelas | Apache Iceberg | Troca um dia inteiro sem que alguém leia metade do resultado | Parquet simples, se só houver um leitor |
| Acesso | Glue Data Catalog e Lake Formation | Limita linhas e colunas por perfil. Quem analisa não vê a tabela de identidades | |
| Consulta | Athena | SQL sobre o S3, sem banco ligado o dia todo | Redshift, com muitas pessoas e painéis ao mesmo tempo |
| Modelos | SageMaker AI | Guarda versões e executa em lote | Dentro do Glue, enquanto o modelo for pequeno |
| Texto | Bedrock | O modelo escreve o rascunho e não recebe permissão para agir | |
| Ordem das etapas | EventBridge e Step Functions | Agenda, repete em caso de falha e espera a aprovação | Airflow (MWAA), se o banco já usar |
| Segredo | Secrets Manager | A chave que gera os códigos fica fora do programa | |
| Vigilância | CloudWatch e SNS | Avisa quando uma fonte para de mandar registros | |

O Amazon Security Lake é uma alternativa para a entrada: ele já guarda registros de segurança no formato aberto OCSF. Neste projeto o formato é próprio, então seria preciso converter.

## Particionamento

- **Bruta:** por dia de chegada. É o que a rotina diária precisa ler.
- **Limpa e pronta:** por dia do fato. É o que uma investigação pergunta.
- **Nunca por conta.** Seriam milhares de pastas com arquivos minúsculos, e o Spark perderia tempo abrindo cada uma.

## O que falta para virar produção

1. Infraestrutura escrita em código (Terraform ou CDK) e contas separadas para teste e produção.
2. Teste com o volume real, para definir máquinas, custo e prazo.
3. Detecção em minutos. O processamento por dia serve para investigar, mas é lento para impedir um Pix.
4. Prazo de guarda, base legal e troca da chave, decididos com o jurídico e a segurança.
5. Medição dos modelos com casos reais revisados por analistas.
