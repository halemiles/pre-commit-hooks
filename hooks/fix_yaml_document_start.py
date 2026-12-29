"""Fix a missing YAML document-start marker without creating a new document."""
from __future__ import annotations

import argparse
import re
import sys
from typing import Sequence

import yaml

if __package__:
    from ._yaml import event_signature
else:  # Preserve direct script invocation.
    from _yaml import event_signature


def fix_yaml_document_start(filename: str) -> int:
    """Add '---' to the first implicit document, if doing so preserves meaning.

    Returns 1 if the file was changed, 0 otherwise.
    """
    with open(filename, encoding='utf-8', newline='') as fh:
        contents = fh.read()

    try:
        original = event_signature(contents, ignore_document_start=True)
        first = next(
            (event for event in yaml.parse(contents, Loader=yaml.SafeLoader)
             if isinstance(event, yaml.events.DocumentStartEvent)),
            None,
        )
        # Empty/comment-only streams contain no document. A marker would create
        # a new null document; leading comments before an explicit marker are OK.
        if first is None or first.explicit:
            return 0
        match = re.search(r'\r\n|\r|\n', contents)
        ending = match.group() if match else '\n'
        offset = 1 if contents.startswith('\ufeff') else 0
        new_contents = contents[:offset] + '---' + ending + contents[offset:]
        if event_signature(new_contents, ignore_document_start=True) != original:
            return 0
    except yaml.YAMLError:
        return 0

    with open(filename, 'w', encoding='utf-8', newline='') as fh:
        fh.write(new_contents)

    print(f'Fixed document-start marker in: {filename}')
    return 1


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description='Add missing YAML document-start (---) markers.',
    )
    parser.add_argument('filenames', nargs='*', help='YAML files to fix')
    args = parser.parse_args(argv)

    retval = 0
    for filename in args.filenames:
        retval |= fix_yaml_document_start(filename)
    return retval


if __name__ == '__main__':
    sys.exit(main())
