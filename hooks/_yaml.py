"""Parser-based guards for source-preserving YAML fixes."""
from __future__ import annotations

import yaml


def event_signature(text: str, *, ignore_document_start: bool = False) -> tuple:
    """Return the parsed event stream without source positions.

    Parsing never constructs YAML objects. Values, anchors, tags, collection
    styles, document boundaries and scalar styles are preserved. The document
    marker fixer alone may change the first document's explicit-start flag.
    """
    signature = []
    seen_document = False
    for event in yaml.parse(text, Loader=yaml.SafeLoader):
        fields = []
        for name in ('anchor', 'tag', 'implicit', 'value', 'style', 'flow_style',
                     'version', 'tags', 'explicit', 'encoding'):
            if (name == 'explicit' and ignore_document_start and not seen_document
                    and isinstance(event, yaml.events.DocumentStartEvent)):
                continue
            if hasattr(event, name):
                fields.append((name, getattr(event, name)))
        signature.append((type(event), tuple(fields)))
        if isinstance(event, yaml.events.DocumentStartEvent):
            seen_document = True
    return tuple(signature)
