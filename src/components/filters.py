from dash import dcc, html
from src.datasets.schema import label
from src.datasets.registry import available_datasets
from src.processing.metrics import metrics


DROPDOWN_LABELS = {
    "select_all": "Selecionar todos",
    "deselect_all": "Desmarcar todos",
    "selected_count": "selecionados",
    "search": "Buscar",
    "clear_search": "Limpar busca",
    "clear_selection": "Limpar seleção",
    "no_options_found": "Nenhuma opção encontrada",
}

GROUP_OPTIONS = [
    {"label": "Sem agrupamento", "value": "none"},
    {"label": "Faculdade", "value": "faculty"},
    {"label": "Nível de estudo", "value": "study_level"},
    {"label": "Confiança na escrita", "value": "confidence"},
]


def filter_options(frame, field):
    if field not in frame:
        return []
    values = sorted(frame[field].unique())
    return [{"label": label(v), "value": v} for v in values]


def filters(frame):
    datasets = available_datasets()
    return html.Section([
        html.Div([
            html.Label("Base de dados", htmlFor="dataset"),
            dcc.Dropdown(
                labels=DROPDOWN_LABELS,
                id="dataset",
                options=[{"label": d.name, "value": d.id} for d in datasets.values()],
                value=next(iter(datasets), None),
                clearable=False,
            ),
        ], className="filter-item"),
        html.Div([
            html.Label("Faculdade", htmlFor="faculty"),
            dcc.Dropdown(
                labels=DROPDOWN_LABELS,
                id="faculty",
                options=filter_options(frame, "faculty"),
                multi=True,
                placeholder="Todas as faculdades",
            ),
        ], className="filter-item"),
        html.Div([
            html.Label("Nível de estudo", htmlFor="study-level"),
            dcc.Dropdown(
                labels=DROPDOWN_LABELS,
                id="study-level",
                options=filter_options(frame, "study_level"),
                multi=True,
                placeholder="Todos os níveis",
            ),
        ], className="filter-item"),
        html.Div([
            html.Label("Confiança na escrita (1–5)", htmlFor="confidence"),
            dcc.Dropdown(
                labels=DROPDOWN_LABELS,
                id="confidence",
                options=filter_options(frame, "confidence"),
                multi=True,
                placeholder="Todos os níveis",
            ),
        ], className="filter-item"),
        html.Div([
            html.Label("Agrupar / comparar por", htmlFor="group"),
            dcc.Dropdown(
                labels=DROPDOWN_LABELS,
                id="group",
                options=GROUP_OPTIONS,
                value="none",
                clearable=False,
            ),
        ], className="filter-item"),
        html.Div([
            html.Label("Unidade das métricas", htmlFor="mode"),
            dcc.RadioItems(
                id="mode",
                options=[
                    {"label": " Percentuais", "value": "percent"},
                    {"label": " Contagens", "value": "count"},
                ],
                value="percent",
                inline=True,
            ),
        ], className="unit-control"),
        html.Button("Restaurar filtros", id="reset", n_clicks=0, className="secondary-button"),
    ], className="filters", **{"aria-label": "Filtros globais"})


def kpi_strip(frame, total_n):
    n = len(frame)
    pct_total = (100 * n / total_n) if total_n else 0
    cards = [
        html.Div([
            html.Span("Respondentes no recorte", className="kpi-label"),
            html.Strong(f"{n:,}".replace(",", "."), className="kpi-value"),
            html.Span(f"{pct_total:.1f}% de {total_n:,}".replace(",", "."), className="kpi-sub"),
        ], className="kpi-card kpi-primary"),
    ]
    for title, info in metrics(frame).items():
        val = f"{info['percent']:.1f}%" if info["percent"] is not None else "—"
        cards.append(html.Div([
            html.Span(title, className="kpi-label"),
            html.Strong(val, className="kpi-value"),
            html.Span(f"Qtd estudantes: {info['count']:,}".replace(",", "."), className="kpi-sub"),
        ], className="kpi-card"))
    return html.Section(cards, className="kpi-strip", **{"aria-label": "Resumo do recorte filtrado"})
