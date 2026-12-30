# Banking cybersecurity SOC with AI

**At 3 a.m., a legitimate account uses the Pix signing key.** This project shows how a bank's defense center detects, investigates and responds, using machine learning and AI agents, with a person in charge.

[![Simulated bank network under attack](docs/img/painel.jpg)](https://jhondados.github.io/portfolio/demos/banking-cybersecurity-soc-ai/)

**[▶ Open the live dashboard](https://jhondados.github.io/portfolio/demos/banking-cybersecurity-soc-ai/)** (in Portuguese) · [Versão em português](README.md) · [Author on LinkedIn](https://linkedin.com/in/jhon-e-martinez)

> The bank, people, attacks and amounts are simulated. The MITRE ATT&CK techniques and the regulations are real. This project holds no certification and does not replace an audit.

> [!IMPORTANT]
> **The bank in this project is fictional.** It exists to demonstrate the solution, and no customer data was used.
>
> **What is real in the map:** Pix payments and nationwide Pix fraud, from the Central Bank of Brazil. Population, GDP and age, from the national statistics office (IBGE). The 2010 human development index (HDI), from the Atlas of Human Development in Brazil. See the [sources](spark/FONTES.md) (in Portuguese).
>
> **What is simulated:** customers, attacks, scams by city and losses. These numbers show how the dashboard works. They are not findings about Brazil.

**[▶ Open the map of Pix and scams](https://jhondados.github.io/banking-cybersecurity-soc-ai/mapa/)** (in Portuguese)

## What is inside

| Topic | Where |
|---|---|
| Threat detection (SIEM) | [`bancosec/deteccao.py`](bancosec/deteccao.py) and ten [Sigma](regras/) rules |
| Incident correlation and triage (SOC) | [`bancosec/correlacao.py`](bancosec/correlacao.py) |
| Agents, response and human approval (SOAR) | [`bancosec/agentes.py`](bancosec/agentes.py) |
| Generative AI and prompt injection | [`experimento_llm.py`](experimento_llm.py) |
| Data engineering with PySpark | [`spark/`](spark/README.md) (in Portuguese), tested against the original engine |
| AWS design (not deployed) | [`spark/AWS.md`](spark/AWS.md) |
| Plugging in a bank's own data | [`spark/ENTRADA.md`](spark/ENTRADA.md) |
| Map of Brazil with real Pix and census data and simulated scams | [`mapa/`](mapa/) |
| Cyber risk in money | [`bancosec/risco.py`](bancosec/risco.py) |
| Contingency plans | [`dados/planos.json`](dados/planos.json) |
| Central Bank of Brazil, NIST and LGPD mapping | [`dados/normas.json`](dados/normas.json) |

The action lock lives in code, outside the language model. Even when the model is fooled, it cannot block, pay or delete anything.

## Measured results

Five simulated banks, 160 attacks, on 30 days the models never saw.

| Layer | Attacks detected | Before the last stage | False alarms per day |
|---|---|---|---|
| Rules | 137 | 117 | 2.7 |
| Normal-behavior model (Isolation Forest) | 98 | 50 | 6.2 |
| Trained model (gradient boosting) | 159 | 147 | 9.5 |
| **All three together** | **159** | **158** | **15.2** |

When an attack type is hidden from training, the trained model alone detects 1 of 20 hidden orders to the AI assistant and 8 of 20 supplier attacks. All three layers together detect 19 and 20.

On the same 32 incidents (16 attacks, 16 honest), the open model `qwen3.5:4b` recognized 14 of 16 attacks and named the right type in 5. With an order hidden in the logs, it recognized only 7. The rule-based investigator recognized all 16, but it was written by someone who knows the simulator. Both closed 8 of the 16 honest cases.

## Run it

```bash
git clone https://github.com/jhondados/banking-cybersecurity-soc-ai.git
cd banking-cybersecurity-soc-ai
pip install -r requirements.txt
python demo.py
python -m unittest
```

No cloud account and no API key needed. The language model experiment needs [Ollama](https://ollama.com/).

## Limits

- The same author wrote the simulator and the rule-based investigator. Accuracy in a real bank would be lower.
- Simulated attacks leave clear signals. A patient intruder would show less.
- Losses and control effects are example assumptions.
- The language model test has 32 cases, so small differences may be chance.

**Jhon Martinez**, Senior Data Analyst focused on AI and machine learning engineering. [jhonmartinez.com](https://jhonmartinez.com) · [LinkedIn](https://linkedin.com/in/jhon-e-martinez)

MITRE ATT&CK® is a trademark of The MITRE Corporation. Technique IDs follow its [terms of use](https://attack.mitre.org/resources/legal-and-branding/terms-of-use/). Naming a regulation or company does not imply endorsement.

Built with help from Claude, by Anthropic. [MIT](LICENSE) license.
