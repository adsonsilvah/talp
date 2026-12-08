from dash import dcc, html

GRAPH_CONFIG = {
    "displaylogo": False,
    "locale": "pt-BR",
    "locales": {
        "pt-BR": {
            "dictionary": {
                "Download plot as a PNG": "Baixar gráfico em PNG",
                "Zoom": "Ampliar",
                "Pan": "Mover",
                "Zoom in": "Aproximar",
                "Zoom out": "Afastar",
                "Autoscale": "Ajustar escala",
                "Reset axes": "Restaurar eixos",
            },
            "format": {"decimal": ",", "thousands": ".", "grouping": [3]},
        }
    },
    "modeBarButtonsToRemove": ["sendDataToCloud", "sendChartToCloud", "select2d", "lasso2d"],
    "toImageButtonOptions": {"format": "png", "scale": 2},
}

STATIC_GRAPH_CONFIG = {
    "staticPlot": True,
    "displayModeBar": False,
    "displaylogo": False,
}

STATIC_HOVER_GRAPH_CONFIG = {
    "staticPlot": False,
    "displayModeBar": False,
    "displaylogo": False,
    "scrollZoom": False,
    "doubleClick": False,
}


def chart_card(figure, wide=False, controls=None, graph_id=None, static=False, allow_hover=False, footer=None):
    title = figure.layout.title.text
    figure.update_layout(title_text=None, margin_t=25)
    if static and allow_hover:
        figure.update_layout(
            dragmode=False,
            legend_itemclick=False,
            legend_itemdoubleclick=False,
        )
        figure.update_xaxes(fixedrange=True)
        figure.update_yaxes(fixedrange=True)
        config = STATIC_HOVER_GRAPH_CONFIG
    elif static:
        config = STATIC_GRAPH_CONFIG
    else:
        config = GRAPH_CONFIG
    graph_kwargs = {
        "figure": figure,
        "responsive": True,
        "config": config,
        "style": {"width": "100%", "height": f"{figure.layout.height or 430}px"},
    }
    if graph_id is not None:
        graph_kwargs["id"] = graph_id

    if controls:
        header = html.Div([
            html.H3(title, className="chart-title"),
            html.Div(controls, className="chart-controls"),
        ], className="chart-header")
    else:
        header = html.H3(title, className="chart-title")

    card_class = "chart-card"
    if wide:
        card_class += " wide"
    if static:
        card_class += " static-card"

    children = [header, dcc.Graph(**graph_kwargs)]
    if footer is not None:
        children.append(footer)

    return html.Section(children, className=card_class)


def unavailable():
    return html.Div("Esta base não oferece os atributos necessários para esta análise.", className="notice")
