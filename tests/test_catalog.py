import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from scripts.catalog import CatalogError, collect_skills, main


class CatalogFixture(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / 'skills').mkdir()
        self.readme = self.root / 'README.md'
        self.index = self.root / 'catalog.json'
        self.readme.write_bytes(
            b'# Catalog\n\n<!-- catalog:start -->\nold table\n<!-- catalog:end -->\n\nKeep me.\n'
        )

    def write_skill(self, directory='sample', fields=None, *, raw=None):
        path = self.root / 'skills' / directory / 'SKILL.md'
        path.parent.mkdir(exist_ok=True)
        if raw is None:
            if fields is None:
                fields = f'name: {directory}\ndescription: A useful skill.'
            raw = f'---\n{fields}\n---\n\n# Instructions\n'
        path.write_bytes(raw.encode('utf-8'))
        return path

    def assert_invalid(self, message):
        with self.assertRaisesRegex(CatalogError, message):
            collect_skills(self.root)

    def run_catalog(self, command):
        with contextlib.redirect_stderr(io.StringIO()) as stderr:
            status = main([command], root=self.root)
        return status, stderr.getvalue()


class ValidationTests(CatalogFixture):
    def test_valid_yaml_boundary_values_and_optional_fields(self):
        self.write_skill('a' * 64, f'''name: {'a' * 64}
# Plain strings such as "on" must not be treated as YAML 1.1 booleans.
description: {'d' * 1024}
compatibility: {'c' * 500}
license: MIT
allowed-tools: Bash(git:*) Read
metadata: {{category: on, version: '1.0'}}''')
        skill, = collect_skills(self.root)
        self.assertEqual(skill['metadata'], {'category': 'on', 'version': '1.0'})
        self.assertEqual(skill['license'], 'MIT')
        self.assertEqual(skill['allowed-tools'], 'Bash(git:*) Read')

    def test_crlf_and_yaml_block_scalar_with_embedded_dashes(self):
        self.write_skill(raw='---\r\nname: sample\r\ndescription: |-\r\n  First --- part\r\n'
                             '  ---\r\n  Second part\r\n---\r\n# Body\r\n')
        skill, = collect_skills(self.root)
        self.assertEqual(skill['description'], 'First --- part\n---\nSecond part')

    def test_missing_skill_file(self):
        (self.root / 'skills' / 'sample').mkdir()
        self.assert_invalid(r'skills/sample/SKILL\.md.*missing')

    def test_missing_or_unclosed_frontmatter(self):
        for raw in ('# No frontmatter\n', '\n---\nname: sample\n---\n',
                    '---yaml\nname: sample\n---\n', '---\nname: sample\n'):
            with self.subTest(raw=raw):
                self.write_skill(raw=raw)
                self.assert_invalid('frontmatter')

    def test_malformed_yaml_or_non_mapping(self):
        for fields in ('name: [sample', '- name\n- description', ''):
            with self.subTest(fields=fields):
                self.write_skill(fields=fields)
                self.assert_invalid('frontmatter')

    def test_duplicate_yaml_keys(self):
        for extra in ('name: other', 'metadata:\n  category: one\n  category: two'):
            with self.subTest(extra=extra):
                self.write_skill(fields=f'name: sample\ndescription: A skill.\n{extra}')
                self.assert_invalid(r'(?i)duplicate key')

    def test_missing_required_fields(self):
        for field, fields in [('name', 'description: A skill.'), ('description', 'name: sample')]:
            with self.subTest(field=field):
                self.write_skill(fields=fields)
                self.assert_invalid(f'missing.*{field}')

    def test_name_format(self):
        for name in ('', '" sample "', 'SAMPLE', '-sample', 'sample-', 's--ample',
                     's_ample', 'sämple', 'a' * 65, '123'):
            with self.subTest(name=name):
                self.write_skill(fields=f'name: {name}\ndescription: A skill.')
                self.assert_invalid(r"field 'name'")

    def test_name_must_match_directory(self):
        self.write_skill(fields='name: other\ndescription: A skill.')
        self.assert_invalid(r"name.*must match.*sample")

    def test_duplicate_skill_names(self):
        self.write_skill('sample')
        self.write_skill('another', 'name: sample\ndescription: Another skill.')
        self.assert_invalid(r'duplicate skill name.*sample')

    def test_description_constraints(self):
        for desc in ('', '" "', '123', '[a, b]', 'd' * 1025):
            with self.subTest(description=desc[:20]):
                self.write_skill(fields=f'name: sample\ndescription: {desc}')
                self.assert_invalid(r"field 'description'")

    def test_unknown_field(self):
        self.write_skill(fields='name: sample\ndescription: A skill.\ncategory: tools')
        self.assert_invalid(r'unknown.*category')

    def test_optional_field_types_and_lengths(self):
        for field, value in [('compatibility', 'c' * 501), ('compatibility', '""'),
                             ('compatibility', 'true'), ('license', '[MIT]'),
                             ('allowed-tools', '[Read, Bash]'), ('metadata', '[one]'),
                             ('metadata', '{version: 1.0}'), ('metadata', '{42: answer}'),
                             ('metadata', '{version: {major: "one"}}')]:
            with self.subTest(field=field, value=value[:20]):
                self.write_skill(fields=f'name: sample\ndescription: A skill.\n{field}: {value}')
                self.assert_invalid(f"field '{field}'")


class GenerationTests(CatalogFixture):
    def write_tagged_skill(self):
        self.write_skill(fields='''name: sample
description: A useful skill.
metadata:
  category: legacy
  cairn-category: planning
  cairn-tags: ", goals, , metrics , planning,"''')

    def test_json_uses_cairn_category_and_splits_tags(self):
        self.write_tagged_skill()
        self.assertEqual(self.run_catalog('generate'), (0, ''))
        skill, = json.loads(self.index.read_text(encoding='utf-8'))['skills']
        self.assertEqual((skill.get('category'), skill.get('tags')),
                         ('planning', ['goals', 'metrics', 'planning']))

    def test_readme_displays_cairn_category_and_tags(self):
        self.write_tagged_skill()
        self.assertEqual(self.run_catalog('generate'), (0, ''))
        text = self.readme.read_text(encoding='utf-8')
        self.assertIn('| planning | goals, metrics, planning |', text)

    def test_legacy_category_is_preserved_but_does_not_categorize_skill(self):
        self.write_skill(fields='name: sample\ndescription: A useful skill.\nmetadata: {category: legacy}')
        self.assertEqual(self.run_catalog('generate'), (0, ''))
        skill, = json.loads(self.index.read_text(encoding='utf-8'))['skills']
        self.assertEqual(skill['metadata'], {'category': 'legacy'})
        self.assertNotIn('legacy', self.readme.read_text(encoding='utf-8'))
        self.assertEqual((skill['category'], skill['tags']), (None, []))

    def test_readme_groups_by_category_then_sorts_by_name(self):
        self.write_skill('a-uncategorized')
        for name, category in [('b-planning', 'planning'), ('c-git', 'git'), ('d-planning', 'planning')]:
            self.write_skill(name, f'name: {name}\ndescription: A useful skill.\n'
                                   f'metadata: {{cairn-category: {category}}}')
        self.assertEqual(self.run_catalog('generate'), (0, ''))
        text = self.readme.read_text(encoding='utf-8')
        self.assertEqual([line.split('[', 1)[1].split(']', 1)[0] for line in text.splitlines()
                          if line.startswith('| [')],
                         ['c-git', 'b-planning', 'd-planning', 'a-uncategorized'])

    def test_generate_discovers_and_sorts_skills_and_is_repeatable(self):
        for name in ('project-goals', 'empirical-research', 'design-principles'):
            self.write_skill(name)
        (self.root / 'skills' / 'not-a-directory.txt').touch()
        self.assertEqual(self.run_catalog('generate'), (0, ''))
        first = self.index.read_bytes(), self.readme.read_bytes()
        skills = json.loads(first[0])['skills']
        self.assertEqual([skill['name'] for skill in skills],
                         ['design-principles', 'empirical-research', 'project-goals'])
        self.assertEqual(skills[0]['path'], 'skills/design-principles/SKILL.md')
        self.assertEqual(skills[0]['install'],
                         'npx skills add layatai/cairn-skills -g --skill design-principles')
        self.assertLess(first[1].index(b'[design-principles]'), first[1].index(b'[project-goals]'))
        for output in first:
            self.assertTrue(output.endswith(b'\n'))
            self.assertNotIn(b'\r', output)
        self.assertEqual(self.run_catalog('generate'), (0, ''))
        self.assertEqual(first, (self.index.read_bytes(), self.readme.read_bytes()))

    def test_readme_renders_safe_cells_and_preserves_surrounding_content(self):
        self.write_skill(fields='''name: sample
description: |-
  Analyze A | B <sup>
  then use [notes] and `tools`.
compatibility: Git and Python
metadata:
  agents: Codex, Claude Code
  cairn-category: workflow''')
        self.assertEqual(self.run_catalog('generate'), (0, ''))
        text = self.readme.read_text(encoding='utf-8')
        self.assertTrue(text.startswith('# Catalog\n\n<!-- catalog:start -->\n'))
        self.assertTrue(text.endswith('<!-- catalog:end -->\n\nKeep me.\n'))
        self.assertNotIn('old table', text)
        self.assertIn('| Skill | What it does | Requirements | Agents | Category | Tags | Install |', text)
        self.assertIn(r'| [sample](skills/sample/SKILL.md) | Analyze A \| B &lt;sup&gt; '
                      r'then use \[notes\] and \`tools\`. | Git and Python | Codex, Claude Code '
                      r'| workflow | — | `npx skills add layatai/cairn-skills -g --skill sample` |', text)

    def test_readme_requires_exactly_one_ordered_marker_pair(self):
        for text in ('# README\n', '<!-- catalog:end -->\n<!-- catalog:start -->\n',
                     '<!-- catalog:start -->\n<!-- catalog:start -->\n<!-- catalog:end -->\n'):
            with self.subTest(text=text):
                self.readme.write_text(text, encoding='utf-8')
                status, error = self.run_catalog('generate')
                self.assertEqual(status, 1)
                self.assertIn('README.md', error)
                self.assertIn('markers', error)
                self.assertFalse(self.index.exists())

    def test_generate_normalizes_readme_line_endings(self):
        self.write_skill()
        self.readme.write_bytes(self.readme.read_bytes().replace(b'\n', b'\r\n'))
        self.assertEqual(self.run_catalog('generate'), (0, ''))
        self.assertNotIn(b'\r', self.readme.read_bytes())
        self.assertEqual(self.run_catalog('check'), (0, ''))

    def test_check_reports_both_missing_or_stale_outputs_without_writing(self):
        self.write_skill()
        before = self.readme.read_bytes()
        status, error = self.run_catalog('check')
        self.assertEqual(status, 1)
        for item in ('catalog.json', 'README.md', 'scripts/catalog.py generate'):
            self.assertIn(item, error)
        self.assertEqual(self.readme.read_bytes(), before)
        self.assertFalse(self.index.exists())
        self.assertEqual(self.run_catalog('generate'), (0, ''))
        self.assertEqual(self.run_catalog('check'), (0, ''))
        self.write_skill(fields='name: sample\ndescription: Updated summary.')
        before = self.index.read_bytes(), self.readme.read_bytes()
        status, error = self.run_catalog('check')
        self.assertEqual(status, 1)
        self.assertIn('catalog.json', error)
        self.assertIn('README.md', error)
        self.assertEqual(before, (self.index.read_bytes(), self.readme.read_bytes()))

    def test_commands_fail_on_invalid_skill_without_rewriting_outputs(self):
        self.write_skill()
        self.assertEqual(self.run_catalog('generate'), (0, ''))
        before = self.index.read_bytes(), self.readme.read_bytes()
        self.write_skill(fields='name: sample\ndescription: []')
        for command in ('check', 'generate'):
            with self.subTest(command=command):
                status, error = self.run_catalog(command)
                self.assertEqual(status, 1)
                self.assertIn('skills/sample/SKILL.md', error)
                self.assertIn('description', error)
        self.assertEqual(before, (self.index.read_bytes(), self.readme.read_bytes()))
