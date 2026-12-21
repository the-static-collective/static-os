"""Static OS CarpCrater 002. Pure, bounded line transforms. No user code."""
import json
import sys

OPS = ('trim', 'nonblank', 'basename', 'stem', 'lower', 'upper',
       'unique', 'sort', 'reverse', 'audio', 'underscores')
LIMIT = 65536
NAME = 'carpcrater.tool/v2'
UPPER = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
LOWER = 'abcdefghijklmnopqrstuvwxyz'
AUDIO = ('.mp3', '.wav', '.flac', '.ogg', '.m4a', '.opus', '.aac')


def transform(text, steps):
    if type(text) is not str or len(text.encode('utf-8')) > LIMIT:
        raise ValueError('Use at most 64 KiB of UTF-8 text')
    if not isinstance(steps, list) or not 1 <= len(steps) <= 12 or any(s not in OPS for s in steps):
        raise ValueError('Unsupported or excessive operations')
    rows = text.replace('\r\n', '\n').replace('\r', '\n').split('\n')
    for step in steps:
        if step == 'trim':
            rows = [s.strip(' \t') for s in rows]
        elif step == 'nonblank':
            rows = [s for s in rows if s.strip(' \t')]
        elif step == 'basename':
            rows = [s.replace('\\', '/').split('/')[-1] for s in rows]
        elif step == 'stem':
            rows = [s[:s.rfind('.')] if s.rfind('.') > max(0, s.rfind('/')+1, s.rfind('\\')+1) else s for s in rows]
        elif step == 'lower':
            rows = [s.translate(str.maketrans(UPPER, LOWER)) for s in rows]
        elif step == 'upper':
            rows = [s.translate(str.maketrans(LOWER, UPPER)) for s in rows]
        elif step == 'unique':
            rows = list(dict.fromkeys(rows))
        elif step == 'sort':
            rows.sort(key=lambda s: s.encode('utf-16-be'))
        elif step == 'reverse':
            rows.reverse()
        elif step == 'audio':
            rows = [s for s in rows if s.translate(str.maketrans(UPPER, LOWER)).endswith(AUDIO)]
        elif step == 'underscores':
            rows = [s.replace(' ', '_') for s in rows]
    return '\n'.join(rows)


def validate(tool):
    if type(tool) is not dict or set(tool) != {'schema','name','steps','tests'} or tool['schema'] != NAME:
        raise ValueError('Expected one CarpCrater v2 tool')
    name = tool['name']
    if type(name) is not str or not name.strip() or len(name.encode()) > 128:
        raise ValueError('Invalid tool name')
    tests = tool['tests']
    if type(tests) is not list or len(tests) != 2:
        raise ValueError('Two examples required')
    for pair in tests:
        if type(pair) is not list or len(pair) != 2 or any(type(s) is not str or len(s.encode()) > 2048 for s in pair):
            raise ValueError('Use two short text pairs')
        if transform(pair[0], tool['steps']) != pair[1]:
            raise ValueError('Example mismatch')
    if tests[0][0] == tests[1][0] or all(a == b for a,b in tests):
        raise ValueError('Use distinct inputs and show a change')
    return tool


def main(tool):
    validate(tool)
    if sys.argv[1:] == ['--test']:
        print('PASS 2/2')
    elif sys.argv[1:]:
        raise SystemExit('Use --test or pipe UTF-8 input on stdin')
    else:
        data = sys.stdin.buffer.read(LIMIT + 1).decode('utf-8')
        sys.stdout.buffer.write(transform(data, tool['steps']).encode('utf-8'))


if __name__ == '__main__':
    import base64
    main(json.loads(base64.b64decode('__TOOL__')))
