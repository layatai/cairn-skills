"""Validate the Agent Skills catalog and generate its public index and table."""

import argparse
import html
import json
from pathlib import Path
import re
import sys

from ruamel.yaml import YAML, YAMLError


ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'layatai/cairn-skills'
START = '<!-- catalog:start -->'
END = '<!-- catalog:end -->'
FIELDS = {'name', 'description', 'license', 'compatibility', 'metadata', 'allowed-tools'}
SKILL_NAME = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')
REPOSITORY = re.compile(r'[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_][A-Za-z0-9_.-]*')
PATH_PART = re.compile(r'[A-Za-z0-9_][A-Za-z0-9_.-]*')
COMMIT = re.compile(r'[a-f0-9]{40}')
MARKDOWN_ESCAPES = str.maketrans({char: '\\' + char for char in '\\|`*_[]~'})
HEADERS = ('Skill', 'What it does', 'Requirements', 'Agents', 'Category', 'Tags', 'Install')


class CatalogError(ValueError):
    """An invalid catalog input."""


def read_frontmatter(path):
    if not path.is_file():
        raise CatalogError('missing required file')
    lines = path.read_text(encoding='utf-8-sig').split('\n')
    if lines[0].rstrip(' \t') != '---':
        raise CatalogError('missing YAML frontmatter opener (---)')
    end = next((i for i in range(1, len(lines)) if lines[i].rstrip(' \t') == '---'), None)
    if end is None:
        raise CatalogError('missing YAML frontmatter closer (---)')
    # Safe YAML 1.2 parsing, without native dependencies. Duplicate keys are errors.
    try:
        fields = YAML(typ='safe', pure=True).load('\n'.join(lines[1:end]))
    except (YAMLError, ValueError) as exc:
        raise CatalogError(f'invalid YAML frontmatter: {exc}') from exc
    if not isinstance(fields, dict):
        raise CatalogError('frontmatter must be a YAML mapping')
    return fields


def valid_name(name):
    return isinstance(name, str) and len(name) <= 64 and SKILL_NAME.fullmatch(name) is not None


def github_source(skill):
    """Only GitHub coordinates with safe path and command tokens, not arbitrary URLs."""
    name = skill.get('name')
    repository = skill.get('repository', SOURCE)
    ref = skill.get('ref', 'master')
    path = skill.get('path')
    if not (
        valid_name(name)
        and isinstance(repository, str) and REPOSITORY.fullmatch(repository)
        and isinstance(ref, str) and (COMMIT.fullmatch(ref) or (repository == SOURCE and ref == 'master'))
        and isinstance(path, str) and path.split('/')[-1] == 'SKILL.md'
        and all(PATH_PART.fullmatch(part) for part in path.split('/'))
    ):
        raise CatalogError(f'invalid GitHub source for skill {name!r}')
    return f'https://github.com/{repository}/blob/{ref}/{path}'


def validate_fields(fields):
    for field in fields:
        if field not in FIELDS:
            raise CatalogError(f'unknown frontmatter field {field!r}')
    for field in ('name', 'description'):
        if field not in fields:
            raise CatalogError(f'missing required frontmatter field {field!r}')

    name = fields['name']
    if not valid_name(name):
        raise CatalogError("field 'name' must be 1–64 lowercase letters/digits separated by single hyphens")
    for field, limit in (('description', 1024), ('compatibility', 500)):
        if field in fields:
            value = fields[field]
            if not isinstance(value, str) or not value.strip() or len(value) > limit:
                raise CatalogError(f'field {field!r} must be a non-blank string of at most {limit} characters')
    for field in ('license', 'allowed-tools'):
        if field in fields and not isinstance(fields[field], str):
            raise CatalogError(f'field {field!r} must be a string')
    if 'metadata' in fields:
        metadata = fields['metadata']
        if not isinstance(metadata, dict) or not all(
            isinstance(key, str) and isinstance(value, str) for key, value in metadata.items()
        ):
            raise CatalogError("field 'metadata' must be a mapping from strings to strings")


def catalog_entry(fields, **source):
    metadata = fields.get('metadata', {})
    tags = map(str.strip, metadata.get('cairn-tags', '').split(','))
    return {
        **fields,
        **source,
        'category': metadata.get('cairn-category', '').strip() or None,
        'tags': [tag for tag in tags if tag],
        'install': f'npx skills add {source.get("repository", SOURCE)} -g --skill {fields["name"]}',
    }


def external_entries(root):
    config = root / 'catalog/external.json'
    if not config.is_file():
        return
    source_keys = {'repository', 'ref', 'path', 'containsScripts'}
    try:
        entries = json.loads(config.read_text(encoding='utf-8'))
        if not isinstance(entries, list):
            raise CatalogError('expected a list of external skills')
        for entry in entries:
            if not isinstance(entry, dict) or not source_keys <= entry.keys() or entry['repository'] == SOURCE:
                raise CatalogError('external entry needs its own repository, ref, path, and containsScripts flag')
            if not isinstance(entry['containsScripts'], bool):
                raise CatalogError('containsScripts must be a boolean')
            fields = {key: value for key, value in entry.items() if key not in source_keys}
            validate_fields(fields)
            github_source(entry)
            yield catalog_entry(fields, **{key: entry[key] for key in source_keys})
    except ValueError as exc:
        raise CatalogError(f'{config.relative_to(root)}: {exc}') from exc


def collect_skills(root):
    skills = {}
    for directory in sorted((root / 'skills').iterdir()):
        if not directory.is_dir():
            continue
        path = directory / 'SKILL.md'
        relative = path.relative_to(root).as_posix()
        try:
            fields = read_frontmatter(path)
            validate_fields(fields)
        except (CatalogError, UnicodeError) as exc:
            raise CatalogError(f'{relative}: {exc}') from exc
        name = fields['name']
        if name in skills:
            raise CatalogError(f'{relative}: duplicate skill name {name!r} (also {skills[name]["path"]})')
        skills[name] = catalog_entry(
            fields, path=relative,
            containsScripts=any(path.is_file() for path in (directory / 'scripts').rglob('*')),
        )

    for name, skill in skills.items():
        directory = Path(skill['path']).parent.name
        if name != directory:
            raise CatalogError(f'{skill["path"]}: name {name!r} must match directory name {directory!r}')
    for skill in external_entries(root):
        name = skill['name']
        if name in skills:
            raise CatalogError(f'catalog/external.json: duplicate skill name {name!r}')
        skills[name] = skill
    return [skills[name] for name in sorted(skills)]


def markdown_cell(value):
    return html.escape(' '.join(value.split()), quote=False).translate(MARKDOWN_ESCAPES) or '—'


def render_table(skills):
    def row(cells):
        return '| ' + ' | '.join(cells) + ' |\n'

    table = [row(HEADERS), row(['---'] * len(HEADERS))]
    grouped = sorted(skills, key=lambda skill: (skill['category'] is None, skill['category'], skill['name']))
    for skill in grouped:
        metadata = skill.get('metadata', {})
        external = 'repository' in skill
        link = github_source(skill) if external else skill['path']
        table.append(row((
            f'[{skill["name"]}]({link})' + (' (external)' if external else ''),
            markdown_cell(skill['description']),
            markdown_cell(skill.get('compatibility', '')),
            markdown_cell(metadata.get('agents', '')),
            markdown_cell(skill['category'] or ''),
            markdown_cell(', '.join(skill['tags'])),
            f'`{skill["install"]}`',
        )))
    return ''.join(table)


def update_readme(readme, table):
    lines = readme.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.rstrip('\n') == START]
    ends = [i for i, line in enumerate(lines) if line.rstrip('\n') == END]
    if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
        raise CatalogError(f'README.md must have exactly one ordered pair of catalog markers: {START}, {END}')
    return ''.join(lines[:starts[0] + 1]) + '\n' + table + '\n' + ''.join(lines[ends[0]:])


def main(argv=None, *, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('generate', 'check'))
    args = parser.parse_args(argv)

    try:
        skills = collect_skills(root)
        readme = (root / 'README.md').read_text(encoding='utf-8')
        outputs = {
            'catalog.json': json.dumps({'skills': skills}, ensure_ascii=False, indent=2, sort_keys=True) + '\n',
            'README.md': update_readme(readme, render_table(skills)),
        }
        stale = []
        for file, content in outputs.items():
            path = root / file
            expected = content.encode('utf-8')
            if path.is_file() and path.read_bytes() == expected:
                continue
            if args.command == 'generate':
                path.write_bytes(expected)
            else:
                stale.append(file)
        if stale:
            raise CatalogError(f'stale or missing: {", ".join(stale)}; run python3 scripts/catalog.py generate')
    except (CatalogError, OSError, UnicodeError) as exc:
        print(f'catalog: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
