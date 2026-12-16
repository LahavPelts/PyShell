__author__ = 'lahav pelts'

from parser import normalize_quotes, parse_command_line, parse_segment, split_by_pipe


def test_smart_quotes_become_regular_quotes():
    assert normalize_quotes('find “Teams” ‘x’') == 'find "Teams" \'x\''


def test_pipe_splits_segments():
    assert split_by_pipe('ping x | countLines.py') == ['ping x ', ' countLines.py']


def test_pipe_inside_quotes_is_not_a_split():
    assert split_by_pipe('echo "a|b" | cat') == ['echo "a|b" ', ' cat']
    assert split_by_pipe("echo 'a|b'") == ["echo 'a|b'"]


def test_output_redirect_with_and_without_space():
    assert parse_segment('dir > out.txt') == {'tokens': ['dir'], 'stdin': None, 'stdout': 'out.txt'}
    assert parse_segment('dir >out.txt') == {'tokens': ['dir'], 'stdin': None, 'stdout': 'out.txt'}


def test_input_redirect_with_and_without_space():
    assert parse_segment('sort < in.txt')['stdin'] == 'in.txt'
    assert parse_segment('sort <in.txt')['stdin'] == 'in.txt'


def test_both_redirects_in_one_segment():
    parsed = parse_segment('grep.py hello < in.txt > out.txt')
    assert parsed == {'tokens': ['grep.py', 'hello'], 'stdin': 'in.txt', 'stdout': 'out.txt'}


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
        {'tokens': ['ping', 'google.com'], 'stdin': None, 'stdout': None},
        {'tokens': ['countLines.py'], 'stdin': None, 'stdout': 'out.txt'},
    ]


def test_empty_and_blank_lines_give_nothing():
    assert parse_command_line('') == []
    assert parse_command_line('   ') == []
    assert parse_command_line('dir | ') == [{'tokens': ['dir'], 'stdin': None, 'stdout': None}]


def test_unclosed_quote_falls_back_to_whitespace_split():
    assert parse_segment('echo "hello')['tokens'] == ['echo', '"hello']
