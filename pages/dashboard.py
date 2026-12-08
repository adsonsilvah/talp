"""Renderização do dashboard dividida entre Visualizações Estáticas e Visualizações Interativas."""
from dash import dcc, html
from src.charts import profile, awareness, academic_integrity, policies
from src.components.charts import chart_card
from src.components.filters import DROPDOWN_LABELS, GROUP_OPTIONS
from src.datasets.schema import ACADEMIC, PURPOSES, label


def _dropdown(control_id, label_text, options, value, wide=False):
    cls = "chart-control-dropdown chart-control-dropdown--wide" if wide else "chart-control-dropdown"
    return html.Div([
        html.Label(label_text, htmlFor=control_id),
        dcc.Dropdown(
            id=control_id,
            options=options,
            value=value,
            clearable=False,
            labels=DROPDOWN_LABELS,
            className=cls,
        ),
    ], className="chart-control-item")


def _radio(control_id, label_text, options, value):
    items = []
    if label_text:
        items.append(html.Label(label_text, htmlFor=control_id if isinstance(control_id, str) else None))
    items.append(dcc.RadioItems(
        id=control_id,
        options=options,
        value=value,
        inline=True,
        className="chart-control-radio",
    ))
    return html.Div(items, className="chart-control-item")


PURPOSE_OPTIONS = [{"label": label(p), "value": p} for p in PURPOSES]

STATIC_MODE_OPTIONS = [
    {"label": "Porcentagem (%)", "value": "percent"},
    {"label": "Valor inteiro", "value": "count"},
]

STATIC_SECTIONS = [
    ("Perfil dos respondentes", [
        ("faculty", ("faculty",), profile.faculty, "Faculdade", False, {}),
        ("study_level", ("study_level",), profile.study_level, "Nível de estudo", False, {}),
        ("confidence", ("confidence",), profile.confidence, "Confiança na escrita acadêmica · 1–5", True, {}),
    ]),
    ("Conhecimento e finalidades", [
        ("awareness", ("awareness",), awareness.awareness, "Ferramentas conhecidas", False, {}),
        ("purposes", ("purposes",), awareness.purposes, "Finalidades de utilização ou consideração do uso", False, {}),
        ("confidence_academic", ("confidence", "purposes"), awareness.confidence_academic, "Confiança × finalidade acadêmica", True, {"fixed_mode": "count"}),
    ]),
    ("Integridade acadêmica", [
        ("acceptance", ("grammar_attitude", "essay_attitude"), academic_integrity.acceptance, "Aceitação: apoio gramatical × redação integral", True, {"allow_hover": True, "fixed_mode": "percent"}),
    ]),
    ("Políticas institucionais", [
        ("policies", ("policy",), policies.policies, "Preferências de políticas institucionais", True, {}),
    ]),
]

STATIC_CHART_REGISTRY = {
    key: (builder, extra)
    for _, specs in STATIC_SECTIONS
    for key, _fields, builder, _heading, _wide, extra in specs
}


def build_static_figure(chart_key, frame, mode="percent"):
    builder, extra = STATIC_CHART_REGISTRY[chart_key]
    effective_mode = extra.get("fixed_mode", mode)
    figure = builder(frame, effective_mode, **extra.get("kwargs", {}))
    figure.update_layout(title_text=None, margin_t=25)
    if extra.get("allow_hover"):
        figure.update_layout(
            dragmode=False,
            legend_itemclick=False,
            legend_itemdoubleclick=False,
        )
        figure.update_xaxes(fixedrange=True)
        figure.update_yaxes(fixedrange=True)
    return figure


def _build_section(frame, dataset, mode, active_group, title, specifications, static=False):
    cards = []
    for spec in specifications:
        fields, builder, heading, wide = spec[:4]
        extra = spec[4] if len(spec) > 4 else {}
        if dataset.supports(*fields):
            call_kwargs = dict(extra.get("kwargs", {}))
            if not static and extra.get("supports_group"):
                call_kwargs["group"] = active_group
            chart_mode = extra.get("fixed_mode", mode)
            figure = builder(frame, chart_mode, **call_kwargs)
            figure.update_layout(title_text=heading)
            cards.append(chart_card(
                figure,
                wide=wide,
                controls=extra.get("controls"),
                graph_id=extra.get("graph_id"),
                static=static,
                allow_hover=extra.get("allow_hover", False),
                footer=extra.get("footer"),
            ))
    if not cards:
        return None
    return html.Section([
        html.H2(title, className="section-title"),
        html.Div(cards, className="chart-grid"),
    ], className="chart-section")


def render_static(frame, dataset, mode="percent"):
    """Renderiza os 8 gráficos estáticos da base completa com seletor individual de unidade."""
    blocks = [
        html.P(
            f"Visualizações estáticas da base completa (Qtd estudantes: {len(frame):,}".replace(",", ".")
            + ") — 8 gráficos estáticos do relatório. Nos gráficos com seletor, alterne entre porcentagem e valor inteiro.",
            className="tab-intro",
        )
    ]

    for title, specs in STATIC_SECTIONS:
        prepared_specs = []
        for key, fields, builder, heading, wide, extra in specs:
            spec_extra = dict(extra)
            if not extra.get("fixed_mode"):
                spec_extra["graph_id"] = {"type": "static-graph", "chart": key}
                spec_extra["controls"] = [
                    _radio({"type": "static-mode", "chart": key}, "", STATIC_MODE_OPTIONS, mode),
                ]
            prepared_specs.append((fields, builder, heading, wide, spec_extra))
        sec = _build_section(frame, dataset, mode, None, title, prepared_specs, static=True)
        if sec is not None:
            blocks.append(sec)

    return html.Div(blocks, id="static-view")


def render_interactive(frame, dataset, mode="percent", group=None):
    """Renderiza 5 gráficos interativos com controles próprios por gráfico."""
    active_group = None if group in (None, "", "none") else group
    blocks = [
        html.P(
            "Visualizações interativas com controles próprios por gráfico e exploração dinâmica — "
            "5 visualizações interativas.",
            className="tab-intro",
        )
    ]

    specs_by_section = [
        ("Exploração interativa", [
            (("faculty", "study_level", "confidence", "awareness", "purposes", "grammar_attitude", "essay_attitude", "policy"),
             profile.profile_comparison,
             "Comparação direta entre perfis (Perfil A × Perfil B)",
             True, {
                 "graph_id": "graph-profile-comparison",
                 "controls": [
                     _dropdown("ctrl-profile-a", "Perfil A:", profile.PROFILE_OPTIONS, profile.DEFAULT_PROFILE_A, wide=True),
                     _dropdown("ctrl-profile-b", "Perfil B:", profile.PROFILE_OPTIONS, profile.DEFAULT_PROFILE_B, wide=True),
                 ],
             }),
            (("awareness", "purposes"), awareness.tools_academic, "Ferramenta conhecida × conversão por finalidade", False, {
                "graph_id": "graph-tools-academic",
                "controls": [
                    _dropdown("ctrl-tools-purpose", "Finalidade:", PURPOSE_OPTIONS, ACADEMIC),
                ],
            }),
            (("awareness",), awareness.repertoire, "Repertório: número de ferramentas conhecidas", False, {
                "graph_id": "graph-repertoire",
                "fixed_mode": "count",
                "controls": [
                    _dropdown("ctrl-repertoire-group", "Comparar por:", GROUP_OPTIONS, "none"),
                ],
            }),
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
