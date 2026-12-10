import pytest
from src.processing.metrics import metrics, percentage, selection
from src.datasets.schema import ACADEMIC


def test_reference_counts(frame):
    assert frame.faculty.value_counts().to_dict() == {
        'Humanities and Social Sciences': 1033,
        'Health and Life Sciences': 759,
        'Science and Engineering': 680,
        'Not sure': 83,
    }
    m = metrics(frame)
    assert m['Finalidade acadêmica']['count'] == 1302
    assert m['Apoio gramatical · favoráveis']['count'] == 1366
    assert m['Redação integral · contrários']['count'] == 1800
    assert m['Política institucional única']['count'] == 1049
    assert m['Conhecia o ChatGPT']['count'] == 1761
    assert m['Apoio gramatical · favoráveis']['percent'] == pytest.approx(53.46379647749511)
    assert all(x['denominator'] == 2555 for x in m.values())


def test_percentage():
    assert percentage(1, 4) == 25
    assert percentage(0, 4) == 0
    assert percentage(0, 0) is None


def test_empty(frame):
    empty = frame.iloc[:0]
    assert empty.empty
    assert all(m['percent'] is None for m in metrics(empty).values())
    assert selection(empty, 'purposes', ACADEMIC) == 0
