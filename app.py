"""Dashboard dividido entre Visualizações Estáticas e Visualizações Interativas."""
import os
from functools import lru_cache
from dash import Dash, Input, Output, State, dcc, html
from src.config import ROOT, TITLE
from src.datasets.registry import available_datasets, get_dataset
from src.processing.metrics import apply_filters
from src.components.filters import filters, filter_options, kpi_strip
from src.charts import profile, awareness, academic_integrity, policies, interactive
from pages.dashboard import render_static, render_interactive


@lru_cache(maxsize=4)
def dataset_frame(key):
    return get_dataset(key).loader()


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
    frame = dataset_frame(next(iter(datasets)))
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
        html.Div(
            id="interactive-toolbar",
            style={"display": "none"},
            children=[
                filters(frame),
                html.Div(id="kpi-strip-container"),
            ],
        ),
        dcc.Loading(html.Div(id="dashboard-content"), type="circle", color="#0c3064"),
    ], className="dashboard")


app.layout = layout


def _filtered_frame(dataset_id, faculties=None, levels=None, confidence=None):
    return apply_filters(
        dataset_frame(dataset_id),
        faculties=faculties,
        levels=levels,
        confidence=confidence,
    )


def _strip_title(figure):
    figure.update_layout(title_text=None, margin_t=25)
    return figure


@app.callback(
    Output("interactive-toolbar", "style"),
    Input("dashboard-tabs", "value"),
)
def toggle_interactive_toolbar(tab):
    if tab == "interactive":
        return {"display": "block"}
    return {"display": "none"}


@app.callback(
    Output("faculty", "options"),
    Output("faculty", "value"),
    Output("study-level", "options"),
    Output("study-level", "value"),
    Output("confidence", "options"),
    Output("confidence", "value"),
    Output("mode", "value"),
    Output("group", "value"),
    Input("dataset", "value"),
    Input("reset", "n_clicks"),
)
def reset_filters(dataset_id, clicks):
    frame = dataset_frame(dataset_id)
    return (
        filter_options(frame, "faculty"), [],
        filter_options(frame, "study_level"), [],
        filter_options(frame, "confidence"), [],
        "percent",
        "none",
    )


@app.callback(
    Output("kpi-strip-container", "children"),
    Input("dataset", "value"),
    Input("faculty", "value"),
    Input("study-level", "value"),
    Input("confidence", "value"),
)
def render_kpis(dataset_id, faculties=None, levels=None, confidence=None):
    full = dataset_frame(dataset_id)
    filtered = apply_filters(full, faculties=faculties, levels=levels, confidence=confidence)
    return kpi_strip(filtered, len(full))


@app.callback(
    Output("dashboard-content", "children"),
    Input("dashboard-tabs", "value"),
    Input("dataset", "value"),
    Input("faculty", "value"),
    Input("study-level", "value"),
    Input("confidence", "value"),
    Input("mode", "value"),
    Input("group", "value"),
)
def render_dashboard(tab, dataset_id, faculties=None, levels=None, confidence=None, mode="percent", group="none"):
    dataset = get_dataset(dataset_id)
    if tab == "static":
        return render_static(dataset_frame(dataset_id), dataset, mode="percent")
    frame = _filtered_frame(dataset_id, faculties=faculties, levels=levels, confidence=confidence)
    return render_interactive(frame, dataset, mode=mode, group=group)


GLOBAL_STATES = [
    State("dataset", "value"),
    State("faculty", "value"),
    State("study-level", "value"),
    State("confidence", "value"),
    State("mode", "value"),
]


@app.callback(
    Output("graph-faculty-study-level", "figure"),
    Input("ctrl-faculty-level-view", "value"),
    *GLOBAL_STATES,
    prevent_initial_call=True,
)
def update_faculty_study_level(view, dataset_id, faculties, levels, confidence, mode):
    frame = _filtered_frame(dataset_id, faculties, levels, confidence)
    return _strip_title(profile.faculty_study_level(frame, mode, view=view))


@app.callback(
    Output("graph-tools-academic", "figure"),
    Input("ctrl-tools-purpose", "value"),
    *GLOBAL_STATES,
    prevent_initial_call=True,
)
def update_tools_academic(target_purpose, dataset_id, faculties, levels, confidence, mode):
    frame = _filtered_frame(dataset_id, faculties, levels, confidence)
    return _strip_title(awareness.tools_academic(frame, mode, target_purpose=target_purpose))


@app.callback(
    Output("graph-confidence-academic", "figure"),
    Input("ctrl-confidence-purpose", "value"),
    *GLOBAL_STATES,
    prevent_initial_call=True,
)
def update_confidence_academic(target_purpose, dataset_id, faculties, levels, confidence, mode):
    frame = _filtered_frame(dataset_id, faculties, levels, confidence)
    return _strip_title(awareness.confidence_academic(frame, mode, target_purpose=target_purpose))


@app.callback(
    Output("graph-attitude-matrix", "figure"),
    Input("ctrl-attitude-view", "value"),
    *GLOBAL_STATES,
    prevent_initial_call=True,
)
def update_attitude_matrix(view, dataset_id, faculties, levels, confidence, mode):
    frame = _filtered_frame(dataset_id, faculties, levels, confidence)
    return _strip_title(academic_integrity.attitude_matrix(frame, mode, view=view))


@app.callback(
    Output("graph-policy-integrity", "figure"),
    Input("ctrl-policy-polarity", "value"),
    Input("ctrl-policy-view", "value"),
    *GLOBAL_STATES,
    prevent_initial_call=True,
)
def update_policy_integrity(polarity, view, dataset_id, faculties, levels, confidence, mode):
    frame = _filtered_frame(dataset_id, faculties, levels, confidence)
    return _strip_title(policies.policy_integrity(frame, mode, polarity=polarity, view=view))


@app.callback(
    Output("graph-multidimensional-flow", "figure"),
    Input("ctrl-flow-trajectory", "value"),
    *GLOBAL_STATES,
    prevent_initial_call=True,
)
def update_multidimensional_flow(trajectory, dataset_id, faculties, levels, confidence, mode):
    frame = _filtered_frame(dataset_id, faculties, levels, confidence)
    return _strip_title(interactive.multidimensional_flow(frame, mode, trajectory=trajectory))


@app.callback(
    Output("graph-tool-cooccurrence", "figure"),
    Input("ctrl-tool-cooc-metric", "value"),
    *GLOBAL_STATES,
    prevent_initial_call=True,
)
def update_tool_cooccurrence(metric, dataset_id, faculties, levels, confidence, mode):
    frame = _filtered_frame(dataset_id, faculties, levels, confidence)
    return _strip_title(interactive.tool_cooccurrence(frame, mode, metric=metric))


@app.callback(
    Output("graph-purpose-overlap", "figure"),
    Input("ctrl-purpose-overlap-view", "value"),
    *GLOBAL_STATES,
    prevent_initial_call=True,
)
def update_purpose_overlap(view, dataset_id, faculties, levels, confidence, mode):
    frame = _filtered_frame(dataset_id, faculties, levels, confidence)
    return _strip_title(interactive.purpose_overlap(frame, mode, view=view))


@app.callback(
    Output("graph-demo-confidence", "figure"),
    Input("ctrl-demo-conf-dim", "value"),
    *GLOBAL_STATES,
    prevent_initial_call=True,
)
def update_demo_confidence(dimension, dataset_id, faculties, levels, confidence, mode):
    frame = _filtered_frame(dataset_id, faculties, levels, confidence)
    return _strip_title(interactive.demographics_confidence(frame, mode, dimension=dimension))


@app.callback(
    Output("graph-confidence-ethics", "figure"),
    Input("ctrl-conf-ethics-scenario", "value"),
    *GLOBAL_STATES,
    prevent_initial_call=True,
)
def update_confidence_ethics(scenario, dataset_id, faculties, levels, confidence, mode):
    frame = _filtered_frame(dataset_id, faculties, levels, confidence)
    return _strip_title(interactive.confidence_ethics(frame, mode, scenario=scenario))


@app.callback(
    Output("graph-repertoire-ethics", "figure"),
    Input("ctrl-rep-ethics-scenario", "value"),
    *GLOBAL_STATES,
    prevent_initial_call=True,
)
def update_repertoire_ethics(scenario, dataset_id, faculties, levels, confidence, mode):
    frame = _filtered_frame(dataset_id, faculties, levels, confidence)
    return _strip_title(interactive.repertoire_ethics(frame, mode, scenario=scenario))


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
