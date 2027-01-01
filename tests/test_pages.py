import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.catalog import collect_skills, main as catalog_main


ROOT = Path(__file__).resolve().parents[1]


class PagesBuildTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.catalog = self.root / 'catalog.json'
        self.output = self.root / 'preview' / 'cairn-skills'

    def build(self, catalog=None):
        script = ROOT / 'scripts/build_pages.py'
        self.assertTrue(script.is_file(), 'Missing Pages builder (scripts/build_pages.py)')
        return subprocess.run(
            [sys.executable, str(script), '--catalog', str(catalog or self.catalog),
             '--output', str(self.output)], capture_output=True, text=True, check=False,
        )

    def built_html(self, catalog=None):
        result = self.build(catalog)
        self.assertEqual(result.returncode, 0, result.stderr)
        return (self.output / 'index.html').read_text(encoding='utf-8')

    def test_every_catalog_skill_is_in_static_html_with_a_global_command_and_source(self):
        catalog = ROOT / 'catalog.json'
        page = self.built_html(catalog)
        for skill in json.loads(catalog.read_bytes())['skills']:
            with self.subTest(skill=skill['name']):
                name = skill['name']
                repository = skill.get('repository', 'layatai/cairn-skills')
                self.assertIn(f'data-skill="{name}"', page)
                self.assertIn(f'npx skills add {repository} --skill {name} -g', page)
                self.assertIn(f'https://github.com/{repository}/blob/', page)
                self.assertIn(f'/{skill["path"]}"', page)

    def test_new_skill_is_discovered_and_its_metadata_is_rendered_as_text(self):
        folder = self.root / 'skills' / 'new-skill'
        (folder / 'scripts').mkdir(parents=True)
        (folder / 'scripts' / 'helper.py').touch()
        (folder / 'SKILL.md').write_text('''---
name: new-skill
description: 'Analyze <img src=x onerror=alert(1)> & notes.'
license: Apache-2.0
compatibility: Requires Example Tool
metadata:
  version: '1.2.3'
  agents: Codex, Pi
  cairn-category: example
  cairn-tags: example-tag, test
---
''', encoding='utf-8')
        (self.root / 'README.md').write_text('<!-- catalog:start -->\n<!-- catalog:end -->\n', encoding='utf-8')
        self.assertEqual(catalog_main(['generate'], root=self.root), 0)
        skill, = json.loads(self.catalog.read_bytes())['skills']
        self.assertTrue(skill.get('containsScripts'), 'Catalog lacks the on-disk scripts marker')
        page = self.built_html()
        for text in ('new-skill', 'npx skills add layatai/cairn-skills --skill new-skill -g',
                     'Analyze &lt;img src=x onerror=alert(1)&gt; &amp; notes.', 'Apache-2.0',
                     'Requires Example Tool', '1.2.3', 'Codex', 'Pi', 'Example', 'example-tag',
                     'Contains scripts'):
            self.assertIn(text, page)
        self.assertNotIn('<img src=x', page)

    def test_rejects_unsafe_sources_before_rendering_commands_or_links(self):
        for override in ({'repository': 'owner/repo; echo unsafe'}, {'repository': 'javascript:alert(1)'},
                         {'path': '//example.com/SKILL.md'}, {'path': 'skills/../SKILL.md'},
                         {'ref': 'master?redirect=elsewhere'}, {'name': '$(whoami)'}):
            with self.subTest(override=override):
                skill = {'name': 'sample', 'description': 'A skill.', 'path': 'skills/sample/SKILL.md',
                         'category': None, 'tags': [], **override}
                self.catalog.write_text(json.dumps({'skills': [skill]}), encoding='utf-8')
                result = self.build()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('source', result.stderr.lower())
                self.assertFalse((self.output / 'index.html').exists())

    def test_build_is_byte_deterministic_and_uses_relative_assets(self):
        catalog = ROOT / 'catalog.json'
        page = self.built_html(catalog)
        first = {path.name: path.read_bytes() for path in self.output.iterdir()}
        self.built_html(catalog)
        self.assertEqual(first, {path.name: path.read_bytes() for path in self.output.iterdir()})
        self.assertIn('href="./styles.css"', page)
        self.assertIn('src="./catalog.js"', page)
        self.assertTrue({'styles.css', 'catalog.js', 'index.html'} <= first.keys())

    def test_external_skill_is_generated_from_its_own_public_repository(self):
        skills = collect_skills(ROOT)
        skill = next((item for item in skills if item['name'] == 'lg-tv-optimize'), None)
        self.assertIsNotNone(skill, 'The generator does not yet list lg-tv-optimize')
        self.assertEqual(skill['repository'], 'layatai/lg-tv-optimize')
        self.assertEqual(skill['path'], 'SKILL.md')
        self.assertEqual(skill['license'], 'MIT')
        self.assertFalse(skill['containsScripts'])
        self.assertRegex(skill['ref'], r'^[0-9a-f]{40}$')
        page = self.built_html(ROOT / 'catalog.json')
        self.assertIn('External', page)
        self.assertIn(f'https://github.com/layatai/lg-tv-optimize/blob/{skill["ref"]}/SKILL.md', page)
        self.assertIn('npx skills add layatai/lg-tv-optimize --skill lg-tv-optimize -g', page)
