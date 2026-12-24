__author__ = 'lahav pelts'

import pytest

from parser import normalize_quotes, parse_command_line, parse_segment, split_by_pipe


def test_smart_quotes_become_regular_quotes():
    assert normalize_quotes('find “Teams” ‘x’') == 'find "Teams" \'x\''


def test_pipe_splits_segments():
    assert split_by_pipe('ping x | countLines.py') == ['ping x ', ' countLines.py']


def test_pipe_inside_quotes_is_not_a_split():
    assert split_by_pipe('echo "a|b" | cat') == ['echo "a|b" ', ' cat']
    assert split_by_pipe("echo 'a|b'") == ["echo 'a|b'"]


def test_output_redirect_with_and_without_space():
    assert parse_segment('dir > out.txt') == {'tokens': ['dir'], 'stdin': None, 'stdout': 'out.txt', 'append': False}
    assert parse_segment('dir >out.txt') == {'tokens': ['dir'], 'stdin': None, 'stdout': 'out.txt', 'append': False}


def test_input_redirect_with_and_without_space():
    assert parse_segment('sort < in.txt')['stdin'] == 'in.txt'
    assert parse_segment('sort <in.txt')['stdin'] == 'in.txt'


def test_both_redirects_in_one_segment():
    parsed = parse_segment('grep.py hello < in.txt > out.txt')
    assert parsed == {'tokens': ['grep.py', 'hello'], 'stdin': 'in.txt', 'stdout': 'out.txt', 'append': False}


def test_windows_paths_keep_their_backslashes():
    assert parse_segment(r'type c:\temp\a.txt')['tokens'] == ['type', r'c:\temp\a.txt']


def test_quotes_are_kept_for_external_commands():
    assert parse_segment('find "Teams" a.txt')['tokens'] == ['find', '"Teams"', 'a.txt']


def test_redirect_sign_inside_quotes_is_an_argument():
    parsed = parse_segment('echo "a > b"')
    assert parsed['tokens'] == ['echo', '"a > b"']
    assert parsed['stdout'] is None


def test_full_line_with_pipe_and_redirect():
    assert parse_command_line('ping google.com | countLines.py > out.txt') == [
        {'tokens': ['ping', 'google.com'], 'stdin': None, 'stdout': None, 'append': False},
        {'tokens': ['countLines.py'], 'stdin': None, 'stdout': 'out.txt', 'append': False},
    ]


def test_empty_and_blank_lines_give_nothing():
    assert parse_command_line('') == []
    assert parse_command_line('   ') == []
    assert parse_command_line('dir | ') == [{'tokens': ['dir'], 'stdin': None, 'stdout': None, 'append': False}]


def test_unclosed_quote_runs_to_the_end_of_the_line():
    assert parse_segment('echo "hello')['tokens'] == ['echo', '"hello']
    assert parse_segment('echo "hello world')['tokens'] == ['echo', '"hello world']


def test_append_redirect():
    parsed = parse_segment('echo hi >> log.txt')
    assert parsed == {'tokens': ['echo', 'hi'], 'stdin': None, 'stdout': 'log.txt', 'append': True}
    assert parse_segment('echo hi >>log.txt') == parsed


def test_redirects_work_without_any_spaces():
    parsed = parse_segment('sort<in.txt>out.txt')
    assert parsed == {'tokens': ['sort'], 'stdin': 'in.txt', 'stdout': 'out.txt', 'append': False}


def test_quoted_file_name_after_a_redirect_loses_its_quotes():
    assert parse_segment('dir > "my file.txt"')['stdout'] == 'my file.txt'
    assert parse_segment('sort <"my file.txt"')['stdin'] == 'my file.txt'


def test_hash_sign_is_ordinary_text():
    assert parse_segment('type notes#1.txt')['tokens'] == ['type', 'notes#1.txt']
    assert parse_segment('echo issue #4 is done')['tokens'] == ['echo', 'issue', '#4', 'is', 'done']


def test_apostrophe_inside_a_word_is_not_a_quote():
    assert parse_command_line("echo it's fine | countLines.py") == [
        {'tokens': ['echo', "it's", 'fine'], 'stdin': None, 'stdout': None, 'append': False},
        {'tokens': ['countLines.py'], 'stdin': None, 'stdout': None, 'append': False},
    ]


@pytest.mark.parametrize('line', ['dir >', 'dir >>', 'sort <', 'dir > > a.txt', 'dir > | countLines.py'])
def test_redirect_without_a_file_name_is_an_error(line):
    with pytest.raises(ValueError, match='file name'):
        parse_command_line(line)


def test_error_redirect_says_it_is_not_supported():
    with pytest.raises(ValueError, match='2>'):
        parse_segment('ping x 2> errors.txt')
    assert parse_segment('echo 12>a.txt')['tokens'] == ['echo', '12']
