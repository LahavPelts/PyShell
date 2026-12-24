__author__ = 'lahav pelts'

"""
parser.py  -  Command line parser
===================================
Responsible for:
  1. Normalizing "smart quotes" (from Word / web) to regular quotes
  2. Splitting a line by | while respecting quoted strings
  3. Extracting stdin (<) and stdout (> or >>) redirects from each segment
  4. Tokenizing each segment while respecting quoted strings
"""

# Smart quote characters that need to be normalized
SMART_QUOTES = {
    '“': '"',   # left double quotation mark
    '”': '"',   # right double quotation mark
    '‘': "'",   # left single quotation mark
    '’': "'",   # right single quotation mark
}


def normalize_quotes(text: str) -> str:
    """Replace smart quotes with regular ASCII quotes."""
    for smart, regular in SMART_QUOTES.items():
        text = text.replace(smart, regular)
    return text


def opens_quote(char: str, before: str) -> bool:
    """
    Does this character start a quoted string?  before = the character before it.

    " always does.  ' only at the start of a word, so the one in  it's  is ordinary text.
    """
    return char == '"' or (char == "'" and before in ('', ' ', '\t', '|', '<', '>', '='))


def split_by_pipe(text: str) -> list:
    """
    Split a line by | only, ignoring any | that appears inside quotes.

    Example:
      'echo "a|b" | cat'  ->  ['echo "a|b" ', ' cat']
    """
    parts = []
    current = []
    quote = None      # the quote character we are inside, or None
    before = ''

    for c in text:
        if c == '|' and not quote:
            parts.append(''.join(current))
            current = []
        else:
            if quote:
                if c == quote:
                    quote = None
            elif opens_quote(c, before):
                quote = c
            current.append(c)
        before = c

    parts.append(''.join(current))
    return parts


def _raw_tokenize(text: str) -> list:
    """
    Split a segment into words and the redirect signs  <  >  >>

    Everything inside quotes stays in one word, and the quotes are kept, because
    external commands need them (find "Teams"). Command classes remove them if needed.
    Backslashes are ordinary characters, so Windows paths work.

    Example:
      'sort<in.txt >> "my file.txt"'  ->  ['sort', '<', 'in.txt', '>>', '"my file.txt"']
    """
    tokens = []
    word = ''
    quote = None      # the quote character we are inside, or None

    for i, c in enumerate(text):
        if quote:
            word += c
            if c == quote:
                quote = None
        elif opens_quote(c, text[i - 1] if i else ''):
            quote = c
            word += c
        elif c in ' \t<>':
            if c == '>' and word == '2':
                raise ValueError("2> (saving error messages to a file) is not supported")
            if word:
                tokens.append(word)
                word = ''
            if c == '>' and tokens and tokens[-1] == '>' and text[i - 1] == '>':
                tokens[-1] = '>>'
            elif c in '<>':
                tokens.append(c)
        else:
            word += c

    if word:
        tokens.append(word)
    return tokens


def parse_segment(segment: str) -> dict:
    """
    Parse a single segment (the part between two | characters).

    Returns a dict:
      'tokens'  -  list of strings: [command_name, arg1, arg2, ...]
      'stdin'   -  path of the  <  file, or None
      'stdout'  -  path of the  >  or  >>  file, or None
      'append'  -  True for  >>  (add to the end of the file)

    Raises ValueError if a redirect has no file name after it.
    """
    raw = _raw_tokenize(segment)
    parsed = {'tokens': [], 'stdin': None, 'stdout': None, 'append': False}

    i = 0
    while i < len(raw):
        t = raw[i]
        if t not in ('<', '>', '>>'):
            parsed['tokens'].append(t)
            i += 1
            continue

        if i + 1 == len(raw) or raw[i + 1] in ('<', '>', '>>'):
            raise ValueError(f"no file name after {t}")
        path = raw[i + 1]
        if len(path) >= 2 and path[0] == path[-1] and path[0] in ('"', "'"):
            path = path[1:-1]      # Windows doesn't allow quotes in a file name
        if t == '<':
            parsed['stdin'] = path
        else:
            parsed['stdout'] = path
            parsed['append'] = (t == '>>')
        i += 2

    return parsed


def parse_command_line(line: str) -> list:
    """
    Parse a full command line.
    Returns a list of dicts, one per segment separated by |.

    Example:
      'ping google.com | countLines.py > out.txt'
      ->
      [
        {'tokens': ['ping', 'google.com'], 'stdin': None, 'stdout': None, 'append': False},
        {'tokens': ['countLines.py'], 'stdin': None, 'stdout': 'out.txt', 'append': False},
      ]
    """
    line = normalize_quotes(line.strip())
    if not line:
        return []

    segments = split_by_pipe(line)
    result = []
    for seg in segments:
        seg = seg.strip()
        if not seg:
            continue
        parsed = parse_segment(seg)
        if parsed['tokens']:
            result.append(parsed)

    return result
