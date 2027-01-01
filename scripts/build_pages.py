"""Build the static Pages catalog from the generated catalog.json."""

import argparse
from html import escape
import json
from pathlib import Path
import shutil
from string import Template
import sys

from catalog import CatalogError, ROOT, SOURCE, github_source


SITE = ROOT / 'site'
AGENTS = {
    'codex': 'Codex',
    'claude-code': 'Claude Code',
    'cursor': 'Cursor',
    'pi': 'Pi',
}


def options(values, default):
    return f'<option value="">{default}</option>' + ''.join(
        f'<option value="{escape(value)}">{escape(label)}</option>' for value, label in values
    )


def category_label(category):
    return category.replace('-', ' ').capitalize()


def facts(skill):
    metadata = skill.get('metadata', {})
    rows = [
        ('Requirements', skill.get('compatibility') or 'None listed'),
        ('Agents listed', metadata.get('agents') or 'Not specified'),
        ('License', skill.get('license') or 'Not specified'),
    ]
    if metadata.get('version'):
        rows.append(('Version', metadata['version']))
    return ''.join(f'<div><dt>{label}</dt><dd>{escape(value)}</dd></div>' for label, value in rows)


def skill_card(template, skill):
    url = github_source(skill)
    name = skill['name']
    repository = skill.get('repository', SOURCE)
    category = skill.get('category') or 'uncategorized'
    tags = skill.get('tags', [])
    listed = {item.strip().casefold() for item in skill.get('metadata', {}).get('agents', '').split(',')}
    agents = [key for key, label in AGENTS.items() if key in listed or label.casefold() in listed]
    scripts = skill.get('containsScripts', False)
    # Escape all text/attributes from the catalog. Only these assembled fragments are HTML.
    badges = [f'<span class="kicker">{escape(category_label(category))}</span>']
    if scripts:
        badges.append('<span class="badge badge-scripts">Contains scripts</span>')
    if repository != SOURCE:
        badges.append('<span class="badge badge-external">External</span>')
    base_command = f'npx skills add {repository} --skill {name}'
    return template.substitute(
        name=escape(name), repository=escape(repository), category=escape(category),
        agent_ids=' '.join(agents), tag_data=escape(json.dumps(tags)),
        scripts='with' if scripts else 'without', badges=''.join(badges),
        description=escape(skill['description']), facts=facts(skill),
        tags=''.join(f'<li>{escape(tag)}</li>' for tag in tags), url=escape(url),
        base_command=escape(base_command), command=escape(base_command + ' -g'),
    )


def build(catalog, output):
    skills = json.loads(catalog.read_text(encoding='utf-8'))['skills']
    if not isinstance(skills, list) or not all(isinstance(skill, dict) for skill in skills):
        raise CatalogError('expected a list of skills in catalog.json')
    card = Template((SITE / 'skill.html').read_text(encoding='utf-8'))
    cards = '\n'.join(skill_card(card, skill) for skill in skills)
    categories = sorted({skill.get('category') or 'uncategorized' for skill in skills})
    tags = sorted({tag for skill in skills for tag in skill.get('tags', [])}, key=lambda tag: (tag.casefold(), tag))
    page = Template((SITE / 'index.html').read_text(encoding='utf-8')).substitute(
        cards=cards, skill_count=len(skills),
        category_options=options(((key, category_label(key)) for key in categories), 'All categories'),
        tag_options=options(((tag, tag) for tag in tags), 'All tags'),
        agent_options=options(AGENTS.items(), 'Any agent'),
        agent_choices=''.join(
            f'<label class="choice"><input type="checkbox" name="agent" value="{key}"> {label}</label>'
            for key, label in AGENTS.items()
        ),
    )
    output.mkdir(parents=True, exist_ok=True)
    (output / 'index.html').write_bytes(page.encode('utf-8'))
    for filename in ('styles.css', 'catalog.js', 'favicon.svg'):
        shutil.copyfile(SITE / filename, output / filename)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalog', type=Path, default=ROOT / 'catalog.json')
    parser.add_argument('--output', type=Path, default=ROOT / 'build/cairn-skills')
    args = parser.parse_args()
    try:
        build(args.catalog, args.output)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f'Pages: {exc}', file=sys.stderr)
        return 1
    print(f'Built {args.output / "index.html"}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
