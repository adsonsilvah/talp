# IA no Ensino Superior — Percepções Estudantis e Integridade Acadêmica

Dashboard acadêmico em português brasileiro desenvolvido em Python, Dash e Plotly para a disciplina **Tópicos Avançados em Linguagens de Programação — TALP (Visualização de Dados)** da UPE–PPGEC.

A aplicação utiliza dados reais do levantamento de **Liverpool 2023** (`n = 2.555` respostas, University of Liverpool, Reino Unido).

**Referência:** Johnston, H.; Wells, R. F.; Shanks, E. M.; Boey, T.; Parsons, B. N. (2024). *Student perspectives on the use of generative artificial intelligence technologies in higher education*. International Journal for Educational Integrity, 20, 2. [DOI do artigo](https://doi.org/10.1007/s40979-024-00149-4) · [Depósito de dados (CC BY 4.0)](https://doi.org/10.17638/datacat.liverpool.ac.uk/2297).

## Visualizações disponíveis (13 gráficos em 2 abas)

- **Visualizações Estáticas (8 gráficos):** Área, Nível de estudo, Confiança na escrita acadêmica (1–5), Ferramentas conhecidas, Finalidades de uso, Confiança × finalidade acadêmica, Aceitação (apoio gramatical × redação integral) e Preferências de políticas institucionais.
- **Visualizações Interativas (5 gráficos):** Comparação direta entre perfis (Perfil A × Perfil B), Ferramenta conhecida × conversão por finalidade, Repertório (número de ferramentas conhecidas), Mudança de postura (slopegraph) e Preferência de política × postura ética (Barras e Dumbbell).

## Execução local

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

Acesse <http://127.0.0.1:8050>. Em produção (Gunicorn / Docker / Render):

```bash
gunicorn app:server --bind 0.0.0.0:8050 --workers 2 --timeout 120
```

## Testes

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
```
