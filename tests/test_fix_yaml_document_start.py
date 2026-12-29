"""Tests for fix_yaml_document_start hook."""
import os
import textwrap

import pytest
import yaml

from hooks.fix_yaml_document_start import fix_yaml_document_start, main


def write_file(tmp_path, name, content):
    path = tmp_path / name
    path.write_text(content, encoding='utf-8')
    return str(path)


class TestFixYamlDocumentStart:
    def test_adds_document_start_when_missing(self, tmp_path):
        filename = write_file(tmp_path, 'test.yaml', 'key: value\n')
        retval = fix_yaml_document_start(filename)
        assert retval == 1
        assert (tmp_path / 'test.yaml').read_text(encoding='utf-8') == '---\nkey: value\n'

    def test_no_change_when_document_start_present(self, tmp_path):
        content = '---\nkey: value\n'
        filename = write_file(tmp_path, 'test.yaml', content)
        retval = fix_yaml_document_start(filename)
        assert retval == 0
        assert (tmp_path / 'test.yaml').read_text(encoding='utf-8') == content

    def test_empty_file_stays_empty(self, tmp_path):
        filename = write_file(tmp_path, 'empty.yaml', '')
        retval = fix_yaml_document_start(filename)
        assert retval == 0
        assert (tmp_path / 'empty.yaml').read_text(encoding='utf-8') == ''

    def test_adds_document_start_to_file_with_comments(self, tmp_path):
        content = '# A comment\nkey: value\n'
        filename = write_file(tmp_path, 'test.yaml', content)
        retval = fix_yaml_document_start(filename)
        assert retval == 1
        assert (tmp_path / 'test.yaml').read_text(encoding='utf-8') == '---\n' + content

    def test_no_change_when_document_start_with_comment(self, tmp_path):
        content = '--- # document start\nkey: value\n'
        filename = write_file(tmp_path, 'test.yaml', content)
        retval = fix_yaml_document_start(filename)
        assert retval == 0

    @pytest.mark.parametrize('content', [
        '# leading comment\n---\nkey: value\n',
        '\n# leading comment\n\n--- # marker\nkey: value\n---\nsecond: value\n',
        '%YAML 1.2\n---\nkey: value\n',
        '# only comment\n',
        '\ufeff# leading comment\n---\nkey: value\n',
    ])
    def test_explicit_or_empty_stream_is_not_modified(self, tmp_path, content):
        filename = write_file(tmp_path, 'test.yaml', content)
        assert fix_yaml_document_start(filename) == 0
        assert (tmp_path / 'test.yaml').read_text(encoding='utf-8') == content

    @pytest.mark.parametrize('content', [
        '# leading comment\nkey: value\n',
        '---not-a-marker\n',
        'key: value\n...\n---\nsecond: value\n',
        '\ufeffkey: value\n',
    ])
    def test_document_start_preserves_all_documents(self, tmp_path, content):
        filename = write_file(tmp_path, 'test.yaml', content)
        before = list(yaml.safe_load_all(content))
        assert fix_yaml_document_start(filename) == 1
        actual = (tmp_path / 'test.yaml').read_text(encoding='utf-8')
        expected = ('\ufeff---\n' + content[1:] if content.startswith('\ufeff')
                    else '---\n' + content)
        assert actual == expected
        assert list(yaml.safe_load_all(actual)) == before
        assert fix_yaml_document_start(filename) == 0

    def test_invalid_yaml_is_not_rewritten(self, tmp_path):
        content = 'key: [unclosed\n'
        filename = write_file(tmp_path, 'test.yaml', content)
        assert fix_yaml_document_start(filename) == 0
        assert (tmp_path / 'test.yaml').read_text(encoding='utf-8') == content

    def test_crlf_preserved(self, tmp_path):
        content = b'key: value\r\n'
        path = tmp_path / 'test.yaml'
        path.write_bytes(content)
        assert fix_yaml_document_start(str(path)) == 1
        assert path.read_bytes() == b'---\r\n' + content

    def test_main_returns_zero_for_already_fixed_file(self, tmp_path):
        filename = write_file(tmp_path, 'test.yaml', '---\nkey: value\n')
        assert main([filename]) == 0

    def test_main_returns_nonzero_for_file_needing_fix(self, tmp_path):
        filename = write_file(tmp_path, 'test.yaml', 'key: value\n')
        assert main([filename]) == 1

    def test_main_multiple_files(self, tmp_path):
        f1 = write_file(tmp_path, 'a.yaml', 'key: value\n')
        f2 = write_file(tmp_path, 'b.yaml', '---\nkey: value\n')
        assert main([f1, f2]) == 1

    def test_main_no_files(self):
        assert main([]) == 0
