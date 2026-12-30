# Fontes dos dados do mapa

Baixados em dezembro de 2026. O programa [`prepara_ibge.py`](prepara_ibge.py) junta os arquivos do IBGE e do Ipea. O [`baixa_pix.py`](baixa_pix.py) e o [`prepara_pix.py`](prepara_pix.py) cuidam do Pix.

| Dado | Ano | Origem |
|---|---|---|
| Pix pago por pessoas, por município | dez/2023 a nov/2026 | [Banco Central, dados abertos do Pix](https://dadosabertos.bcb.gov.br/dataset/pix), recurso `TransacoesPixPorMunicipio` |
| Fraudes do Pix no Brasil | jan/2022 a out/2026 | A mesma página, recurso `EstatisticasFraudesPix` (Mecanismo Especial de Devolução) |
| Municípios, estados e regiões | 2026 | [IBGE, API de localidades](https://servicodados.ibge.gov.br/api/docs/localidades) |
| População estimada | 2026 | [IBGE, tabela 6579](https://sidra.ibge.gov.br/tabela/6579), variável 9324 |
| População do Censo | 2022 | [IBGE, tabela 4709](https://sidra.ibge.gov.br/tabela/4709), variável 93 |
| População por idade e sexo | 2022 | [IBGE, tabela 9514](https://sidra.ibge.gov.br/tabela/9514), variável 93 |
| PIB dos municípios | 2023 | [IBGE, tabela 5938](https://sidra.ibge.gov.br/tabela/5938), variável 37 |
| IDHM total, educação, renda e longevidade | 2010 | Atlas do Desenvolvimento Humano (PNUD, Ipea e FJP), pelo [Ipeadata](https://www.ipeadata.gov.br/), séries `ADH_IDHM`, `ADH_IDHM_E`, `ADH_IDHM_R` e `ADH_IDHM_L` |
| Contornos | | [IBGE, API de malhas, versão 3](https://servicodados.ibge.gov.br/api/docs/malhas?versao=3), simplificados |

## Contas feitas neste projeto

- **Pix por morador:** soma de 12 meses, dividida por 12 e pela população de 2026. Os valores não descontam a inflação e podem incluir transferências entre contas da mesma pessoa.
- **PIB por morador:** PIB de 2023 dividido pela população do Censo 2022. O valor oficial do IBGE usa outra população, então os números podem ser um pouco diferentes.
- **60 anos ou mais:** parte da população do Censo 2022.

## O que falta

- Cerca de 0,1% do valor do Pix vem sem município e ficou fora.
- Três municípios não têm todos os meses de Pix. Eles ficam sem projeção.
- Boa Esperança do Norte (MT) é um município novo. Ele tem a população estimada de 2026 e o Pix dos meses mais recentes. Ainda não tem contorno, Censo, PIB nem IDHM nestas bases.
- Seis outros municípios não têm IDHM de 2010 nessa base: Mojuí dos Campos (PA), Nazária (PI), Pescaria Brava (SC), Balneário Rincão (SC), Pinto Bandeira (RS) e Paraíso das Águas (MS).
- O IDHM municipal é calculado com o Censo. O valor com o Censo 2022 não estava no Ipeadata quando baixei os dados.

## O que é simulado

Clientes, tentativas, golpes que deram certo e perdas. O sorteio recebe só o código do município, o estado e a população. Ele não recebe IDHM, renda nem idade, e um teste confere isso. Por isso, o mapa não diz nada sobre a segurança real de uma cidade.
