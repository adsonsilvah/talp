"""Dashboard dividido entre Visualizações Estáticas e Visualizações Interativas."""
import os
from functools import lru_cache
from dash import Dash, Input, MATCH, Output, ctx, dcc, html
from src.config import ROOT, TITLE
from src.datasets.registry import available_datasets, get_dataset
from src.charts import profile, awareness, academic_integrity, policies
from pages.dashboard import (
    build_static_figure,
    render_interactive,
    render_static,
)


@lru_cache(maxsize=4)
def dataset_frame(key):
    return get_dataset(key).loader()


def _default_dataset_id():
    return next(iter(available_datasets()))


app = Dash(
    __name__,
    assets_folder=str(ROOT / "assets"),
    title=TITLE,
    update_title="Atualizando…",
    suppress_callback_exceptions=True,
)
server = app.server


def layout():
    datasets = available_datasets()
    if not datasets:
        return html.Main(html.H1("Base processada não encontrada"))
    return html.Main([
        html.Header(html.H1(TITLE), className="dashboard-header"),
        dcc.Tabs(
            id="dashboard-tabs",
            value="static",
            className="dashboard-tabs",
            children=[
                dcc.Tab(
                    label="Visualizações Estáticas",
                    value="static",
                    className="dashboard-tab",
                    selected_className="dashboard-tab dashboard-tab--selected",
                ),
                dcc.Tab(
                    label="Visualizações Interativas",
                    value="interactive",
                    className="dashboard-tab",
                    selected_className="dashboard-tab dashboard-tab--selected",
                ),
            ],
        ),
        dcc.Loading(html.Div(id="dashboard-content"), type="circle", color="#0c3064"),
    ], className="dashboard")


app.layout = layout


def _strip_title(figure):
    figure.update_layout(title_text=None, margin_t=25)
    return figure


@app.callback(
    Output("dashboard-content", "children"),
    Input("dashboard-tabs", "value"),
)
def render_dashboard(tab):
    dataset_id = _default_dataset_id()
    dataset = get_dataset(dataset_id)
    frame = dataset_frame(dataset_id)
    if tab == "static":
        return render_static(frame, dataset, mode="percent")
    return render_interactive(frame, dataset, mode="percent", group=None)


@app.callback(
    Output("graph-profile-comparison", "figure"),
    Input("ctrl-profile-a", "value"),
    Input("ctrl-profile-b", "value"),
    prevent_initial_call=True,
)
def update_profile_comparison(profile_a=profile.DEFAULT_PROFILE_A, profile_b=profile.DEFAULT_PROFILE_B):
    frame = dataset_frame(_default_dataset_id())
    return _strip_title(
        profile.profile_comparison(
            frame,
            mode="percent",
            profile_a=profile_a or profile.DEFAULT_PROFILE_A,
            profile_b=profile_b or profile.DEFAULT_PROFILE_B,
        )
    )


@app.callback(
    Output("graph-tools-academic", "figure"),
    Input("ctrl-tools-purpose", "value"),
    prevent_initial_call=True,
)
def update_tools_academic(target_purpose):
    frame = dataset_frame(_default_dataset_id())
    return _strip_title(awareness.tools_academic(frame, "percent", target_purpose=target_purpose))


@app.callback(
    Output("graph-repertoire", "figure"),
    Input("ctrl-repertoire-group", "value"),
    prevent_initial_call=True,
)
def update_repertoire(group):
    active_group = None if group in (None, "", "none") else group
    frame = dataset_frame(_default_dataset_id())
    return _strip_title(awareness.repertoire(frame, "count", group=active_group))


@app.callback(
    Output("graph-attitude-slope", "figure"),
    Input("ctrl-slope-group", "value"),
    Input("ctrl-slope-polarity", "value"),
    prevent_initial_call=True,
)
def update_attitude_slope(group="faculty", polarity="supportive"):
    frame = dataset_frame(_default_dataset_id())
    return _strip_title(
        academic_integrity.attitude_slope(
            frame,
            mode="percent",
            group=group or "faculty",
            polarity=polarity or "supportive",
        )
    )


@app.callback(
    Output("graph-policy-integrity", "figure"),
    Input("ctrl-policy-polarity", "value"),
    Input("ctrl-policy-view", "value"),
    prevent_initial_call=True,
)
def update_policy_integrity(polarity, view):
    frame = dataset_frame(_default_dataset_id())
    return _strip_title(policies.policy_integrity(frame, "percent", polarity=polarity, view=view))


@app.callback(
    Output({"type": "static-graph", "chart": MATCH}, "figure"),
    Input({"type": "static-mode", "chart": MATCH}, "value"),
    prevent_initial_call=True,
)
def update_static_chart(mode):
    chart_key = ctx.triggered_id["chart"]
    frame = dataset_frame(_default_dataset_id())
    return build_static_figure(chart_key, frame, mode)


@server.get("/healthz")
def health():
    available = available_datasets()
    if not available:
        return {"status": "error", "reason": "processed dataset unavailable"}, 503
    for key in available:
        dataset_frame(key)
    return {"status": "ok", "datasets": list(available)}


if __name__ == "__main__":
    app.run(host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "8050")), debug=False)
