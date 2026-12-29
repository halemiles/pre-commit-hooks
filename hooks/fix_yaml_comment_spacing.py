"""Fix the spacing of genuine YAML comments without changing data.

Token spans from the YAML scanner protect scalars (including multiline and
block scalars), tags and other source content. Only comments in the gaps are
eligible for formatting. An event-stream check prevents a rewrite if the
parser would interpret the resulting document differently.
"""
from __future__ import annotations

import argparse
import sys
from typing import Sequence

import yaml

if __package__:
    from ._yaml import event_signature
else:  # Preserve direct script invocation.
    from _yaml import event_signature


def _fix_comment_body(comment: str) -> str:
    """Ensure a space after '#', preserving bare hashes, ## and #!."""
    if len(comment) < 2 or comment[1] in (' ', '#', '!'):
        return comment
    return '# ' + comment[1:]


def _fix_text(text: str) -> str:
    """Fix comment spacing in one complete YAML stream, or leave it alone."""
    try:
        original = event_signature(text)
        spans = [
            (token.start_mark.index, token.end_mark.index)
            for token in yaml.scan(text, Loader=yaml.SafeLoader)
            if token.start_mark.index < token.end_mark.index
        ]
    except yaml.YAMLError:
        return text

    lines = []
    token_index = 0
    offset = 0
    for line in text.splitlines(keepends=True):
        body = line.rstrip('\r\n\x85\u2028\u2029')
        ending = line[len(body):]
        fixed = body
        if not body.startswith(('#!', '%')):
            for index, char in enumerate(body):
                if char != '#':
                    continue
                absolute = offset + index
                while token_index < len(spans) and spans[token_index][1] <= absolute:
                    token_index += 1
                if (
                    token_index < len(spans)
                    and spans[token_index][0] <= absolute < spans[token_index][1]
                ):
                    continue
                if index and body[index - 1] not in (' ', '\t', '\ufeff'):
                    continue
                prefix = body[:index]
                content = prefix.rstrip(' \t')
                # Only a comment outside token spans is eligible. Do not alter
                # indentation when this is a comment-only line.
                if content.strip(' \t\ufeff') and len(prefix) - len(content) < 2:
                    prefix = content + '  '
                fixed = prefix + _fix_comment_body(body[index:])
                break
        lines.append(fixed + ending)
        offset += len(line)

    candidate = ''.join(lines)
    if candidate == text:
        return text
    try:
        if event_signature(candidate) == original:
            return candidate
    except yaml.YAMLError:
        pass
    return text


def fix_line(line: str) -> str:
    """Fix a standalone YAML line; files are scanned as complete streams."""
    return _fix_text(line)


def fix_yaml_comment_spacing(filename: str) -> int:
    """Fix spacing in filename, returning 1 when changed and 0 otherwise."""
    with open(filename, encoding='utf-8', newline='') as fh:
        original = fh.read()

    fixed = _fix_text(original)
    if fixed == original:
        return 0

    with open(filename, 'w', encoding='utf-8', newline='') as fh:
        fh.write(fixed)

    print(f'Fixed comment spacing in: {filename}')
    return 1


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description='Fix YAML comment spacing to satisfy yamllint.',
    )
    parser.add_argument('filenames', nargs='*', help='YAML files to fix')
    args = parser.parse_args(argv)

    retval = 0
    for filename in args.filenames:
        retval |= fix_yaml_comment_spacing(filename)
    return retval


if __name__ == '__main__':
    sys.exit(main())
