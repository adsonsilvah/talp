import plotly.graph_objects as go
from src.charts.common import PALETTE, bars, empty, finish, groups
from src.datasets.schema import TOOLS, PURPOSES, ACADEMIC, label


def awareness(frame, mode="percent", group=None):
    return bars(frame, "awareness", TOOLS, "Quais ferramentas os estudantes conheciam?", mode, group, multi=True)


def purposes(frame, mode="percent", group=None):
    return bars(frame, "purposes", PURPOSES, "Para quais finalidades utilizaram ou consideraram utilizar?", mode, group, multi=True)


def confidence_academic(frame, mode="percent", target_purpose=ACADEMIC):
    if target_purpose == "all":
        title = "Confiança na escrita × todas as finalidades de uso"
    else:
        title = f"Confiança na escrita × finalidade: {label(target_purpose)}"
    if frame.empty:
        return empty(title)

    if target_purpose == "all":
        y_labels = [label(p) for p in PURPOSES]
        values, custom = [], []
        for p in PURPOSES:
            row_val, row_custom = [], []
            for score in range(1, 6):
                subset = frame[frame.confidence.eq(score)]
                n = len(subset)
                count = int(subset.purposes.map(lambda v: p in v).sum())
                pct = 100 * count / n if n else None
                row_val.append((pct if mode == "percent" else count) if n else None)
                row_custom.append([count, pct, n])
            values.append(row_val)
            custom.append(row_custom)
        fig = go.Figure(go.Heatmap(
            x=[str(x) for x in range(1, 6)], y=y_labels, z=values, customdata=custom,
            colorscale=[[0, "#ffffff"], [0.5, "#8caed6"], [1, "#0c3064"]],
            zmin=0, zmax=100 if mode == "percent" else None,
            texttemplate="%{z:.1f}%" if mode == "percent" else "%{z}",
            hoverongaps=False,
            colorbar=dict(title="% por nível" if mode == "percent" else "Qtd estudantes"),
            hovertemplate="Confiança %{x} · %{y}<br>Qtd estudantes: %{customdata[0]} · %{customdata[1]:.1f}%<br>Denominador deste nível=%{customdata[2]}<extra></extra>",
        ))
        fig.update_xaxes(title="Confiança na escrita (1 = baixa; 5 = alta)", type="category")
        fig.update_yaxes(title="Finalidade", autorange="reversed")
        fig = finish(fig, title)
        fig.update_layout(height=470)
        return fig

    values, custom = [[], []], [[], []]
    for score in range(1, 6):
        subset = frame[frame.confidence.eq(score)]
        n = len(subset)
        selected = int(subset.purposes.map(lambda v: target_purpose in v).sum())
        for row, count in enumerate((selected, n - selected)):
            pct = 100 * count / n if n else None
            values[row].append((pct if mode == "percent" else count) if n else None)
            custom[row].append([count, pct, n])
    fig = go.Figure(go.Heatmap(
        x=[str(x) for x in range(1, 6)], y=["Selecionou", "Não selecionou"], z=values, customdata=custom,
        colorscale=[[0, "#ffffff"], [.5, "#8caed6"], [1, "#0c3064"]], zmin=0, zmax=100 if mode == "percent" else None,
        texttemplate="%{z:.1f}%" if mode == "percent" else "%{z}", hoverongaps=False,
        colorbar=dict(title="% por nível" if mode == "percent" else "Qtd estudantes"),
        hovertemplate="Confiança %{x} · %{y}<br>Qtd estudantes: %{customdata[0]} · %{customdata[1]:.1f}%<br>Denominador deste nível=%{customdata[2]}<extra></extra>",
    ))
    fig.update_xaxes(title="Confiança na escrita (1 = baixa; 5 = alta)", type="category")
    fig.update_yaxes(title=f"Finalidade: {label(target_purpose)}")
    return finish(fig, title)


def tools_academic(frame, mode="percent", target_purpose=ACADEMIC):
    purpose_lbl = label(target_purpose)
    title = f"Conhecimento da ferramenta × conversão ({purpose_lbl})"
    if frame.empty:
        return empty(title)
    total = len(frame)
    rows = []
    for tool in TOOLS:
        if tool == "None of the above":
            continue
        subset = frame[frame.awareness.map(lambda v: tool in v)]
        n_known = len(subset)
        if not n_known:
            continue
        n_target = int(subset.purposes.map(lambda v: target_purpose in v).sum())
        rows.append({
            "tool": label(tool),
            "known_n": n_known,
            "known_pct": 100 * n_known / total,
            "target_n": n_target,
            "target_pct": 100 * n_target / n_known,
            "total": total,
        })
    if not rows:
        return empty(title)

    x_vals = [r["known_pct"] if mode == "percent" else r["known_n"] for r in rows]
    y_vals = [r["target_pct"] if mode == "percent" else r["target_n"] for r in rows]

    fig = go.Figure(go.Scatter(
        x=x_vals,
        y=y_vals,
        mode="markers",
        text=[r["tool"] for r in rows],
        marker=dict(
            size=14,
            color=PALETTE[0],
            opacity=0.88,
            line=dict(color=PALETTE[1], width=2),
        ),
        customdata=[[r["known_n"], r["known_pct"], r["target_n"], r["target_pct"], r["total"]] for r in rows],
        hovertemplate=(
            "<b>%{text}</b><br>"
            "Conhecem a ferramenta · Qtd estudantes: %{customdata[0]} (%{customdata[1]:.1f}% do total=%{customdata[4]})<br>"
            f"Finalidade {purpose_lbl} · Qtd estudantes: %{{customdata[2]}} (%{{customdata[3]:.1f}}% dos que conhecem)<extra></extra>"
        ),
    ))

    # Posicionamento sem sobreposição para rótulos de pontos próximos
    x_span = (max(x_vals) - min(x_vals)) or 1
    y_span = (max(y_vals) - min(y_vals)) or 1
    indexed = sorted(range(len(rows)), key=lambda i: (x_vals[i], -y_vals[i]))
    placed = []
    for i in indexed:
        xi, yi = x_vals[i], y_vals[i]
        nearby = [
            j for j in placed
            if abs(xi - x_vals[j]) / x_span < 0.09 and abs(yi - y_vals[j]) / y_span < 0.25
        ]
        if (xi / x_span) < 0.08:
            ay = 14 * len(nearby) if nearby else 0
            fig.add_annotation(
                x=xi,
                y=yi,
                text=rows[i]["tool"],
                showarrow=True,
                arrowhead=0,
                arrowcolor="#94a3b8",
                arrowwidth=1,
                ax=22,
                ay=ay,
                xanchor="left",
                yanchor="middle",
                font=dict(size=12, color="#0c3064"),
                bgcolor="rgba(255,255,255,0.82)",
            )
        else:
            below_left_cluster = (xi / x_span) < 0.22 and any(
                (x_vals[j] / x_span) < 0.08 and y_vals[j] >= yi
                for j in placed
            )
            fig.add_annotation(
                x=xi,
                y=yi,
                text=rows[i]["tool"],
                showarrow=False,
                yshift=-14 if below_left_cluster else 14,
                xanchor="right" if (mode == "percent" and xi > 84) else "center",
                yanchor="top" if below_left_cluster else "bottom",
                font=dict(size=12, color="#0c3064"),
                bgcolor="rgba(255,255,255,0.82)",
            )
        placed.append(i)

    max_y = max(y_vals + [1])
    if mode == "percent":
        y_top = min(108, max(50, max_y * 1.35))
        fig.update_xaxes(title="Conhecimento da ferramenta (% do recorte)", ticksuffix="%", range=[-6, 105])
        fig.update_yaxes(title="Conversão (% dos que conhecem)", ticksuffix="%", range=[-5, y_top])
    else:
        max_x = max(x_vals + [1])
        fig.update_xaxes(title="Estudantes que conhecem a ferramenta (Qtd estudantes)", range=[-max_x * 0.08, max_x * 1.15])
        fig.update_yaxes(title="Estudantes na finalidade (Qtd estudantes)", range=[-max_y * 0.08, max_y * 1.3])
    return finish(fig, title)


REPERTOIRE_GROUP_PALETTE = ["#2563EB", "#EF4444", "#10B981", "#F59E0B", "#8B5CF6"]


def repertoire(frame, mode="percent", group=None):
    title = "Repertório: número de ferramentas conhecidas por estudante"
    if frame.empty:
        return empty(title)
    copy = frame.copy()
    copy["tool_count"] = copy.awareness.map(
        lambda v: "4+" if sum(1 for x in v if x != "None of the above") >= 4 else str(sum(1 for x in v if x != "None of the above"))
    )
    categories = ["0", "1", "2", "3", "4+"]
    grouped = groups(copy, group)
    if not grouped:
        return empty(title, "Nenhum grupo com pelo menos 30 respostas neste recorte.")
    fig = go.Figure()
    for idx, (group_label, subset) in enumerate(grouped):
        n = len(subset)
        counts = [int(subset.tool_count.eq(cat).sum()) for cat in categories]
        percents = [100 * c / n for c in counts]
        y_vals = percents if mode == "percent" else counts
        color = REPERTOIRE_GROUP_PALETTE[idx % len(REPERTOIRE_GROUP_PALETTE)] if group else PALETTE[0]
        trace_name = f"Confiança {group_label}" if group == "confidence" else group_label
        fig.add_trace(go.Scatter(
            x=categories,
            y=y_vals,
            name=trace_name,
            mode="lines+markers+text" if not group else "lines+markers",
            line=dict(color=color, width=3),
            marker=dict(size=10, color=color, line=dict(color="white", width=1.5)),
            fill="tozeroy" if not group else "none",
            fillcolor="rgba(12, 48, 100, 0.12)" if not group else None,
            text=[f"{p:.1f}%" if mode == "percent" else str(c) for c, p in zip(counts, percents)] if not group else None,
            textposition="top center",
            customdata=[[c, p, n, trace_name] for c, p in zip(counts, percents)],
            hovertemplate=(
                (
                    "%{customdata[3]}: <b>%{customdata[1]:.1f}%</b> (Qtd estudantes: %{customdata[0]} de %{customdata[2]})<extra></extra>"
                    if mode == "percent"
                    else "%{customdata[3]}: <b>Qtd estudantes: %{customdata[0]}</b> (%{customdata[1]:.1f}% de %{customdata[2]})<extra></extra>"
                )
                if group
                else "Ferramentas conhecidas: %{x}<br>%{customdata[3]}<br>Qtd estudantes: %{customdata[0]} · %{customdata[1]:.1f}%<br>Denominador=%{customdata[2]}<extra></extra>"
            ),
        ))
    max_y = max((max(trace.y) for trace in fig.data if len(trace.y)), default=1)
    fig.update_xaxes(title="Quantidade de ferramentas conhecidas (0 a 4+)", type="category", range=[-0.35, 4.35])
    fig.update_yaxes(
        title="% dos respondentes" if mode == "percent" else "Qtd estudantes",
        ticksuffix="%" if mode == "percent" else "",
        range=[0, max_y * 1.22 if max_y else 10],
    )
    finish(fig, title)
    fig.update_layout(
        showlegend=bool(group),
        hovermode="x unified" if group else "closest",
    )
    return fig
