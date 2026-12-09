import plotly.graph_objects as go
from src.charts.common import empty, finish, groups
from src.config import MIN_COMPARISON_N
from src.datasets.schema import ACADEMIC, ATTITUDES, CATEGORIES, LIKERT, label

COLORS = ["#0c3064", "#8caed6", "#cbd5e1", "#f5a1a5", "#ed1c24", "#e2e8f0"]

SLOPE_GROUP_OPTIONS = [
    {"label": "Área", "value": "faculty"},
    {"label": "Nível de estudo", "value": "study_level"},
    {"label": "Confiança na escrita", "value": "confidence"},
    {"label": "Uso acadêmico de IA", "value": "academic"},
]
SLOPE_PALETTE = ["#0c3064", "#ed1c24", "#2563eb", "#10b981", "#f59e0b"]
SLOPE_POLARITY = {
    "supportive": (["Supportive", "Somewhat supportive"], "favoráveis"),
    "unsupportive": (["Unsupportive", "Somewhat unsupportive"], "contrários"),
}


def acceptance(frame, mode="percent", group=None):
    title = "Apoio gramatical e redação integral: onde está o limite?"
    if frame.empty:
        return empty(title)
    grouped = groups(frame, group)
    if not grouped:
        return empty(title, "Nenhum grupo com pelo menos 30 respostas neste recorte.")
    details = ""
    if group:
        sizes = frame.groupby(group).size()
        omitted = sizes[sizes < 30]
        details = f"<br>Grupos com Qtd estudantes < 30 omitidos: {len(omitted)} ({int(omitted.sum())} respostas)."
    rows = []
    for group_label, subset in grouped:
        n_sub = len(subset)
        for field, scenario in (("grammar_attitude", "Apoio gramatical"), ("essay_attitude", "Redação integral")):
            row_label = f"{group_label}<br>{scenario}" if group else scenario
            row_counts = {cat: int(subset[field].eq(cat).sum()) for cat in ATTITUDES}
            row_percents = {cat: 100 * row_counts[cat] / n_sub for cat in ATTITUDES}
            row_vals = row_percents if mode == "percent" else row_counts
            ordered_cats = sorted(
                range(len(ATTITUDES)),
                key=lambda idx: (row_counts[ATTITUDES[idx]], idx),
            )
            cursor = 0.0
            row_bases = {}
            for idx in ordered_cats:
                cat = ATTITUDES[idx]
                row_bases[cat] = cursor
                cursor += row_vals[cat]
            rows.append((row_label, n_sub, row_counts, row_percents, row_vals, row_bases))

    fig = go.Figure()
    for category, color in zip(ATTITUDES, COLORS):
        labels = [row[0] for row in rows]
        totals = [row[1] for row in rows]
        counts = [row[2][category] for row in rows]
        percents = [row[3][category] for row in rows]
        values = [row[4][category] for row in rows]
        bases = [row[5][category] for row in rows]
        value_line = (
            "Valor: <b>%{customdata[1]:.1f}%</b> (Qtd estudantes: %{customdata[0]} de %{customdata[2]})"
            if mode == "percent"
            else "Qtd estudantes: <b>%{customdata[0]}</b> (%{customdata[1]:.1f}% de %{customdata[2]})"
        )
        fig.add_bar(
            name=label(category), y=labels, x=values, base=bases, orientation="h", marker_color=color,
            marker_line=dict(color="#0c3064", width=.6),
            marker_pattern_shape="/" if category == "Other" else "",
            customdata=list(zip(counts, percents, totals)),
            hovertemplate=(
                "<b>" + label(category) + "</b><br>"
                "%{y}<br>"
                + value_line + details + "<extra></extra>"
            ),
        )
    fig.update_layout(barmode="overlay", hovermode="closest")
    if mode == "percent":
        fig.update_xaxes(range=[0, 100], title="% dos respondentes · inclui Outro", ticksuffix="%")
    else:
        max_total = max(row[1] for row in rows)
        fig.update_xaxes(range=[0, max_total], title="Respondentes (valor inteiro) · inclui Outro", ticksuffix="")
    finish(fig, title, horizontal=True)
    fig.update_layout(height=max(540, len(grouped) * 125 + 320), margin_b=170, legend=dict(y=-.23, traceorder="normal"))
    return fig


def attitude_matrix(frame, mode="percent", view="total"):
    title = "Matriz de transição ética: apoio gramatical × redação integral"
    if frame.empty:
        return empty(title)
    total = len(frame)
    labels = [label(v) for v in ATTITUDES]

    if view == "sankey":
        node_labels = [f"Gramática: {lbl}" for lbl in labels] + [f"Redação: {lbl}" for lbl in labels]
        node_colors = COLORS + COLORS
        sources, targets, values, link_colors = [], [], [], []
        alpha_colors = [
            "rgba(12, 48, 100, 0.35)", "rgba(140, 174, 214, 0.45)", "rgba(203, 213, 225, 0.55)",
            "rgba(245, 161, 165, 0.45)", "rgba(237, 28, 36, 0.35)", "rgba(226, 232, 240, 0.55)",
        ]
        for i, g_att in enumerate(ATTITUDES):
            for j, e_att in enumerate(ATTITUDES):
                count = int((frame.grammar_attitude.eq(g_att) & frame.essay_attitude.eq(e_att)).sum())
                if count > 0:
                    sources.append(i)
                    targets.append(len(ATTITUDES) + j)
                    values.append(count)
                    link_colors.append(alpha_colors[i])
        fig = go.Figure(go.Sankey(
            arrangement="snap",
            node=dict(pad=14, thickness=18, line=dict(color="#0c3064", width=0.5), label=node_labels, color=node_colors),
            link=dict(
                source=sources, target=targets, value=values, color=link_colors,
                hovertemplate="%{source.label} → %{target.label}<br>Qtd estudantes: %{value}<extra></extra>",
            ),
        ))
        fig = finish(fig, title)
        fig.update_layout(height=520, margin=dict(l=16, r=16, t=40, b=24))
        return fig

    row_totals = [int(frame.grammar_attitude.eq(g).sum()) for g in ATTITUDES]
    col_totals = [int(frame.essay_attitude.eq(e).sum()) for e in ATTITUDES]

    values, custom = [], []
    for i, g_att in enumerate(ATTITUDES):
        row_val, row_custom = [], []
        for j, e_att in enumerate(ATTITUDES):
            count = int((frame.grammar_attitude.eq(g_att) & frame.essay_attitude.eq(e_att)).sum())
            if view == "row":
                denom = row_totals[i]
            elif view == "col":
                denom = col_totals[j]
            else:
                denom = total
            pct = (100 * count / denom) if denom else 0.0
            row_val.append(pct if mode == "percent" else count)
            row_custom.append([count, pct, denom])
        values.append(row_val)
        custom.append(row_custom)

    cb_titles = {
        "total": "% do total",
        "row": "% da linha (gramática)",
        "col": "% da coluna (redação)",
    }
    fig = go.Figure(go.Heatmap(
        x=labels, y=labels, z=values, customdata=custom,
        colorscale=[[0, "#ffffff"], [0.4, "#8caed6"], [1, "#0c3064"]],
        zmin=0,
        zmax=100 if (mode == "percent" and view in ("row", "col")) else None,
        texttemplate="%{z:.1f}%" if mode == "percent" else "%{z}",
        colorbar=dict(title=cb_titles.get(view, "% do total") if mode == "percent" else "Qtd estudantes"),
        hovertemplate="Apoio gramatical: %{y}<br>Redação integral: %{x}<br>Qtd estudantes: %{customdata[0]} · %{customdata[1]:.1f}%<br>Denominador=%{customdata[2]}<extra></extra>",
    ))
    fig.update_xaxes(title="Redação integral com IA", type="category")
    fig.update_yaxes(title="Apoio gramatical com IA", type="category", autorange="reversed")
    fig = finish(fig, title)
    fig.update_layout(height=520, margin=dict(l=24, r=24, t=70, b=110))
    return fig



def _slope_groups(frame, group="faculty"):
    if group == "confidence":
        parts = [(f"Confiança {c}", frame[frame.confidence.eq(c)]) for c in range(1, 6)]
    elif group == "academic":
        mask = frame.purposes.map(lambda v: ACADEMIC in v)
        parts = [
            ("Usa para fins acadêmicos", frame[mask]),
            ("Não usa para fins acadêmicos", frame[~mask]),
        ]
    elif group == "study_level":
        parts = [(label(v), frame[frame.study_level.eq(v)]) for v in CATEGORIES["study_level"] if v != "Not sure"]
    else:
        parts = [(label(v), frame[frame.faculty.eq(v)]) for v in CATEGORIES["faculty"] if v != "Not sure"]
    return [(name, subset) for name, subset in parts if len(subset) >= MIN_COMPARISON_N]


def _spread_y_positions(items, min_gap):
    """Afasta verticalmente rótulos muito próximos para evitar sobreposição."""
    ordered = sorted(items, key=lambda item: item[0])
    placed = []
    for y_val, text, color in ordered:
        y_pos = y_val
        if placed and (y_pos - placed[-1][0]) < min_gap:
            y_pos = placed[-1][0] + min_gap
        placed.append((y_pos, text, color))
    return placed


def attitude_slope(frame, mode="percent", group="faculty", polarity="supportive"):
    target_vals, polarity_lbl = SLOPE_POLARITY.get(polarity, SLOPE_POLARITY["supportive"])
    title = f"Apoio gramatical → redação integral (% {polarity_lbl} por grupo)"
    if frame.empty:
        return empty(title)
    grouped = _slope_groups(frame, group or "faculty")
    if not grouped:
        return empty(title, f"Nenhum grupo com pelo menos {MIN_COMPARISON_N} respostas neste recorte.")

    fig = go.Figure()
    left_labels, right_labels = [], []
    max_val = 0.0

    for idx, (name, subset) in enumerate(grouped):
        n = len(subset)
        gram_n = int(subset.grammar_attitude.isin(target_vals).sum())
        essay_n = int(subset.essay_attitude.isin(target_vals).sum())
        gram_pct = 100 * gram_n / n
        essay_pct = 100 * essay_n / n
        y_vals = [gram_pct, essay_pct] if mode == "percent" else [gram_n, essay_n]
        max_val = max(max_val, max(y_vals))
        color = SLOPE_PALETTE[idx % len(SLOPE_PALETTE)]
        diff_pp = essay_pct - gram_pct

        fig.add_trace(go.Scatter(
            x=["Apoio gramatical", "Redação integral"],
            y=y_vals,
            name=name,
            mode="lines+markers",
            line=dict(color=color, width=3),
            marker=dict(size=10, color=color, line=dict(color="#ffffff", width=1.8)),
            customdata=[
                [name, gram_n, gram_pct, n, diff_pp],
                [name, essay_n, essay_pct, n, diff_pp],
            ],
            hovertemplate=(
                "<b>%{customdata[0]}</b> · %{x}<br>"
                f"{polarity_lbl.capitalize()}: <b>%{{customdata[2]:.1f}}%</b> "
                "(Qtd estudantes: %{customdata[1]} de %{customdata[3]})<br>"
                "Variação (redação − gramática): %{customdata[4]:+.1f} p.p.<extra></extra>"
            ),
        ))
        fmt = (lambda v: f"{v:.1f}%") if mode == "percent" else (lambda v: f"{int(v)}")
        left_labels.append((y_vals[0], fmt(y_vals[0]), color))
        right_labels.append((y_vals[1], fmt(y_vals[1]), color))

    y_top = min(105.0, max(35.0, max_val * 1.2)) if mode == "percent" else max(10.0, max_val * 1.2)
    min_gap = y_top * 0.065

    for y_pos, txt, color in _spread_y_positions(left_labels, min_gap):
        fig.add_annotation(
            x="Apoio gramatical",
            y=y_pos,
            text=txt,
            showarrow=False,
            xshift=-14,
            xanchor="right",
            yanchor="middle",
            font=dict(size=11.5, color=color),
        )
    for y_pos, txt, color in _spread_y_positions(right_labels, min_gap):
        fig.add_annotation(
            x="Redação integral",
            y=y_pos,
            text=txt,
            showarrow=False,
            xshift=14,
            xanchor="left",
            yanchor="middle",
            font=dict(size=11.5, color=color),
        )

    finish(fig, title)
    fig.update_xaxes(
        type="category",
        range=[-0.32, 1.32],
        showgrid=True,
        gridcolor="#e2e8f0",
        gridwidth=1.5,
        tickfont=dict(size=13),
        ticklabelstandoff=8,
    )
    fig.update_yaxes(
        title=f"% {polarity_lbl}" if mode == "percent" else f"Qtd estudantes ({polarity_lbl})",
        ticksuffix="%" if mode == "percent" else "",
        range=[0, y_top],
    )
    fig.update_layout(
        height=430,
        showlegend=True,
        legend=dict(orientation="h", yanchor="top", y=-0.16, x=0, title_text=""),
        margin=dict(l=16, r=24, t=40, b=95),
    )
    return fig
