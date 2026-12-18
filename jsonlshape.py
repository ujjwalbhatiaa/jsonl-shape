"""Summarize field presence and JSON types in newline-delimited objects."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from contextlib import nullcontext


def json_type(value):
    return {type(None): 'null', bool: 'boolean', int: 'integer', float: 'number',
            str: 'string', list: 'array', dict: 'object'}[type(value)]


def pointer(parts):
    return '/' + '/'.join(part.replace('~', '~0').replace('/', '~1') for part in parts)


def collect_fields(obj):
    stack = [((), iter(obj.items()))]
    while stack:
        prefix, items = stack[-1]
        pair = next(items, None)
        if pair is None:
            stack.pop()
            continue
        key, value = pair
        path = (*prefix, key)
        yield pointer(path), json_type(value)
        if isinstance(value, dict):
            stack.append((path, iter(value.items())))


def object_pairs(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError('duplicate object key')
        obj[key] = value
    return obj


def invalid_constant(_):
    raise ValueError('non-standard numeric constant')


def summarize(lines):
    counts = defaultdict(Counter)
    rows = 0
    for lineno, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            value = json.loads(line, object_pairs_hook=object_pairs, parse_constant=invalid_constant)
            if not isinstance(value, dict):
                raise ValueError('expected a JSON object')
        except (ValueError, RecursionError) as exc:
            # JSONDecodeError.msg avoids including input values in error output.
            detail = exc.msg if isinstance(exc, json.JSONDecodeError) else (
                'JSON nesting is too deep' if isinstance(exc, RecursionError) else str(exc))
            raise ValueError(f'line {lineno}: {detail}') from None
        rows += 1
        for path, kind in collect_fields(value):
            counts[path][kind] += 1
    return {'records': rows, 'fields': {path: {'missing': rows - sum(kinds.values()),
                                              'types': dict(sorted(kinds.items()))}
                                        for path, kinds in sorted(counts.items())}}


def compare(before, after):
    a, b = before['fields'], after['fields']
    added, removed = sorted(b.keys() - a.keys()), sorted(a.keys() - b.keys())
    changed = {}
    for path in sorted(a.keys() & b.keys()):
        left, right = a[path]['types'].keys(), b[path]['types'].keys()
        was_optional = a[path]['missing'] > 0
        now_optional = b[path]['missing'] > 0
        if left != right or was_optional != now_optional:
            changed[path] = {'types_added': sorted(right - left), 'types_removed': sorted(left - right),
                             'optional_before': was_optional, 'optional_after': now_optional}
    return {'added_fields': added, 'removed_fields': removed, 'changed_fields': changed}


def read(path):
    with (nullcontext(sys.stdin) if path == '-' else open(path, encoding='utf-8')) as source:
        return summarize(source)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', nargs='?', default='-', help='JSONL file, or - for stdin')
    parser.add_argument('--compare', metavar='CANDIDATE', help='Compare observed shape against another file')
    args = parser.parse_args(argv)
    if args.file == args.compare == '-':
        parser.error('stdin can only be read once')
    try:
        first = read(args.file)
        output = compare(first, read(args.compare)) if args.compare else first
    except (OSError, ValueError) as exc:
        print(f'jsonlshape: {exc}', file=sys.stderr)
        return 2
    print(json.dumps(output, indent=2, ensure_ascii=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
