# Como contribuir

1. **Novos números:** adicione uma linha em `data/sources/official_snapshots.csv` com data, local, métrica, valor e o **link da fonte oficial**. Sem fonte, o dado não entra.
2. **Rode** `python scripts/build.py && pytest -q`.
3. **Linguagem:** fale de comportamentos e contatos, não de identidades. Evite termos que estigmatizem.
4. **Privacidade:** nunca publique dados que permitam identificar pessoas.
