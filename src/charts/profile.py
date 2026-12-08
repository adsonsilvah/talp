import plotly.graph_objects as go
from src.charts.common import PALETTE, bars, empty, finish
from src.datasets.schema import ACADEMIC, CATEGORIES, label
from src.processing.metrics import metrics


def confidence(frame, mode="percent", group=None):
    return bars(frame, "confidence", [1, 2, 3, 4, 5], "Como se distribui a confiança na escrita?", mode, group, horizontal=False, ordered=True)


def faculty(frame, mode="percent", group=None):
    return bars(frame, "faculty", CATEGORIES["faculty"], "Quem respondeu: faculdades", mode, group)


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


FACULTY_COLORS = {
    "Humanities and Social Sciences": "#2563EB",
    "Health and Life Sciences": "#10B981",
    "Science and Engineering": "#F59E0B",
    "Not sure": "#EF4444",
}


def filter_faculty_study_frame(frame, profile_filter="all", hide_unknown=False):
    filtered = frame
    if profile_filter == "conf_low":
        filtered = filtered[filtered.confidence.isin([1, 2])]
    elif profile_filter == "conf_mid":
        filtered = filtered[filtered.confidence.eq(3)]
    elif profile_filter == "conf_high":
        filtered = filtered[filtered.confidence.isin([4, 5])]
    elif profile_filter == "acad_yes":
        filtered = filtered[filtered.purposes.map(lambda v: ACADEMIC in v)]
    elif profile_filter == "acad_no":
        filtered = filtered[filtered.purposes.map(lambda v: ACADEMIC not in v)]
    if hide_unknown:
        filtered = filtered[filtered.faculty.ne("Not sure") & filtered.study_level.ne("Not sure")]
    return filtered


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


def faculty_study_level(
    frame,
    mode="percent",
    view="bar",
    hierarchy="level_fac",
    profile_filter="all",
    hide_unknown=False,
    *args,
    **kwargs,
):
    title = "Composição demográfica: nível de estudo × faculdade"
    filtered = filter_faculty_study_frame(frame, profile_filter=profile_filter, hide_unknown=hide_unknown)
    if filtered.empty:
        return empty(title)

    fac_order = [
        "Humanities and Social Sciences",
        "Health and Life Sciences",
        "Science and Engineering",
        "Not sure",
    ]
    level_order = [
        "Undergraduate",
        "Postgraduate - Taught",
        "Postgraduate - Research",
        "Foundation",
        "Not sure",
    ]

    if hierarchy == "level_fac":
        parent_col, child_col = "study_level", "faculty"
        parent_order, child_order = level_order, fac_order
        parent_axis_title, parent_singular = "Nível de estudo", "nível de estudo"
        child_colors = FACULTY_COLORS
    else:
        parent_col, child_col = "faculty", "study_level"
        parent_order, child_order = fac_order, level_order
        parent_axis_title, parent_singular = "Faculdade", "faculdade"
        child_colors = STUDY_LEVEL_COLORS

    present_parents = [p for p in parent_order if (filtered[parent_col] == p).any()]
    if not present_parents:
        present_parents = sorted(filtered[parent_col].unique())

    parent_totals = {p: int((filtered[parent_col] == p).sum()) for p in present_parents}
    max_parent_total = max(parent_totals.values() or [1])
    stacked = view == "stacked"

    fig = go.Figure()
    for idx, ch in enumerate(child_order):
        c_name = label(ch)
        x_vals, y_vals, texts, custom = [], [], [], []
        for par in present_parents:
            sub = filtered[filtered[parent_col] == par]
            n_par = len(sub)
            count = int((sub[child_col] == ch).sum())
            pct = 100 * count / n_par if n_par else 0
            x_vals.append(label(par))
            y_vals.append(pct if mode == "percent" else count)
            if stacked:
                visible = (pct >= 6.5) if mode == "percent" else (count >= max_parent_total * 0.065)
                if visible:
                    texts.append(f"{pct:.1f}%" if mode == "percent" else str(count))
                else:
                    texts.append("")
            else:
                if count > 0:
                    texts.append(f"{pct:.1f}%<br>({count})" if mode == "percent" else f"{count}<br>({pct:.1f}%)")
                else:
                    texts.append("")
            custom.append([count, pct, n_par, label(par), par, ch])

        if sum(c[0] for c in custom) > 0:
            fig.add_trace(go.Bar(
                x=x_vals,
                y=y_vals,
                name=c_name,
                orientation="v",
                marker_color=child_colors.get(ch, PALETTE[idx % len(PALETTE)]),
                text=texts,
                textposition="inside" if stacked else "outside",
                insidetextanchor="middle" if stacked else None,
                cliponaxis=False,
                textfont=dict(
                    size=11 if stacked else 10,
                    color="white" if stacked else "#0c3064",
                    family="Arial, sans-serif",
                ),
                customdata=custom,
                hovertemplate=(
                    "%{customdata[3]}<br>"
                    "<b>" + c_name + "</b><br>"
                    "Qtd estudantes: %{customdata[0]}<br>"
                    f"Proporção: %{{customdata[1]:.1f}}% do(a) {parent_singular}<br>"
                    f"Total no(a) {parent_singular}: %{{customdata[2]}}<extra></extra>"
                ),
            ))

    fig.update_layout(
        barmode="stack" if stacked else "group",
        height=520,
        legend=dict(orientation="h", yanchor="top", y=-0.18, x=0, title_text=""),
        margin=dict(l=16, r=32, t=70, b=90),
    )
    if fig.data:
        if mode == "percent":
            if stacked:
                fig.update_yaxes(range=[0, 105], title=f"% dos estudantes dentro de cada {parent_singular}", ticksuffix="%")
            else:
                max_y = max([row[1] for trace in fig.data for row in trace.customdata] or [80])
                fig.update_yaxes(range=[0, min(105, max_y * 1.25)], title=f"% dos estudantes dentro de cada {parent_singular}", ticksuffix="%")
        else:
            if stacked:
                fig.update_yaxes(range=[0, max_parent_total * 1.12], title="Qtd estudantes", ticksuffix="")
            else:
                max_y = max([row[0] for trace in fig.data for row in trace.customdata] or [800])
                fig.update_yaxes(range=[0, max_y * 1.25], title="Qtd estudantes", ticksuffix="")
    fig.update_xaxes(title=parent_axis_title)

    finish(fig, title, horizontal=False)
    return fig
