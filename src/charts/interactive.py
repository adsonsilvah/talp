"""Novas visualizações interativas sem repetição dos cruzamentos originais."""
from collections import Counter
import plotly.graph_objects as go
from src.charts.academic_integrity import COLORS as ATTITUDE_COLORS
from src.charts.common import PALETTE, empty, finish
from src.datasets.schema import ATTITUDES, CATEGORIES, POLICIES, PURPOSES, TOOLS, label

TOOL_CATEGORIES = ["0", "1", "2", "3", "4+"]
EXTENDED_PALETTE = ["#0c3064", "#ed1c24", "#2b5c8f", "#a80e18", "#4d79b1", "#718096"]


def _tool_count_series(frame):
    return frame.awareness.map(
        lambda v: "4+" if sum(1 for x in v if x != "None of the above") >= 4 else str(sum(1 for x in v if x != "None of the above"))
    )


def tool_cooccurrence(frame, mode="percent", metric="conditional"):
    title = "Co-ocorrência de ferramentas conhecidas"
    if frame.empty:
        return empty(title)
    tools = [t for t in TOOLS if t != "None of the above"]
    labels = [label(t) for t in tools]
    total = len(frame)
    sets = [set(v) for v in frame.awareness]

    values, custom = [], []
    for t_row in tools:
        row_n = sum(1 for s in sets if t_row in s)
        row_val, row_custom = [], []
        for t_col in tools:
            both = sum(1 for s in sets if t_row in s and t_col in s)
            denom = row_n if metric == "conditional" else total
            pct = (100 * both / denom) if denom else 0.0
            row_val.append(pct if mode == "percent" else both)
            row_custom.append([both, pct, denom])
        values.append(row_val)
        custom.append(row_custom)

    cb_title = "% da linha" if (mode == "percent" and metric == "conditional") else ("% do recorte" if mode == "percent" else "n")
    fig = go.Figure(go.Heatmap(
        x=labels, y=labels, z=values, customdata=custom,
        colorscale=[[0, "#ffffff"], [0.45, "#8caed6"], [1, "#0c3064"]],
        zmin=0, zmax=100 if mode == "percent" else None,
        texttemplate="%{z:.1f}%" if mode == "percent" else "%{z}",
        colorbar=dict(title=cb_title),
        hovertemplate="Conhece %{y} e %{x}<br>n=%{customdata[0]} · %{customdata[1]:.1f}%<br>Denominador=%{customdata[2]}<extra></extra>",
    ))
    fig.update_xaxes(title="Também conhece", type="category")
    fig.update_yaxes(title="Ferramenta base", type="category", autorange="reversed")
    fig = finish(fig, title)
    fig.update_layout(height=490, margin=dict(l=24, r=24, t=70, b=110))
    return fig


def purpose_overlap(frame, mode="percent", view="matrix"):
    title = "Sobreposição de finalidades de uso"
    if frame.empty:
        return empty(title)
    total = len(frame)

    if view == "combinations":
        combos = Counter(tuple(sorted(v)) for v in frame.purposes)
        top = combos.most_common(10)
        labels_list = [" + ".join(label(p) for p in combo) for combo, _ in top]
        counts = [c for _, c in top]
        percents = [100 * c / total for c in counts]
        x_vals = percents if mode == "percent" else counts
        fig = go.Figure(go.Bar(
            y=labels_list,
            x=x_vals,
            orientation="h",
            marker_color=PALETTE[0],
            text=[f"{p:.1f}%" if mode == "percent" else str(c) for c, p in zip(counts, percents)],
            textposition="outside",
            customdata=[[c, p, total] for c, p in zip(counts, percents)],
            hovertemplate="<b>%{y}</b><br>n=%{customdata[0]} · %{customdata[1]:.1f}%<br>Total no recorte=%{customdata[2]}<extra></extra>",
        ))
        max_x = max(x_vals + [1])
        fig.update_xaxes(
            title="% dos respondentes" if mode == "percent" else "Respondentes",
            ticksuffix="%" if mode == "percent" else "",
            range=[0, min(105, max_x * 1.2) if mode == "percent" else max_x * 1.2],
        )
        fig = finish(fig, title, horizontal=True)
        fig.update_layout(height=490, margin=dict(l=16, r=48, t=70, b=60))
        return fig

    labels = [label(p) for p in PURPOSES]
    sets = [set(v) for v in frame.purposes]
    values, custom = [], []
    for p_row in PURPOSES:
        row_n = sum(1 for s in sets if p_row in s)
        row_val, row_custom = [], []
        for p_col in PURPOSES:
            both = sum(1 for s in sets if p_row in s and p_col in s)
            pct = (100 * both / row_n) if row_n else 0.0
            row_val.append(pct if mode == "percent" else both)
            row_custom.append([both, pct, row_n])
        values.append(row_val)
        custom.append(row_custom)

    fig = go.Figure(go.Heatmap(
        x=labels, y=labels, z=values, customdata=custom,
        colorscale=[[0, "#ffffff"], [0.45, "#8caed6"], [1, "#0c3064"]],
        zmin=0, zmax=100 if mode == "percent" else None,
        texttemplate="%{z:.1f}%" if mode == "percent" else "%{z}",
        colorbar=dict(title="% da linha" if mode == "percent" else "n"),
        hovertemplate="Selecionou %{y} e %{x}<br>n=%{customdata[0]} · %{customdata[1]:.1f}%<br>Total na linha=%{customdata[2]}<extra></extra>",
    ))
    fig.update_xaxes(title="Também selecionou", type="category")
    fig.update_yaxes(title="Finalidade base", type="category", autorange="reversed")
    fig = finish(fig, title)
    fig.update_layout(height=490, margin=dict(l=24, r=24, t=70, b=110))
    return fig


def multidimensional_flow(frame, mode="percent", trajectory="faculty_level_policy"):
    trajectories = {
        "faculty_level_policy": (
            "Fluxo multidimensional: Faculdade → Nível de estudo → Política",
            [("faculty", "Faculdade", CATEGORIES["faculty"]),
             ("study_level", "Nível", CATEGORIES["study_level"]),
             ("policy", "Política", POLICIES)],
        ),
        "ethics_policy": (
            "Fluxo multidimensional: Apoio gramatical → Redação integral → Política",
            [("grammar_attitude", "Gramática", ATTITUDES),
             ("essay_attitude", "Redação", ATTITUDES),
             ("policy", "Política", POLICIES)],
        ),
        "confidence_ethics": (
            "Fluxo multidimensional: Confiança → Apoio gramatical → Redação integral",
            [("confidence", "Confiança", [1, 2, 3, 4, 5]),
             ("grammar_attitude", "Gramática", ATTITUDES),
             ("essay_attitude", "Redação", ATTITUDES)],
        ),
    }
    title, stages = trajectories.get(trajectory, trajectories["faculty_level_policy"])
    if frame.empty:
        return empty(title)

    node_labels, node_colors, node_index = [], [], {}
    stage_palettes = [
        ["#0c3064", "#2b5c8f", "#4d79b1", "#a80e18", "#718096", "#94a3b8"],
        ["#1e40af", "#3b82f6", "#64748b", "#ef4444", "#b91c1c", "#cbd5e1"],
        ["#0c3064", "#2b5c8f", "#4d79b1", "#ed1c24", "#a80e18", "#94a3b8"],
    ]

    for s_idx, (field, prefix, cats) in enumerate(stages):
        present = [c for c in cats if frame[field].eq(c).any()]
        pal = stage_palettes[s_idx % len(stage_palettes)]
        for c_idx, cat in enumerate(present):
            node_index[(s_idx, cat)] = len(node_labels)
            node_labels.append(f"{prefix}: {label(cat)}")
            node_colors.append(pal[c_idx % len(pal)])

    sources, targets, values = [], [], []
    for s_idx in range(len(stages) - 1):
        f1 = stages[s_idx][0]
        f2 = stages[s_idx + 1][0]
        pairs = frame.groupby([f1, f2], sort=False).size()
        for (v1, v2), count in pairs.items():
            if count > 0 and (s_idx, v1) in node_index and (s_idx + 1, v2) in node_index:
                sources.append(node_index[(s_idx, v1)])
                targets.append(node_index[(s_idx + 1, v2)])
                values.append(int(count))

    fig = go.Figure(go.Sankey(
        arrangement="snap",
        node=dict(
            pad=14,
            thickness=18,
            line=dict(color="#0c3064", width=0.5),
            label=node_labels,
            color=node_colors,
        ),
        link=dict(
            source=sources,
            target=targets,
            value=values,
            color="rgba(140, 174, 214, 0.35)",
            hovertemplate="%{source.label} → %{target.label}<br>n=%{value}<extra></extra>",
        ),
    ))
    fig = finish(fig, title)
    fig.update_layout(height=540, margin=dict(l=16, r=16, t=40, b=24))
    return fig


def confidence_ethics(frame, mode="percent", scenario="grammar_attitude"):
    scenario_lbl = "Apoio gramatical" if scenario == "grammar_attitude" else "Redação integral"
    title = f"Confiança na escrita × postura ética ({scenario_lbl})"
    if frame.empty:
        return empty(title)

    x_cats = [str(s) for s in range(1, 6)]
    fig = go.Figure()
    for att, color in zip(ATTITUDES, ATTITUDE_COLORS):
        y_vals, custom = [], []
        for score in range(1, 6):
            sub = frame[frame.confidence.eq(score)]
            n = len(sub)
            count = int(sub[scenario].eq(att).sum())
            pct = (100 * count / n) if n else 0.0
            y_vals.append(pct if mode == "percent" else count)
            custom.append([count, pct, n])
        fig.add_bar(
            name=label(att), x=x_cats, y=y_vals, marker_color=color,
            marker_line=dict(color="#0c3064", width=0.5),
            marker_pattern_shape="/" if att == "Other" else "",
            customdata=custom,
            hovertemplate=f"Confiança %{{x}} · {label(att)}<br>n=%{{customdata[0]}} · %{{customdata[1]:.1f}}%<br>Total no nível=%{{customdata[2]}}<extra></extra>",
        )
    fig.update_layout(barmode="stack")
    fig.update_xaxes(title="Confiança na escrita (1 = baixa; 5 = alta)", type="category")
    if mode == "percent":
        fig.update_yaxes(title="% dos respondentes no nível", ticksuffix="%", range=[0, 100])
    else:
        fig.update_yaxes(title="Respondentes")
    fig = finish(fig, title)
    fig.update_layout(height=460, margin=dict(l=16, r=24, t=70, b=110))
    return fig


def confidence_repertoire(frame, mode="percent"):
    title = "Confiança na escrita × repertório de ferramentas"
    if frame.empty:
        return empty(title)
    copy = frame.copy()
    copy["tool_count"] = _tool_count_series(copy)

    values, custom = [], []
    for tc in TOOL_CATEGORIES:
        row_val, row_custom = [], []
        for score in range(1, 6):
            sub = copy[copy.confidence.eq(score)]
            n = len(sub)
            count = int(sub.tool_count.eq(tc).sum())
            pct = (100 * count / n) if n else None
            row_val.append((pct if mode == "percent" else count) if n else None)
            row_custom.append([count, pct, n])
        values.append(row_val)
        custom.append(row_custom)

    fig = go.Figure(go.Heatmap(
        x=[str(s) for s in range(1, 6)], y=TOOL_CATEGORIES, z=values, customdata=custom,
        colorscale=[[0, "#ffffff"], [0.5, "#8caed6"], [1, "#0c3064"]],
        zmin=0, zmax=100 if mode == "percent" else None,
        texttemplate="%{z:.1f}%" if mode == "percent" else "%{z}",
        hoverongaps=False,
        colorbar=dict(title="% por confiança" if mode == "percent" else "n"),
        hovertemplate="Confiança %{x} · %{y} ferramenta(s)<br>n=%{customdata[0]} · %{customdata[1]:.1f}%<br>Total no nível=%{customdata[2]}<extra></extra>",
    ))
    fig.update_xaxes(title="Confiança na escrita (1 = baixa; 5 = alta)", type="category")
    fig.update_yaxes(title="Ferramentas conhecidas (0 a 4+)", type="category")
    fig = finish(fig, title)
    fig.update_layout(height=440)
    return fig


def confidence_policy(frame, mode="percent"):
    title = "Confiança na escrita × preferência de política institucional"
    if frame.empty:
        return empty(title)
    x_cats = [str(s) for s in range(1, 6)]
    fig = go.Figure()
    for idx, pol in enumerate(POLICIES):
        y_vals, custom = [], []
        for score in range(1, 6):
            sub = frame[frame.confidence.eq(score)]
            n = len(sub)
            count = int(sub.policy.eq(pol).sum())
            pct = (100 * count / n) if n else None
            y_vals.append((pct if mode == "percent" else count) if n else None)
            custom.append([count, pct, n])
        fig.add_trace(go.Scatter(
            x=x_cats, y=y_vals, name=label(pol),
            mode="lines+markers",
            line=dict(color=EXTENDED_PALETTE[idx % len(EXTENDED_PALETTE)], width=2.8),
            marker=dict(size=8),
            customdata=custom,
            hovertemplate=f"{label(pol)}<br>Confiança %{{x}}<br>n=%{{customdata[0]}} · %{{customdata[1]:.1f}}%<br>Total no nível=%{{customdata[2]}}<extra></extra>",
        ))
    fig.update_xaxes(title="Confiança na escrita (1 = baixa; 5 = alta)", type="category")
    fig.update_yaxes(
        title="% dentro do nível de confiança" if mode == "percent" else "Respondentes",
        ticksuffix="%" if mode == "percent" else "",
    )
    fig = finish(fig, title)
    fig.update_layout(height=470, margin=dict(l=16, r=24, t=70, b=120))
    return fig


def repertoire_ethics(frame, mode="percent", scenario="grammar_attitude"):
    scenario_lbl = "Apoio gramatical" if scenario == "grammar_attitude" else "Redação integral"
    title = f"Repertório de ferramentas × postura ética ({scenario_lbl})"
    if frame.empty:
        return empty(title)
    copy = frame.copy()
    copy["tool_count"] = _tool_count_series(copy)

    fig = go.Figure()
    for att, color in zip(ATTITUDES, ATTITUDE_COLORS):
        y_vals, custom = [], []
        for tc in TOOL_CATEGORIES:
            sub = copy[copy.tool_count.eq(tc)]
            n = len(sub)
            count = int(sub[scenario].eq(att).sum())
            pct = (100 * count / n) if n else 0.0
            y_vals.append(pct if mode == "percent" else count)
            custom.append([count, pct, n])
        fig.add_bar(
            name=label(att), x=TOOL_CATEGORIES, y=y_vals, marker_color=color,
            marker_line=dict(color="#0c3064", width=0.5),
            marker_pattern_shape="/" if att == "Other" else "",
            customdata=custom,
            hovertemplate=f"Repertório %{{x}} · {label(att)}<br>n=%{{customdata[0]}} · %{{customdata[1]:.1f}}%<br>Total no repertório=%{{customdata[2]}}<extra></extra>",
        )
    fig.update_layout(barmode="stack")
    fig.update_xaxes(title="Quantidade de ferramentas conhecidas (0 a 4+)", type="category")
    if mode == "percent":
        fig.update_yaxes(title="% dos respondentes no repertório", ticksuffix="%", range=[0, 100])
    else:
        fig.update_yaxes(title="Respondentes")
    fig = finish(fig, title)
    fig.update_layout(height=460, margin=dict(l=16, r=24, t=70, b=110))
    return fig


def repertoire_purposes(frame, mode="percent"):
    title = "Repertório de ferramentas × finalidades de uso"
    if frame.empty:
        return empty(title)
    copy = frame.copy()
    copy["tool_count"] = _tool_count_series(copy)
    y_labels = [label(p) for p in PURPOSES]

    values, custom = [], []
    for p in PURPOSES:
        row_val, row_custom = [], []
        for tc in TOOL_CATEGORIES:
            sub = copy[copy.tool_count.eq(tc)]
            n = len(sub)
            count = int(sub.purposes.map(lambda v: p in v).sum())
            pct = (100 * count / n) if n else None
            row_val.append((pct if mode == "percent" else count) if n else None)
            row_custom.append([count, pct, n])
        values.append(row_val)
        custom.append(row_custom)

    fig = go.Figure(go.Heatmap(
        x=TOOL_CATEGORIES, y=y_labels, z=values, customdata=custom,
        colorscale=[[0, "#ffffff"], [0.5, "#8caed6"], [1, "#0c3064"]],
        zmin=0, zmax=100 if mode == "percent" else None,
        texttemplate="%{z:.1f}%" if mode == "percent" else "%{z}",
        hoverongaps=False,
        colorbar=dict(title="% por repertório" if mode == "percent" else "n"),
        hovertemplate="Repertório %{x} · %{y}<br>n=%{customdata[0]} · %{customdata[1]:.1f}%<br>Total no repertório=%{customdata[2]}<extra></extra>",
    ))
    fig.update_xaxes(title="Quantidade de ferramentas conhecidas (0 a 4+)", type="category")
    fig.update_yaxes(title="Finalidade", autorange="reversed")
    fig = finish(fig, title)
    fig.update_layout(height=460)
    return fig


def purposes_ethics(frame, mode="percent"):
    title = "Finalidades de uso × aceitação ética (apoio gramatical vs. redação integral)"
    if frame.empty:
        return empty(title)
    rows = []
    for p in PURPOSES:
        sub = frame[frame.purposes.map(lambda v: p in v)]
        n = len(sub)
        if n == 0:
            continue
        gram_n = int(sub.grammar_attitude.isin(["Supportive", "Somewhat supportive"]).sum())
        essay_n = int(sub.essay_attitude.isin(["Supportive", "Somewhat supportive"]).sum())
        rows.append({
            "purpose": label(p),
            "n": n,
            "gram_n": gram_n,
            "gram_pct": 100 * gram_n / n,
            "essay_n": essay_n,
            "essay_pct": 100 * essay_n / n,
        })
    if not rows:
        return empty(title)

    rows.sort(key=lambda r: r["gram_pct"], reverse=True)
    y_labels = [r["purpose"] for r in rows]
    gram_vals = [r["gram_pct"] if mode == "percent" else r["gram_n"] for r in rows]
    essay_vals = [r["essay_pct"] if mode == "percent" else r["essay_n"] for r in rows]

    fig = go.Figure()
    for r, g_v, e_v in zip(rows, gram_vals, essay_vals):
        fig.add_trace(go.Scatter(
            x=[e_v, g_v], y=[r["purpose"], r["purpose"]],
            mode="lines", line=dict(color="#94a3b8", width=3),
            showlegend=False, hoverinfo="skip",
        ))
    fig.add_trace(go.Scatter(
        x=gram_vals, y=y_labels, mode="markers+text",
        name="Favorável ao apoio gramatical",
        marker=dict(color="#0c3064", size=14, line=dict(color="white", width=1.5)),
        text=[f"{v:.1f}%" if mode == "percent" else str(v) for v in gram_vals],
        textposition="top center",
        customdata=[[r["gram_n"], r["gram_pct"], r["n"], abs(r["gram_pct"] - r["essay_pct"])] for r in rows],
        hovertemplate="%{y}<br>Favorável ao apoio gramatical<br>n=%{customdata[0]} · %{customdata[1]:.1f}%<br>Gap: %{customdata[3]:.1f} p.p.<br>Total na finalidade=%{customdata[2]}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=essay_vals, y=y_labels, mode="markers+text",
        name="Favorável à redação integral",
        marker=dict(color="#ed1c24", size=14, line=dict(color="white", width=1.5)),
        text=[f"{v:.1f}%" if mode == "percent" else str(v) for v in essay_vals],
        textposition="bottom center",
        customdata=[[r["essay_n"], r["essay_pct"], r["n"], abs(r["gram_pct"] - r["essay_pct"])] for r in rows],
        hovertemplate="%{y}<br>Favorável à redação integral<br>n=%{customdata[0]} · %{customdata[1]:.1f}%<br>Gap: %{customdata[3]:.1f} p.p.<br>Total na finalidade=%{customdata[2]}<extra></extra>",
    ))
    if mode == "percent":
        fig.update_xaxes(range=[0, 105], title="% favoráveis ou parcialmente favoráveis", ticksuffix="%")
    else:
        max_v = max(gram_vals + essay_vals + [1])
        fig.update_xaxes(range=[0, max_v * 1.18], title="Respondentes favoráveis")
    fig = finish(fig, title, horizontal=True)
    fig.update_layout(height=470, margin=dict(l=16, r=36, t=70, b=90))
    return fig


def purposes_policy(frame, mode="percent"):
    title = "Finalidades de uso × preferência de política institucional"
    if frame.empty:
        return empty(title)
    x_labels = [label(p) for p in POLICIES]
    y_labels = [label(p) for p in PURPOSES]
    values, custom = [], []
    for p in PURPOSES:
        sub = frame[frame.purposes.map(lambda v: p in v)]
        n = len(sub)
        row_val, row_custom = [], []
        for pol in POLICIES:
            count = int(sub.policy.eq(pol).sum())
            pct = (100 * count / n) if n else None
            row_val.append((pct if mode == "percent" else count) if n else None)
            row_custom.append([count, pct, n])
        values.append(row_val)
        custom.append(row_custom)

    fig = go.Figure(go.Heatmap(
        x=x_labels, y=y_labels, z=values, customdata=custom,
        colorscale=[[0, "#ffffff"], [0.5, "#8caed6"], [1, "#0c3064"]],
        zmin=0, zmax=100 if mode == "percent" else None,
        texttemplate="%{z:.1f}%" if mode == "percent" else "%{z}",
        hoverongaps=False,
        colorbar=dict(title="% na finalidade" if mode == "percent" else "n"),
        hovertemplate="Finalidade: %{y}<br>Política: %{x}<br>n=%{customdata[0]} · %{customdata[1]:.1f}%<br>Total na finalidade=%{customdata[2]}<extra></extra>",
    ))
    fig.update_xaxes(title="Política institucional preferida", type="category")
    fig.update_yaxes(title="Finalidade de uso", autorange="reversed")
    fig = finish(fig, title)
    fig.update_layout(height=490, margin=dict(l=24, r=24, t=70, b=120))
    return fig


def demographics_confidence(frame, mode="percent", dimension="faculty"):
    dim_lbl = "Faculdade" if dimension == "faculty" else "Nível de estudo"
    title = f"{dim_lbl} × confiança na escrita acadêmica"
    if frame.empty:
        return empty(title)
    cats = CATEGORIES[dimension]
    present = [c for c in cats if frame[dimension].eq(c).any()]
    if not present:
        return empty(title)

    y_labels = [label(c) for c in present]
    values, custom = [], []
    for cat in present:
        sub = frame[frame[dimension].eq(cat)]
        n = len(sub)
        row_val, row_custom = [], []
        for score in range(1, 6):
            count = int(sub.confidence.eq(score).sum())
            pct = (100 * count / n) if n else None
            row_val.append((pct if mode == "percent" else count) if n else None)
            row_custom.append([count, pct, n])
        values.append(row_val)
        custom.append(row_custom)

    fig = go.Figure(go.Heatmap(
        x=[str(s) for s in range(1, 6)], y=y_labels, z=values, customdata=custom,
        colorscale=[[0, "#ffffff"], [0.5, "#8caed6"], [1, "#0c3064"]],
        zmin=0, zmax=100 if mode == "percent" else None,
        texttemplate="%{z:.1f}%" if mode == "percent" else "%{z}",
        hoverongaps=False,
        colorbar=dict(title="% no grupo" if mode == "percent" else "n"),
        hovertemplate=f"{dim_lbl}: %{{y}}<br>Confiança %{{x}}<br>n=%{{customdata[0]}} · %{{customdata[1]:.1f}}%<br>Total no grupo=%{{customdata[2]}}<extra></extra>",
    ))
    fig.update_xaxes(title="Confiança na escrita (1 = baixa; 5 = alta)", type="category")
    fig.update_yaxes(title=dim_lbl, autorange="reversed")
    fig = finish(fig, title)
    fig.update_layout(height=440)
    return fig
