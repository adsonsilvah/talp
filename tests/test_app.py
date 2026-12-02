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
    result = app.render_dashboard('static', 'liverpool2023', ['Health and Life Sciences'], [], [], 'count', 'faculty')
    sections = result.children[1:]
    assert len(sections) == 4
    cards = [card for section in sections for card in section.children[1].children]
    assert len(cards) == 13
    assert all(card.children[1].config.get('staticPlot') is True for card in cards)
    assert app.toggle_interactive_toolbar('static') == {'display': 'none'}


@pytest.mark.parametrize('mode,group', [('percent', 'none'), ('count', 'faculty'), ('percent', 'study_level'), ('percent', 'confidence')])
def test_interactive_tab(mode, group):
    result = app.render_dashboard('interactive', 'liverpool2023', [], [], [], mode, group)
    sections = result.children[1:]
    assert len(sections) == 2
    cards = [card for section in sections for card in section.children[1].children]
    assert len(cards) == 18
    assert all(len(card.children) == 2 for card in cards)
    assert all(card.children[1].config.get('staticPlot') is not True for card in cards)
    assert app.toggle_interactive_toolbar('interactive') == {'display': 'block'}
    empty = app.render_dashboard('interactive', 'liverpool2023', ['missing'], [], [], mode, group)
    for section in empty.children[1:]:
        for card in section.children[1].children:
            assert not card.children[1].figure.data


def test_callback_http():
    client = app.server.test_client()
    key = 'dashboard-content.children'
    outputs = {'id': 'dashboard-content', 'property': 'children'}
    inputs = [{'id': id, 'property': prop, 'value': value} for id, prop, value in [
        ('dashboard-tabs', 'value', 'interactive'),
        ('dataset', 'value', 'liverpool2023'),
        ('faculty', 'value', ['Health and Life Sciences']),
        ('study-level', 'value', []),
        ('confidence', 'value', []),
        ('mode', 'value', 'percent'),
        ('group', 'value', 'none'),
    ]]
    response = client.post('/_dash-update-component', json={
        'output': key, 'outputs': outputs, 'inputs': inputs, 'state': [],
        'changedPropIds': ['faculty.value'],
    })
    assert response.status_code == 200
    content = response.get_json()['response']['dashboard-content']['children']
    first_graph = content['props']['children'][1]['props']['children'][1]['props']['children'][0]['props']['children'][1]
    assert first_graph['type'] == 'Graph'
    figure = first_graph['props']['figure']
    assert all(row[2] == 759 for trace in figure['data'] for row in trace['customdata'])


def test_interactive_chart_callbacks():
    fig_sunburst = app.update_faculty_study_level('sunburst', 'liverpool2023', [], [], [], 'percent')
    assert fig_sunburst.data[0].type == 'sunburst'

    fig_tools = app.update_tools_academic(PURPOSES[0], 'liverpool2023', [], [], [], 'percent')
    assert fig_tools.data

    fig_conf_all = app.update_confidence_academic('all', 'liverpool2023', [], [], [], 'percent')
    assert len(fig_conf_all.data[0].y) == 6

    fig_sankey = app.update_attitude_matrix('sankey', 'liverpool2023', [], [], [], 'percent')
    assert fig_sankey.data[0].type == 'sankey'

    fig_dumbbell = app.update_policy_integrity('unsupportive', 'dumbbell', 'liverpool2023', [], [], [], 'percent')
    assert len(fig_dumbbell.data) >= 3

    fig_flow = app.update_multidimensional_flow('ethics_policy', 'liverpool2023', [], [], [], 'percent')
    assert fig_flow.data[0].type == 'sankey'

    fig_cooc = app.update_tool_cooccurrence('total', 'liverpool2023', [], [], [], 'percent')
    assert fig_cooc.data[0].type == 'heatmap'

    fig_combos = app.update_purpose_overlap('combinations', 'liverpool2023', [], [], [], 'count')
    assert fig_combos.data[0].type == 'bar'

    fig_demo = app.update_demo_confidence('study_level', 'liverpool2023', [], [], [], 'percent')
    assert fig_demo.data[0].type == 'heatmap'

    fig_ce = app.update_confidence_ethics('essay_attitude', 'liverpool2023', [], [], [], 'percent')
    assert fig_ce.data

    fig_re = app.update_repertoire_ethics('essay_attitude', 'liverpool2023', [], [], [], 'percent')
    assert fig_re.data


def test_kpis_and_reset():
    kpis = app.render_kpis('liverpool2023', ['Health and Life Sciences'], [], [])
    assert len(kpis.children) == 6
    reset = app.reset_filters('liverpool2023', 1)
    assert reset[1] == []
    assert reset[3] == []
    assert reset[5] == []
    assert reset[6:] == ('percent', 'none')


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
