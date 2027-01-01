import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Thread
import unittest
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[2]
LOCAL = 'create-cow-worktree'
EXTERNAL = 'lg-tv-optimize'
SKILLS = json.loads((ROOT / 'catalog.json').read_bytes())['skills']


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


class CatalogBrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (ROOT / 'scripts/build_pages.py').is_file():
            cls.build_error = 'Missing Pages builder; no site to serve at /cairn-skills/'
            return
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        result = subprocess.run(
            [sys.executable, str(ROOT / 'scripts/build_pages.py'),
             '--output', str(Path(temp.name) / 'cairn-skills')],
            capture_output=True, text=True, check=False,
        )
        cls.build_error = result.stderr if result.returncode else None
        if result.returncode:
            return
        server = ThreadingHTTPServer(('127.0.0.1', 0),
                                     functools.partial(QuietHandler, directory=temp.name))
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        cls.addClassCleanup(thread.join)
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)
        cls.url = f'http://127.0.0.1:{server.server_port}/cairn-skills/'
        playwright = cls.enterClassContext(sync_playwright())
        cls.browser = playwright.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.assertIsNone(self.build_error, self.build_error)
        self.context = self.browser.new_context(permissions=['clipboard-read', 'clipboard-write'])
        self.addCleanup(self.context.close)
        self.page = self.context.new_page()
        self.errors = []
        self.page.on('pageerror', lambda error: self.errors.append(str(error)))
        self.page.on('console', lambda message: self.errors.append(message.text)
                     if message.type == 'error' else None)
        self.addCleanup(lambda: self.assertEqual(self.errors, []))
        self.open()

    def open(self, query=''):
        assets = []
        def record(response):
            assets.append((response.url, response.status))

        self.page.on('response', record)
        try:
            self.page.goto(self.url + query)
        finally:
            self.page.remove_listener('response', record)
        for file in ('styles.css', 'catalog.js'):
            self.assertTrue(any(url == self.url + file and status in (200, 304)
                                for url, status in assets), assets)

    def assert_visible_skills(self, *names):
        visible = self.page.locator('[data-skill]:visible')
        expect(visible).to_have_count(len(names))
        self.assertCountEqual(visible.evaluate_all('(cards) => cards.map(card => card.dataset.skill)'), names)

    def select(self, name):
        self.page.get_by_role('checkbox', name=f'Select {name}').check()

    def test_search_by_description_and_name_and_show_empty_state(self):
        self.assert_visible_skills(*(skill['name'] for skill in SKILLS))
        search = self.page.get_by_role('searchbox')
        search.fill('  WorkTREE ')
        self.assert_visible_skills(LOCAL)
        search.fill('responsiveness')
        self.assert_visible_skills(EXTERNAL)
        search.fill('not-in-the-catalog')
        self.assert_visible_skills()
        expect(self.page.get_by_text('No matching skills')).to_be_visible()
        self.page.get_by_role('button', name='Clear filters').click()
        self.assert_visible_skills(*(skill['name'] for skill in SKILLS))

    def test_category_tag_agent_and_script_filters_combine(self):
        self.page.locator('#category').select_option('devices')
        self.assert_visible_skills(EXTERNAL)
        self.page.locator('#tag').select_option('git')
        self.assert_visible_skills()
        self.page.locator('#category').select_option('git')
        self.page.locator('#agent-filter').select_option('codex')
        self.page.locator('#scripts').select_option('with')
        self.assert_visible_skills(LOCAL)
        self.page.locator('#scripts').select_option('without')
        self.assert_visible_skills()
        self.page.get_by_role('button', name='Clear filters').click()
        self.page.locator('#scripts').select_option('without')
        self.assert_visible_skills(*(skill['name'] for skill in SKILLS if not skill['containsScripts']))

    def wait_for_clipboard(self, text):
        self.page.wait_for_function('async (text) => (await navigator.clipboard.readText()) === text',
                                    arg=text, timeout=5000)

    def test_mixed_selection_copies_one_command_per_repo_and_survives_filtering(self):
        self.select(LOCAL)
        self.page.get_by_role('searchbox').fill('responsiveness')
        self.select(EXTERNAL)
        expected = (f'npx skills add layatai/cairn-skills --skill {LOCAL} -g\n'
                    f'npx skills add layatai/lg-tv-optimize --skill {EXTERNAL} -g')
        expect(self.page.locator('#install-command')).to_have_value(expected)
        self.page.get_by_role('button', name='Copy commands').click()
        self.wait_for_clipboard(expected)
        expect(self.page.get_by_role('status').filter(has_text='Commands copied')).to_be_visible()

    def test_copy_link_restores_scope_skills_and_agents_and_ignores_unknown_values(self):
        self.select(LOCAL)
        targets = self.page.locator('#target-agents')
        targets.get_by_role('checkbox', name='Codex').check()
        targets.get_by_role('checkbox', name='Pi', exact=True).check()
        self.page.get_by_role('radio', name='Project').check()
        command = f'npx skills add layatai/cairn-skills --skill {LOCAL} -a codex -a pi'
        expect(self.page.locator('#install-command')).to_have_value(command)
        expect(self.page.locator(f'[data-skill="{LOCAL}"] code[data-skill-command]')).to_have_text(
            f'npx skills add layatai/cairn-skills --skill {LOCAL}')
        self.page.get_by_role('button', name='Copy link').click()
        self.wait_for_clipboard(self.page.url)
        link = self.page.evaluate('navigator.clipboard.readText()')
        self.assertTrue(link.startswith(self.url + '?'))
        params = parse_qs(urlsplit(link).query)
        self.assertEqual(params, {'skill': [LOCAL], 'agent': ['codex', 'pi'], 'scope': ['project']})
        self.open('?' + urlsplit(link).query + '&skill=unknown&agent=unknown')
        expect(self.page.get_by_role('checkbox', name=f'Select {LOCAL}')).to_be_checked()
        expect(self.page.get_by_role('radio', name='Project')).to_be_checked()
        expect(targets.get_by_role('checkbox', name='Pi', exact=True)).to_be_checked()
        expect(self.page.locator('#install-command')).to_have_value(command)
        self.page.get_by_role('button', name='Clear selection').click()
        expect(self.page.locator('#install-command')).to_have_value('')
        expect(self.page.get_by_role('button', name='Copy commands')).to_be_disabled()

    def test_per_skill_copy_uses_current_scope(self):
        card = self.page.locator(f'[data-skill="{EXTERNAL}"]')
        copy = card.get_by_role('button', name='Copy command')
        self.page.get_by_role('radio', name='Global').click()
        base = f'npx skills add layatai/lg-tv-optimize --skill {EXTERNAL}'
        self.wait_for_clipboard(base + ' -g')
        self.page.get_by_role('radio', name='Project').check()
        copy.click()
        self.wait_for_clipboard(base)

    def test_mobile_has_no_horizontal_overflow_even_with_commands(self):
        self.page.set_viewport_size({'width': 390, 'height': 844})
        self.select(LOCAL)
        self.select(EXTERNAL)
        expect(self.page.locator('#install-command')).not_to_have_value('')
        self.assertTrue(self.page.evaluate('document.documentElement.scrollWidth === window.innerWidth'))

    def test_same_repository_skills_share_one_command(self):
        # The preview test supplies another local skill via a temp catalog, not a committed skill.
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            catalog = json.loads((ROOT / 'catalog.json').read_bytes())
            catalog['skills'].append({'name': 'sample', 'description': 'Another local skill.',
                                      'path': 'skills/sample/SKILL.md', 'category': None, 'tags': [],
                                      'containsScripts': False})
            (root / 'catalog.json').write_text(json.dumps(catalog), encoding='utf-8')
            seen = []
            result = subprocess.run(
                [sys.executable, str(ROOT / 'scripts/build_pages.py'), '--catalog', str(root / 'catalog.json'),
                 '--output', str(root / 'cairn-skills')], capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

            def serve(route):
                file = urlsplit(route.request.url).path.rsplit('/', 1)[-1] or 'index.html'
                seen.append(file)
                route.fulfill(path=str(root / 'cairn-skills' / file))

            self.page.route(self.url + '**', serve)
            self.open()
            self.select(LOCAL)
            self.select('sample')
            expect(self.page.locator('#install-command')).to_have_value(
                f'npx skills add layatai/cairn-skills --skill {LOCAL} --skill sample -g')
            self.assertIn('catalog.js', seen)
