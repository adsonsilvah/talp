"""Renderização do dashboard dividida entre Visualizações Estáticas e Visualizações Interativas."""
from dash import dcc, html
from src.charts import profile, awareness, academic_integrity, policies, interactive
from src.components.charts import chart_card
from src.components.filters import DROPDOWN_LABELS
from src.datasets.schema import ACADEMIC, PURPOSES, label


def _dropdown(control_id, label_text, options, value):
    return html.Div([
        html.Label(label_text, htmlFor=control_id),
        dcc.Dropdown(
            id=control_id,
            options=options,
            value=value,
            clearable=False,
            labels=DROPDOWN_LABELS,
            className="chart-control-dropdown",
        ),
    ], className="chart-control-item")


def _radio(control_id, label_text, options, value):
    return html.Div([
        html.Label(label_text, htmlFor=control_id),
        dcc.RadioItems(
            id=control_id,
            options=options,
            value=value,
            inline=True,
            className="chart-control-radio",
        ),
    ], className="chart-control-item")


PURPOSE_OPTIONS = [{"label": label(p), "value": p} for p in PURPOSES]
PURPOSE_WITH_ALL_OPTIONS = [{"label": "Todas as finalidades (matriz 6×5)", "value": "all"}, *PURPOSE_OPTIONS]


def _build_section(frame, dataset, mode, active_group, title, specifications, static=False):
    cards = []
    for spec in specifications:
        fields, builder, heading, wide = spec[:4]
        extra = spec[4] if len(spec) > 4 else {}
        if dataset.supports(*fields):
            call_kwargs = dict(extra.get("kwargs", {}))
            if not static and extra.get("supports_group"):
                call_kwargs["group"] = active_group
            figure = builder(frame, mode, **call_kwargs)
            figure.update_layout(title_text=heading)
            cards.append(chart_card(
                figure,
                wide=wide,
                controls=None if static else extra.get("controls"),
                graph_id=None if static else extra.get("graph_id"),
                static=static,
            ))
    if not cards:
        return None
    return html.Section([
        html.H2(title, className="section-title"),
        html.Div(cards, className="chart-grid"),
    ], className="chart-section")


def render_static(frame, dataset, mode="percent"):
    """Renderiza os 13 gráficos originais em modo estático (sem filtros nem interações)."""
    blocks = [
        html.P(
            f"Visualizações estáticas da base completa (n = {len(frame):,}".replace(",", ".")
            + " respondentes) — 13 gráficos originais do relatório em modo estático.",
            className="tab-intro",
        )
    ]

    specs_by_section = [
        ("Perfil dos respondentes", [
            (("faculty",), profile.faculty, "Faculdade", False),
            (("study_level",), profile.study_level, "Nível de estudo", False),
            (("faculty", "study_level"), profile.faculty_study_level, "Composição demográfica: faculdade × nível de estudo", True),
            (("confidence",), profile.confidence, "Confiança na escrita acadêmica · 1–5", True),
        ]),
        ("Conhecimento e finalidades", [
            (("awareness",), awareness.awareness, "Ferramentas conhecidas", False),
            (("purposes",), awareness.purposes, "Finalidades de utilização ou consideração do uso", False),
            (("awareness", "purposes"), awareness.tools_academic, "Ferramenta conhecida × conversão para finalidade acadêmica", False),
            (("awareness",), awareness.repertoire, "Repertório: número de ferramentas conhecidas", False),
            (("confidence", "purposes"), awareness.confidence_academic, "Confiança × finalidade acadêmica", True),
        ]),
        ("Integridade acadêmica", [
            (("grammar_attitude", "essay_attitude"), academic_integrity.acceptance, "Aceitação: apoio gramatical × redação integral", True),
            (("grammar_attitude", "essay_attitude"), academic_integrity.attitude_matrix, "Matriz de transição ética: apoio gramatical × redação integral", True),
        ]),
        ("Políticas institucionais", [
            (("policy",), policies.policies, "Preferências de políticas institucionais", True),
            (("policy", "grammar_attitude", "essay_attitude"), policies.policy_integrity, "Preferência de política × aceitação de uso (apoio gramatical vs. redação integral)", True),
        ]),
    ]

    for title, specs in specs_by_section:
        sec = _build_section(frame, dataset, mode, None, title, specs, static=True)
        if sec is not None:
            blocks.append(sec)

    return html.Div(blocks, id="static-view")


def render_interactive(frame, dataset, mode="percent", group=None):
    """Renderiza gráficos interativos (originais transformados + novos cruzamentos)."""
    active_group = None if group in (None, "", "none") else group
    blocks = [
        html.P(
            "Visualizações interativas com filtros globais (faculdade, nível de estudo, confiança), "
            "agrupamento dinâmico e controles próprios por gráfico.",
            className="tab-intro",
        )
    ]

    specs_by_section = [
        ("Gráficos originais em modo interativo", [
            (("faculty", "study_level"), profile.faculty_study_level, "Composição demográfica: faculdade × nível de estudo", True, {
                "graph_id": "graph-faculty-study-level",
                "controls": [
                    _radio("ctrl-faculty-level-view", "Visualização:", [
                        {"label": "Barras", "value": "bar"},
                        {"label": "Sunburst", "value": "sunburst"},
                        {"label": "Treemap", "value": "treemap"},
                    ], "bar"),
                ],
            }),
            (("awareness", "purposes"), awareness.tools_academic, "Ferramenta conhecida × conversão por finalidade", False, {
                "graph_id": "graph-tools-academic",
                "controls": [
                    _dropdown("ctrl-tools-purpose", "Finalidade:", PURPOSE_OPTIONS, ACADEMIC),
                ],
            }),
            (("awareness",), awareness.repertoire, "Repertório: número de ferramentas conhecidas", False, {"supports_group": True}),
            (("confidence", "purposes"), awareness.confidence_academic, "Confiança na escrita × finalidade de uso", True, {
                "graph_id": "graph-confidence-academic",
                "controls": [
                    _dropdown("ctrl-confidence-purpose", "Finalidade:", PURPOSE_WITH_ALL_OPTIONS, ACADEMIC),
                ],
            }),
            (("grammar_attitude", "essay_attitude"), academic_integrity.acceptance, "Aceitação: apoio gramatical × redação integral", True, {"supports_group": True}),
            (("grammar_attitude", "essay_attitude"), academic_integrity.attitude_matrix, "Matriz de transição ética: apoio gramatical × redação integral", True, {
                "graph_id": "graph-attitude-matrix",
                "controls": [
                    _dropdown("ctrl-attitude-view", "Modo:", [
                        {"label": "Heatmap (% do total)", "value": "total"},
                        {"label": "Heatmap (% por linha · gramática)", "value": "row"},
                        {"label": "Heatmap (% por coluna · redação)", "value": "col"},
                        {"label": "Fluxo Sankey", "value": "sankey"},
                    ], "total"),
                ],
            }),
            (("policy", "grammar_attitude", "essay_attitude"), policies.policy_integrity, "Preferência de política × postura ética (apoio gramatical vs. redação integral)", True, {
                "graph_id": "graph-policy-integrity",
                "controls": [
                    _dropdown("ctrl-policy-polarity", "Postura:", [
                        {"label": "Favoráveis", "value": "supportive"},
                        {"label": "Contrários", "value": "unsupportive"},
                        {"label": "Neutros", "value": "neutral"},
                    ], "supportive"),
                    _radio("ctrl-policy-view", "Formato:", [
                        {"label": "Barras", "value": "bar"},
                        {"label": "Dumbbell (gap)", "value": "dumbbell"},
                    ], "bar"),
                ],
            }),
        ]),
        ("Novos cruzamentos interativos", [
            (("faculty", "study_level", "policy", "grammar_attitude", "essay_attitude", "confidence"), interactive.multidimensional_flow, "Fluxo multidimensional (Sankey)", True, {
                "graph_id": "graph-multidimensional-flow",
                "controls": [
                    _dropdown("ctrl-flow-trajectory", "Trajetória:", [
                        {"label": "Faculdade → Nível → Política", "value": "faculty_level_policy"},
                        {"label": "Gramática → Redação → Política", "value": "ethics_policy"},
                        {"label": "Confiança → Gramática → Redação", "value": "confidence_ethics"},
                    ], "faculty_level_policy"),
                ],
            }),
            (("awareness",), interactive.tool_cooccurrence, "Co-ocorrência de ferramentas conhecidas", False, {
                "graph_id": "graph-tool-cooccurrence",
                "controls": [
                    _radio("ctrl-tool-cooc-metric", "Métrica:", [
                        {"label": "% condicional", "value": "conditional"},
                        {"label": "% do recorte", "value": "total"},
                    ], "conditional"),
                ],
            }),
            (("purposes",), interactive.purpose_overlap, "Sobreposição de finalidades de uso", False, {
                "graph_id": "graph-purpose-overlap",
                "controls": [
                    _radio("ctrl-purpose-overlap-view", "Formato:", [
                        {"label": "Matriz", "value": "matrix"},
                        {"label": "Top combinações", "value": "combinations"},
                    ], "matrix"),
                ],
            }),
            (("faculty", "study_level", "confidence"), interactive.demographics_confidence, "Perfil demográfico × confiança na escrita", False, {
                "graph_id": "graph-demo-confidence",
                "controls": [
                    _radio("ctrl-demo-conf-dim", "Dimensão:", [
                        {"label": "Faculdade", "value": "faculty"},
                        {"label": "Nível de estudo", "value": "study_level"},
                    ], "faculty"),
                ],
            }),
            (("confidence", "awareness"), interactive.confidence_repertoire, "Confiança na escrita × repertório de ferramentas", False),
            (("confidence", "grammar_attitude", "essay_attitude"), interactive.confidence_ethics, "Confiança na escrita × postura ética", False, {
                "graph_id": "graph-confidence-ethics",
                "controls": [
                    _radio("ctrl-conf-ethics-scenario", "Cenário:", [
                        {"label": "Apoio gramatical", "value": "grammar_attitude"},
                        {"label": "Redação integral", "value": "essay_attitude"},
                    ], "grammar_attitude"),
                ],
            }),
            (("awareness", "grammar_attitude", "essay_attitude"), interactive.repertoire_ethics, "Repertório de ferramentas × postura ética", False, {
                "graph_id": "graph-repertoire-ethics",
                "controls": [
                    _radio("ctrl-rep-ethics-scenario", "Cenário:", [
                        {"label": "Apoio gramatical", "value": "grammar_attitude"},
                        {"label": "Redação integral", "value": "essay_attitude"},
                    ], "grammar_attitude"),
                ],
            }),
            (("awareness", "purposes"), interactive.repertoire_purposes, "Repertório de ferramentas × finalidades de uso", False),
            (("confidence", "policy"), interactive.confidence_policy, "Confiança na escrita × preferência de política institucional", False),
            (("purposes", "grammar_attitude", "essay_attitude"), interactive.purposes_ethics, "Finalidades de uso × aceitação ética", True),
            (("purposes", "policy"), interactive.purposes_policy, "Finalidades de uso × preferência de política institucional", True),
        ]),
    ]

    for title, specs in specs_by_section:
        sec = _build_section(frame, dataset, mode, active_group, title, specs, static=False)
        if sec is not None:
            blocks.append(sec)

    return html.Div(blocks, id="interactive-view")


def render(frame, dataset, mode="percent", group=None, tab="interactive", *args, **kwargs):
    if tab == "static":
        return render_static(frame, dataset, mode=mode)
    return render_interactive(frame, dataset, mode=mode, group=group)
