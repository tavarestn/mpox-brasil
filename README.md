# Mpox no Brasil e em São Paulo: dados, cenários e plano até o Carnaval 2027

**Painel interativo:** https://tavarestn.github.io/mpox-brasil/ (em português, com versão em inglês)

Projeto aberto e independente. Ele reúne os dados públicos de mpox no Brasil, no estado e na cidade de São Paulo e responde a cinco perguntas antes do Carnaval de 2027:

1. **Onde estão os casos?**
2. **A curva já virou?**
3. **O Carnaval costuma aumentar os casos?**
4. **Quanto a vacina pode mudar, e até quando dá tempo?**
5. **O que fazer agora?**

Cada número traz a fonte, e os cálculos são testados automaticamente.

## Principais achados (dados até 22/12/2026)

| | |
|---|---|
| Casos confirmados no Brasil em 2026 | **3.379**, com 351 internações e 5 mortes |
| Estado de São Paulo | **1.024 casos**, o maior número do país, mas 2,3 por 100 mil habitantes |
| Maior taxa entre as capitais | **Fortaleza**: 15,4 por 100 mil (cidade de SP: 5,5; cidade do Rio: 10,0) |
| Velocidade da onda (set-out, OMS) | **+33% por semana**, dobrando a cada 2,4 semanas (R implícito ≈ 1,41) |
| Últimas semanas, por início de sintomas (CE, DF, MG, RJ e SP) | de 441 para 226 casos em duas semanas, uma queda provavelmente exagerada pelo atraso das notificações |
| Doses de vacina aplicadas em 2026 por caso | **RJ 11,7 · SP 3,3 · CE 2,9** |
| "Efeito Carnaval" nos dados nacionais de 2023 a 2026 | **não se distingue** das semanas comuns (p = 0,88 em teste com 66 datas placebo) |
| Prazo para a vacina proteger no Carnaval (a partir de 5/2) | **1ª dose até 22/01/2027**. O esquema completo já não cabe. |

**Em uma frase:** a onda de 2026 parece estar desacelerando nos maiores estados, mas ainda cresce em outros. São Paulo concentra os casos com pouca vacina por caso, e a janela útil para a vacina proteger no Carnaval fecha em 22 de janeiro.

## O plano

O plano completo está em [`docs/PLANO_DE_ACAO.md`](docs/PLANO_DE_ACAO.md). As oito ações:

1. Vacinar antes, onde há mais casos e menos doses.
2. Levar a vacina às pessoas: saunas, festas, clubes, eventos e blocos.
3. Manter o sigilo sempre (Lei 14.289/2022).
4. Testar rápido, com resultado em até 48 h.
5. Garantir isolamento com apoio.
6. Comunicar sem estigma.
7. Criar um protocolo voluntário para locais e organizadores, com selo de "local parceiro".
8. Abrir os dados, com pedido via LAI pronto em [`docs/PEDIDO_LAI.md`](docs/PEDIDO_LAI.md).

**E exigir comprovante de vacina na entrada de saunas e festas?** Hoje a medida esbarraria em três critérios do STF (ADI 6586): a vacina não é universal, o comprovante pode revelar HIV ou uso de PrEP, e não há tempo para o esquema completo. A alternativa proposta é a **"vacina na porta"**. A análise está em [`docs/EXIGENCIA_COMPROVANTE.md`](docs/EXIGENCIA_COMPROVANTE.md).

## Como rodar

```bash
pip install -e ".[dev]"
python scripts/fetch_who.py    # atualiza a série da OMS
python scripts/build.py        # recalcula tudo e gera docs/data/site.json
pytest -q
python -m http.server -d docs  # abre o painel em http://localhost:8000
```

## Dados

| Arquivo | Conteúdo |
|---|---|
| `data/raw/who_mpox_brazil_daily.csv` | Série semanal da OMS para o Brasil (2022-2026) |
| `data/sources/official_snapshots.csv` | Totais de 2026 por país, estado e capital, com o link de cada número |
| `data/sources/reference.csv` | População (IBGE), doses de vacina, datas de Carnaval, regiões da cidade de SP, efetividade da vacina |
| `data/processed/*.csv` | Resultados: série semanal, efeito Carnaval, taxas por 100 mil, doses por caso |

O método e os limites estão em [`docs/METODOLOGIA.md`](docs/METODOLOGIA.md).

## Limites

- Não há série pública de casos por **município e semana** em formato aberto. Os boletins da Prefeitura de SP de 2026 são publicados como imagem.
- A série da OMS é por data de notificação e chega com algumas semanas de atraso.
- Os cenários são ferramentas de comparação, **não previsões**.

## Contribua

Abra uma issue se você tem:

- um boletim municipal com dados semanais;
- uma correção com fonte;
- dados de outros estados.

O projeto é escrito para ser entendido por quem não é da área e evita linguagem que estigmatize qualquer grupo.

Licença MIT. Projeto independente: não substitui as orientações do Ministério da Saúde nem das secretarias de saúde.
