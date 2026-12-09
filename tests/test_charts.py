import numpy as np
import pytest
from src.charts.awareness import awareness, purposes, confidence_academic, tools_academic, repertoire
from src.charts.profile import confidence, faculty, study_level, faculty_study_level, profile_comparison
from src.charts.academic_integrity import acceptance, attitude_matrix, attitude_slope
from src.charts.policies import policies, policy_integrity
from src.datasets.schema import ATTITUDES, label

CHARTS = [
    awareness, purposes, confidence_academic, tools_academic, repertoire,
    confidence, faculty, study_level, faculty_study_level, profile_comparison,
    acceptance, attitude_matrix, attitude_slope, policies, policy_integrity,
]


@pytest.mark.parametrize('chart', CHARTS)
@pytest.mark.parametrize('mode', ['count', 'percent'])
def test_figures_and_empty(frame, chart, mode):
    fig = chart(frame, mode)
    assert fig.data
    assert len(fig.to_json()) > 100
    empty = chart(frame.iloc[:0], mode)
    assert not empty.data
    assert 'Nenhuma resposta' in empty.layout.annotations[0].text


def test_likert_order_and_denominator(frame):
    fig = acceptance(frame)
    assert [t.name for t in fig.data] == [label(v) for v in ATTITUDES]
    np.testing.assert_allclose(np.array([t.x for t in fig.data]).sum(axis=0), [100, 100])
    assert fig.data[0].customdata[0][2] == 2555
    assert fig.data[-1].customdata[0][0] == 33
    assert fig.data[-1].customdata[1][0] == 40
    fig_count = acceptance(frame, mode='count')
    np.testing.assert_allclose(np.array([t.x for t in fig_count.data]).sum(axis=0), [2555, 2555])
    for row_idx in range(2):
        segments = sorted((t.base[row_idx], t.x[row_idx]) for t in fig_count.data)
        widths = [w for _, w in segments]
        assert widths == sorted(widths)


def test_heatmap_denominators(frame):
    fig = confidence_academic(frame)
    np.testing.assert_allclose(np.array(fig.data[0].z).sum(axis=0), [100] * 5)
    assert [v[2] for v in fig.data[0].customdata[0]] == [43, 228, 952, 1059, 273]
    filtered = confidence_academic(frame[frame.confidence.eq(1)])
    assert filtered.data[0].z[0][1] is None
    assert filtered.data[0].customdata[0][1][2] == 0


def test_group_sizes(frame):
    fig = policies(frame, group='study_level')
    groups = {row[3] for trace in fig.data for row in trace.customdata}
    assert 'Preparatório (Foundation)' not in groups
    assert 'Não identificado' not in groups
    assert len(groups) == 3
    for trace in fig.data:
        for count, pct, n, _ in trace.customdata:
            assert n >= 30
            assert pct == pytest.approx(100 * count / n)
    fig = policies(frame[frame.study_level.eq('Foundation')], group='study_level')
    assert not fig.data


def test_confidence_order(frame):
    assert list(confidence(frame).layout.xaxis.categoryarray) == ['1', '2', '3', '4', '5']


def test_interactive_modes(frame):
    from src.charts.profile import PROFILE_OPTIONS
    assert all(opt['value'].startswith('study_level:') for opt in PROFILE_OPTIONS)
    comp = profile_comparison(frame, profile_a='study_level:Undergraduate', profile_b='study_level:Postgraduate - Research')
    assert len(comp.data) == 2
    assert comp.layout.barmode == 'group'
    assert faculty_study_level(frame, view='bar').layout.barmode == 'group'
    assert faculty_study_level(frame, view='stacked').layout.barmode == 'stack'
    assert attitude_matrix(frame, view='row').data[0].type == 'heatmap'
    assert attitude_matrix(frame, view='col').data[0].type == 'heatmap'
    assert attitude_matrix(frame, view='sankey').data[0].type == 'sankey'
    assert policy_integrity(frame, polarity='unsupportive', view='dumbbell').data


def test_attitude_slope(frame):
    for group_key, expected_traces in (
        ('faculty', 3),
        ('study_level', 3),
        ('confidence', 5),
        ('academic', 2),
    ):
        fig = attitude_slope(frame, mode='percent', group=group_key, polarity='supportive')
        assert len(fig.data) == expected_traces
        assert all(list(t.x) == ['Apoio gramatical', 'Redação integral'] for t in fig.data)
        assert fig.layout.showlegend is True

    fig_opp = attitude_slope(frame, mode='percent', group='academic', polarity='unsupportive')
    assert len(fig_opp.data) == 2
    assert 'contrários' in fig_opp.layout.yaxis.title.text


def test_tools_academic_uniform_markers(frame):
    fig = tools_academic(frame, mode='percent')
    assert len(fig.data) == 1
    assert isinstance(fig.data[0].marker.size, (int, float))
