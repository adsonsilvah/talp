import plotly.graph_objects as go
from src.charts.common import empty, finish, groups
from src.datasets.schema import ATTITUDES, label

COLORS = ["#0c3064", "#8caed6", "#cbd5e1", "#f5a1a5", "#ed1c24", "#e2e8f0"]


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
