import plotly.graph_objects as go
from src.charts.common import PALETTE, bars, empty, finish
from src.datasets.schema import CATEGORIES, label
from src.processing.metrics import metrics


def confidence(frame, mode="percent", group=None):
    return bars(frame, "confidence", [1, 2, 3, 4, 5], "Como se distribui a confiança na escrita?", mode, group, horizontal=False, ordered=True)


def faculty(frame, mode="percent", group=None):
    return bars(frame, "faculty", CATEGORIES["faculty"], "Quem respondeu: áreas", mode, group)


STUDY_LEVEL_COLORS = {
    "Undergraduate": "#2563EB",
    "Postgraduate - Taught": "#10B981",
    "Postgraduate - Research": "#F59E0B",
    "Foundation": "#8B5CF6",
    "Not sure": "#EF4444",
}


def study_level(frame, mode="percent", group=None):
    title = "Quem respondeu: níveis de estudo"
    if frame.empty:
        return empty(title)
    if group:
        return bars(frame, "study_level", CATEGORIES["study_level"], title, mode, group)
    total = len(frame)
    labels_list, counts, percents, colors_list = [], [], [], []
    for idx, opt in enumerate(CATEGORIES["study_level"]):
        c = int(frame.study_level.eq(opt).sum())
        labels_list.append(label(opt))
        counts.append(c)
        percents.append(100 * c / total)
        colors_list.append(STUDY_LEVEL_COLORS.get(opt, PALETTE[idx % len(PALETTE)]))
    fig = go.Figure(go.Pie(
        labels=labels_list,
        values=percents if mode == "percent" else counts,
        hole=0.55,
        sort=True,
        marker=dict(colors=colors_list, line=dict(color="white", width=2)),
        textinfo="label+percent" if mode == "percent" else "label+value",
        textposition="outside",
        customdata=list(zip(counts, percents, [total] * len(counts))),
        hovertemplate="%{label}<br>Qtd estudantes: %{customdata[0]} · %{customdata[1]:.1f}%<br>Denominador=%{customdata[2]}<extra></extra>",
    ))
    finish(fig, title)
    fig.update_layout(showlegend=True, margin=dict(l=24, r=24, t=70, b=95))
    return fig


PROFILE_OPTIONS = [
    {"label": "Graduação", "value": "study_level:Undergraduate"},
    {"label": "Pós-graduação (disciplinas)", "value": "study_level:Postgraduate - Taught"},
    {"label": "Pós-graduação (pesquisa)", "value": "study_level:Postgraduate - Research"},
    {"label": "Preparatório (Foundation)", "value": "study_level:Foundation"},
    {"label": "Não identificado", "value": "study_level:Not sure"},
]

PROFILE_LABELS = {opt["value"]: opt["label"] for opt in PROFILE_OPTIONS}
DEFAULT_PROFILE_A = "study_level:Undergraduate"
DEFAULT_PROFILE_B = "study_level:Postgraduate - Research"


def _slice_profile(frame, profile_key):
    if not profile_key or profile_key == "all":
        return frame
    kind, _, val = profile_key.partition(":")
    if kind == "faculty":
        return frame[frame.faculty.eq(val)]
    if kind == "study_level":
        return frame[frame.study_level.eq(val)]
    if kind == "confidence":
        if val == "low":
            return frame[frame.confidence.isin([1, 2])]
        if val == "mid":
            return frame[frame.confidence.eq(3)]
        if val == "high":
            return frame[frame.confidence.isin([4, 5])]
    return frame


def profile_comparison(
    frame,
    mode="percent",
    profile_a=DEFAULT_PROFILE_A,
    profile_b=DEFAULT_PROFILE_B,
):
    title = "Comparação direta entre perfis (Perfil A × Perfil B)"
    if frame.empty:
        return empty(title)

    sub_a = _slice_profile(frame, profile_a)
    sub_b = _slice_profile(frame, profile_b)
    if sub_a.empty or sub_b.empty:
        return empty(title)

    metrics_a = metrics(sub_a)
    metrics_b = metrics(sub_b)
    indicators = list(metrics_a.keys())

    name_a = PROFILE_LABELS.get(profile_a, str(profile_a))
    name_b = PROFILE_LABELS.get(profile_b, str(profile_b))
    n_a, n_b = len(sub_a), len(sub_b)
    legend_a = f"Perfil A — {name_a} (Qtd estudantes: {n_a:,})".replace(",", ".")
    legend_b = f"Perfil B — {name_b} (Qtd estudantes: {n_b:,})".replace(",", ".")

    vals_a = [metrics_a[k]["percent"] if mode == "percent" else metrics_a[k]["count"] for k in indicators]
    vals_b = [metrics_b[k]["percent"] if mode == "percent" else metrics_b[k]["count"] for k in indicators]

    custom_a = [
        [
            metrics_a[k]["count"],
            metrics_a[k]["percent"],
            n_a,
            metrics_b[k]["percent"] - metrics_a[k]["percent"],
            name_a,
        ]
        for k in indicators
    ]
    custom_b = [
        [
            metrics_b[k]["count"],
            metrics_b[k]["percent"],
            n_b,
            metrics_b[k]["percent"] - metrics_a[k]["percent"],
            name_b,
        ]
        for k in indicators
    ]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=indicators,
        x=vals_a,
        name=legend_a,
        orientation="h",
        marker_color="#2563EB",
        text=[f"{v:.1f}%" if mode == "percent" else str(v) for v in vals_a],
        textposition="outside",
        cliponaxis=False,
        textfont=dict(size=12, color="#0c3064", family="Arial, sans-serif"),
        customdata=custom_a,
        hovertemplate=(
            "<b>%{y}</b><br>"
            "Perfil A (%{customdata[4]}): <b>%{customdata[1]:.1f}%</b><br>"
            "Qtd estudantes: %{customdata[0]} de %{customdata[2]}<br>"
            "Diferença (B − A): %{customdata[3]:+.1f} p.p.<extra></extra>"
        ),
    ))
    fig.add_trace(go.Bar(
        y=indicators,
        x=vals_b,
        name=legend_b,
        orientation="h",
        marker_color="#F97316",
        text=[f"{v:.1f}%" if mode == "percent" else str(v) for v in vals_b],
        textposition="outside",
        cliponaxis=False,
        textfont=dict(size=12, color="#0c3064", family="Arial, sans-serif"),
        customdata=custom_b,
        hovertemplate=(
            "<b>%{y}</b><br>"
            "Perfil B (%{customdata[4]}): <b>%{customdata[1]:.1f}%</b><br>"
            "Qtd estudantes: %{customdata[0]} de %{customdata[2]}<br>"
            "Diferença (B − A): %{customdata[3]:+.1f} p.p.<extra></extra>"
        ),
    ))

    fig.update_layout(
        barmode="group",
        bargap=0.25,
        bargroupgap=0.1,
        height=470,
        legend=dict(orientation="h", yanchor="top", y=-0.20, x=0, title_text=""),
        margin=dict(l=16, r=52, t=70, b=105),
    )
    if mode == "percent":
        fig.update_xaxes(range=[0, 108], title="% dos estudantes de cada perfil", ticksuffix="%")
    else:
        max_v = max(vals_a + vals_b + [1])
        fig.update_xaxes(range=[0, max_v * 1.18], title="Qtd estudantes", ticksuffix="")

    finish(fig, title, horizontal=True)
    return fig
