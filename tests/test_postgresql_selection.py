"""El runner debe respetar el subconjunto elegido y nunca ampliar por defecto."""
from pathlib import Path
from unittest.mock import Mock

import pytest

from scripts.testing import run_local_postgresql as runner

SINGLE='tests_postgresql/test_mp_recovery.py'
NODE=SINGLE+'::test_found_preference_can_resume_without_rewriting_original_or_posting'


def test_missing_selection_is_rejected_before_contacting_docker(tmp_path,monkeypatch):
    docker=Mock(side_effect=AssertionError('Docker must not be contacted'))
    monkeypatch.setattr(runner,'docker',docker)
    with pytest.raises(ValueError,match='selección|seleccionar'):
        runner.run(tmp_path)
    docker.assert_not_called()


def test_single_node_and_multiple_files_remain_explicit():
    assert runner.select_tests([NODE])==[NODE]
    other='tests_postgresql/test_mp_preferences.py'
    assert runner.select_tests([SINGLE,other,SINGLE])==[SINGLE,other]


def test_all_requires_explicit_opt_in():
    assert runner.select_tests(all_tests=True)==['tests_postgresql']
    with pytest.raises(ValueError):
        runner.select_tests([SINGLE],all_tests=True)


@pytest.mark.parametrize('selection',[
    ['tests'],['tests/test_marketplace_mp_recovery.py'],['tests_postgresql'],
    ['tests_postgresql/../test_dummy.py'],['settings.py'],['--collect-only'],
    ['tests_postgresql/conftest.py'],['tests_postgresql/test_missing_file.py'],
    [SINGLE+'::'],[SINGLE+'\n--ignore=tests_postgresql'],[],
])
def test_unrelated_paths_flags_or_empty_selection_are_rejected(selection):
    with pytest.raises(ValueError):
        runner.select_tests(selection)


def test_absolute_path_inside_pg_suite_is_normalized():
    path=Path(runner.ROOT)/SINGLE
    assert runner.select_tests([str(path)])==[SINGLE]


def test_child_pytest_command_contains_only_selected_nodes(tmp_path):
    command=runner.pytest_command(tmp_path,[NODE])
    assert NODE in command
    assert 'tests_postgresql' not in command
    assert 'tests' not in command
    assert '-c' in command and 'pytest-postgresql.ini' in command
    assert '--no-cov' in command
