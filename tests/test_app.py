import shutil
import subprocess
import sys
import pytest
import app
from src.config import ROOT
from src.datasets.registry import available_datasets, get_dataset
from src.datasets.schema import PURPOSES


def test_registry():
    assert list(available_datasets()) == ['liverpool2023']
    assert get_dataset('liverpool2023').supports('confidence', 'purposes')
    assert not get_dataset('liverpool2023').supports('geography')
    with pytest.raises(ValueError):
        get_dataset('liverpool2025')


def test_http():
    client = app.server.test_client()
    for path in ['/', '/healthz', '/_dash-layout', '/_dash-dependencies', '/assets/style.css']:
        assert client.get(path).status_code == 200


def test_static_tab():
    result = app.render_dashboard('static')
    sections = result.children[1:]
    assert len(sections) == 4
    cards = [card for section in sections for card in section.children[1].children]
    assert len(cards) == 8
    assert all(card.children[1].config.get('displayModeBar') is False for card in cards)
    toggleable_graphs = [
        card.children[1].id.get('chart')
        for card in cards
        if isinstance(getattr(card.children[1], 'id', None), dict) and card.children[1].id.get('type') == 'static-graph'
    ]
    assert toggleable_graphs == ['faculty', 'study_level', 'confidence', 'awareness', 'purposes', 'policies']
    # Confiança × finalidade acadêmica fixo em valor inteiro (sem seletor)
    conf_acad_card = cards[5]
    assert conf_acad_card.children[1].figure.data[0].texttemplate == '%{z}'
    assert getattr(conf_acad_card.children[1], 'id', None) is None
    # Aceitação fixo em porcentagem (sem seletor)
    acceptance_card = cards[6]
    assert list(acceptance_card.children[1].figure.layout.xaxis.range) == [0, 100]
    assert getattr(acceptance_card.children[1], 'id', None) is None
    static_plot_count = sum(1 for card in cards if card.children[1].config.get('staticPlot') is True)
    assert static_plot_count == 7
    assert app.toggle_interactive_toolbar('static') == {'display': 'none'}


def test_static_individual_mode_callback():
    client = app.server.test_client()
    output_key = '{"chart":["MATCH"],"type":"static-graph"}.figure'
    for chart_key in ('faculty', 'study_level', 'confidence', 'awareness', 'purposes', 'policies'):
        input_id = {"chart": chart_key, "type": "static-mode"}
        response = client.post('/_dash-update-component', json={
            'output': output_key,
            'outputs': {'id': {'chart': chart_key, 'type': 'static-graph'}, 'property': 'figure'},
            'inputs': [{'id': input_id, 'property': 'value', 'value': 'count'}],
            'state': [],
            'changedPropIds': [f'{{"chart":"{chart_key}","type":"static-mode"}}.value'],
        })
        assert response.status_code == 200
        fig = response.get_json()['response'][f'{{"chart":"{chart_key}","type":"static-graph"}}']['figure']
        assert fig['data']
        if chart_key == 'study_level':
            assert fig['data'][0]['textinfo'] == 'label+value'
        elif chart_key == 'faculty':
            assert sum(int(v) for v in fig['data'][0]['text']) == 2555
            assert fig['layout']['xaxis']['title']['text'] == 'Respondentes'


def test_interactive_tab():
    layout = app.layout()
    toolbar = layout.children[2]
    assert toolbar.id == 'interactive-toolbar'
    assert len(toolbar.children) == 1
    assert toolbar.children[0].id == 'kpi-strip-container'
    assert len(toolbar.children[0].children.children) == 6
    result = app.render_dashboard('interactive')
    sections = result.children[1:]
    assert len(sections) == 1
    cards = [card for section in sections for card in section.children[1].children]
    assert len(cards) == 5
    assert all(len(card.children) >= 2 for card in cards)
    assert all(card.children[0].className == 'chart-header' for card in cards)
    assert all(card.children[1].config.get('staticPlot') is not True for card in cards)
    assert app.toggle_interactive_toolbar('interactive') == {'display': 'block'}


def test_callback_http():
    client = app.server.test_client()
    key = 'dashboard-content.children'
    outputs = {'id': 'dashboard-content', 'property': 'children'}
    inputs = [{'id': 'dashboard-tabs', 'property': 'value', 'value': 'interactive'}]
    response = client.post('/_dash-update-component', json={
        'output': key, 'outputs': outputs, 'inputs': inputs, 'state': [],
        'changedPropIds': ['dashboard-tabs.value'],
    })
    assert response.status_code == 200
    content = response.get_json()['response']['dashboard-content']['children']
    first_graph = content['props']['children'][1]['props']['children'][1]['props']['children'][0]['props']['children'][1]
    assert first_graph['type'] == 'Graph'
    assert first_graph['props']['figure']['data']


def test_interactive_chart_callbacks():
    fig_comp = app.update_profile_comparison('study_level:Undergraduate', 'study_level:Postgraduate - Research')
    assert len(fig_comp.data) == 2
    assert fig_comp.layout.barmode == 'group'
    assert fig_comp.layout.xaxis.ticksuffix == '%'

    fig_tools = app.update_tools_academic(PURPOSES[0])
    assert fig_tools.data

    fig_repertoire = app.update_repertoire('faculty')
    assert len(fig_repertoire.data) == 4
    assert fig_repertoire.layout.showlegend is True
    assert fig_repertoire.layout.yaxis.title.text == 'Qtd estudantes'

    fig_sankey = app.update_attitude_matrix('sankey')
    assert fig_sankey.data[0].type == 'sankey'

    fig_dumbbell = app.update_policy_integrity('unsupportive', 'dumbbell')
    assert len(fig_dumbbell.data) >= 3


def test_production_without_raw(tmp_path):
    """Execute em cópia isolada contendo somente artefatos de produção."""
    for folder in ['src', 'pages', 'assets', 'data/processed']:
        shutil.copytree(ROOT / folder, tmp_path / folder, ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copy(ROOT / 'app.py', tmp_path / 'app.py')
    assert not (tmp_path / 'data/raw').exists()
    code = "import app; assert app.server.test_client().get('/healthz').status_code == 200; assert app.server.test_client().get('/_dash-layout').status_code == 200; assert len(app.dataset_frame('liverpool2023')) == 2555"
    result = subprocess.run([sys.executable, '-c', code], cwd=tmp_path, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr


def test_responsive_graph_has_explicit_height(frame):
    from src.charts.awareness import awareness
    from src.components.charts import chart_card
    card = chart_card(awareness(frame))
    graph = card.children[1]
    assert graph.responsive is True
    assert int(graph.style['height'].removesuffix('px')) >= 400
    assert 'sendChartToCloud' in graph.config['modeBarButtonsToRemove']
