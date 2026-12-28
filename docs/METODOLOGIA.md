# Metodologia

## Fontes de dados

| Dado | Fonte | Atualização | Observação |
|---|---|---|---|
| Série semanal do Brasil, 2022-2026 | OMS, API pública xMart (`V_MPX_VALIDATED_DAILY`) | Semanal, com atraso de algumas semanas | Casos confirmados e prováveis por **data de notificação à OMS**. O último dado é de 26/10/2026. |
| Totais de 2026 por estado e capital | Boletins do Ministério da Saúde e das secretarias estaduais, na imprensa | Cada data tem sua fonte | Compilados à mão em `data/sources/official_snapshots.csv`, com o link de cada número |
| Casos por início de sintomas (5 maiores estados) | Ministério da Saúde, 22/12/2026 | Pontual | O único dado recente por início de sintomas |
| Doses aplicadas em 2026 por estado | Ministério da Saúde, até 20/12/2026 | Pontual | Só os 5 estados citados pelo Ministério |
| Casos por região da cidade de SP | Boletim Mpox da SMS-SP (CeVeSP) | Série de 2025 e acumulado de 2022 a jan/2026 | O boletim semanal de 2026 é publicado em imagem, sem tabela |
| População | IBGE, Censo 2022 | Fixa | |
| Efetividade da vacina | Meta-análise viva com 100 estudos (Yale, 2026) | | 75% com 1 dose e 83% com 2 doses |

## Cálculos

**Crescimento da onda de 2026.** Regressão log-linear dos casos semanais da OMS entre 07/09 e 26/10/2026. O crescimento semanal sai da inclinação, e o tempo de duplicação é ln(2)/inclinação. O número de reprodução implícito é R = exp(r × SI), com intervalo serial (SI) de 8,5 dias (Madewell et al., 2023, para o clado IIb).

**Efeito do Carnaval.** Para cada ano de 2023 a 2026, comparo a média de casos 2 a 5 semanas após a terça de Carnaval com a média das 6 semanas anteriores. A defasagem de 2 semanas cobre a incubação (cerca de 1 semana) e o tempo até a notificação. Para saber se a diferença é incomum, repito o cálculo em todas as terças de meados de janeiro a julho que estejam a mais de 6 semanas do Carnaval (66 datas "placebo"). O valor-p é a fração de sorteios, uma data placebo por ano, com razão média maior ou igual à do Carnaval real. Também calculo a razão contra a tendência das semanas anteriores (`ratio_trend`). Ela varia muito (0,8 a 4,8), porque com poucos casos a tendência projetada é instável.

**Queda recente.** De 441 para 226 casos em duas semanas dá um fator semanal de (226/441)^(1/2) ≈ 0,72, ou R ≈ 0,67. **Isso provavelmente exagera a queda**, porque casos com início de sintomas em 6-12/12 ainda estavam sendo notificados.

**Ponto de partida dos cenários.** 226 casos na semana de 6-12/12 nos 5 maiores estados, divididos pela participação deles no total nacional em 30/11 (86,7%), dão cerca de 261 casos por semana no Brasil.

**Cenários (não são previsão).** Os casos semanais crescem por um fator g = R_ef^(7/SI) a cada semana, com R_ef = R × (1 − cobertura × efetividade). A cobertura da vacina sobe de forma linear em 6 semanas. Na semana do Carnaval, a transmissão é multiplicada por um fator escolhido pelo usuário, e o efeito aparece nas semanas seguintes. Os três cenários prontos são:

- queda: R = 0,8
- platô: R = 1,0
- repique: R = 1,2

Cada um é calculado sem e com um aumento de 50% da transmissão no Carnaval.

**Prazos da vacina.** A proteção é contada a partir de 14 dias após a dose, como nos estudos de efetividade. A 2ª dose vem 28 dias após a 1ª.

## Limitações

- **Não há série pública por município e semana em formato aberto.** Por isso fiz o pedido via LAI.
- Dados de imprensa podem misturar confirmados com prováveis e ter datas de corte diferentes. Cada número traz a sua fonte.
- A série da OMS é por data de notificação, não por início dos sintomas.
- O modelo de cenários é deliberadamente simples. Não separa grupos, redes sexuais nem clados, e não inclui imunidade de infecções passadas.
- Com poucos casos por semana (2023-2025), testes estatísticos têm baixo poder: "não detectado" não é o mesmo que "não existe".
