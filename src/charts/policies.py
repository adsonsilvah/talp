from src.charts.common import bars, empty, finish
from src.datasets.schema import POLICIES, label
import plotly.graph_objects as go

POLARITY_MAP = {
    "supportive": (["Supportive", "Somewhat supportive"], "Favorável", "favoráveis ou parcialmente favoráveis"),
    "unsupportive": (["Unsupportive", "Somewhat unsupportive"], "Contrário", "contrários ou parcialmente contrários"),
    "neutral": (["Neutral"], "Neutro", "neutros"),
}


def policies(frame, mode="percent", group=None):
    return bars(frame, "policy", POLICIES, "Quem deve definir as regras de uso?", mode, group)


def policy_integrity(frame, mode="percent", polarity="supportive", view="bar", *args, **kwargs):
    title = "Preferência de política × aceitação de uso (apoio gramatical vs. redação integral)"
    if frame.empty:
        return empty(title)
    target_vals, short_lbl, axis_lbl = POLARITY_MAP.get(polarity, POLARITY_MAP["supportive"])
    rows = []
    for pol in POLICIES:
        subset = frame[frame.policy.eq(pol)]
        n = len(subset)
        if n == 0:
            continue
        gram_n = int(subset.grammar_attitude.isin(target_vals).sum())
        essay_n = int(subset.essay_attitude.isin(target_vals).sum())
        rows.append({
            "policy": label(pol),
            "n": n,
            "gram_n": gram_n,
            "gram_pct": 100 * gram_n / n if n else 0,
            "essay_n": essay_n,
            "essay_pct": 100 * essay_n / n if n else 0,
        })
    if not rows:
        return empty(title)

    rows.sort(key=lambda r: r["gram_pct"], reverse=True)
    y_labels = [r["policy"] for r in rows]
    gram_vals = [r["gram_pct"] if mode == "percent" else r["gram_n"] for r in rows]
    essay_vals = [r["essay_pct"] if mode == "percent" else r["essay_n"] for r in rows]

    fig = go.Figure()
    if view == "dumbbell":
        for r, g_v, e_v in zip(rows, gram_vals, essay_vals):
            fig.add_trace(go.Scatter(
                x=[e_v, g_v],
                y=[r["policy"], r["policy"]],
                mode="lines",
                line=dict(color="#94a3b8", width=3),
                showlegend=False,
                hoverinfo="skip",
            ))
        fig.add_trace(go.Scatter(
            x=gram_vals, y=y_labels,
            mode="markers+text",
            name=f"{short_lbl} ao apoio gramatical",
            marker=dict(color="#0c3064", size=14, line=dict(color="white", width=1.5)),
            text=[f"{v:.1f}%" if mode == "percent" else str(v) for v in gram_vals],
            textposition="top center",
            customdata=[[r["gram_n"], r["gram_pct"], r["n"], abs(r["gram_pct"] - r["essay_pct"])] for r in rows],
            hovertemplate="%{y}<br>" + short_lbl + " (apoio gramatical)<br>Qtd estudantes: %{customdata[0]} · %{customdata[1]:.1f}%<br>Diferença (gap): %{customdata[3]:.1f} p.p.<br>Total na política=%{customdata[2]}<extra></extra>",
        ))
        fig.add_trace(go.Scatter(
            x=essay_vals, y=y_labels,
            mode="markers+text",
            name=f"{short_lbl} à redação integral",
            marker=dict(color="#ed1c24", size=14, line=dict(color="white", width=1.5)),
            text=[f"{v:.1f}%" if mode == "percent" else str(v) for v in essay_vals],
            textposition="bottom center",
            customdata=[[r["essay_n"], r["essay_pct"], r["n"], abs(r["gram_pct"] - r["essay_pct"])] for r in rows],
            hovertemplate="%{y}<br>" + short_lbl + " (redação integral)<br>Qtd estudantes: %{customdata[0]} · %{customdata[1]:.1f}%<br>Diferença (gap): %{customdata[3]:.1f} p.p.<br>Total na política=%{customdata[2]}<extra></extra>",
        ))
    else:
        fig.add_trace(go.Bar(
            y=y_labels,
            x=gram_vals,
            name=f"{short_lbl} ao apoio gramatical",
            orientation="h",
            marker_color="#0c3064",
            text=[f"{v:.1f}%" if mode == "percent" else str(v) for v in gram_vals],
            textposition="outside",
            customdata=[[r["gram_n"], r["gram_pct"], r["n"]] for r in rows],
            hovertemplate="%{y}<br>" + short_lbl + " ao apoio gramatical<br>Qtd estudantes: %{customdata[0]} · %{customdata[1]:.1f}%<br>Total na política=%{customdata[2]}<extra></extra>",
        ))
        fig.add_trace(go.Bar(
            y=y_labels,
            x=essay_vals,
            name=f"{short_lbl} à redação integral",
            orientation="h",
            marker_color="#ed1c24",
            text=[f"{v:.1f}%" if mode == "percent" else str(v) for v in essay_vals],
            textposition="outside",
            customdata=[[r["essay_n"], r["essay_pct"], r["n"]] for r in rows],
            hovertemplate="%{y}<br>" + short_lbl + " à redação integral<br>Qtd estudantes: %{customdata[0]} · %{customdata[1]:.1f}%<br>Total na política=%{customdata[2]}<extra></extra>",
        ))
        fig.update_layout(barmode="group")

    fig.update_layout(
        height=480,
        legend=dict(orientation="h", yanchor="top", y=-0.18, x=0, title_text=""),
        margin=dict(l=16, r=48, t=70, b=90),
    )
    if mode == "percent":
        fig.update_xaxes(range=[0, 105], title=f"% {axis_lbl} dentro de cada política", ticksuffix="%")
    else:
        max_v = max(gram_vals + essay_vals + [1])
        fig.update_xaxes(range=[0, max_v * 1.18], title=f"Respondentes ({axis_lbl})")

    finish(fig, title, horizontal=True)
    return fig
