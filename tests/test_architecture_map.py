import pytest

from tools.update_architecture import END, START, update


def test_regeneration_tracks_added_and_removed_local_dependencies():
    old = "cabeçalho\n" + START + "antigo\n" + END + "rodapé\n"
    src = {"report": "from .main import batch_analyze\nimport os", "main": ""}
    result = update(old, src)
    assert result == "cabeçalho\n" + START + '    B -->|"importa"| C\n' + END + "rodapé\n"
    assert update(result, src) == result
    src.update(report="from . import helper", helper="import src.main")
    changed = update(result, src)
    assert 'B -->|"importa"| C' not in changed
    assert 'B -->|"importa"| MOD_0' in changed
    assert 'MOD_0 -->|"importa"| C' in changed
    assert "src/helper.py" in changed
    assert update(changed, src) == changed


def test_stops_for_missing_or_duplicated_markers():
    for invalid in ("", START * 2 + END, END + START):
        with pytest.raises(ValueError):
            update(invalid, {})
