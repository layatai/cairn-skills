'use strict';

const byId = (id) => document.getElementById(id);
const cards = [...document.querySelectorAll('[data-skill]')].map((card) => ({
  card,
  ...card.dataset,
  tags: JSON.parse(card.dataset.tags),
  agents: card.dataset.agents.split(' '),
  searchText: `${card.dataset.skill} ${card.querySelector('.description').textContent}`.toLowerCase(),
  checkbox: card.querySelector('input'),
  command: card.querySelector('[data-skill-command]'),
}));
const agentChoices = [...document.querySelectorAll('#target-agents input')];
const project = document.querySelector('input[name="scope"][value="project"]');
const globalScope = document.querySelector('input[name="scope"][value="global"]');
const commandOutput = byId('install-command');
const copyCommands = byId('copy-commands');
const copyLink = byId('copy-link');
const clearSelection = byId('clear-selection');
const filters = byId('filters');

function updateResults() {
  const query = byId('search').value.trim().toLowerCase();
  const category = byId('category').value;
  const tag = byId('tag').value;
  const agent = byId('agent-filter').value;
  const scripts = byId('scripts').value;
  let visible = 0;
  for (const item of cards) {
    const matches = item.searchText.includes(query)
      && (!category || item.category === category)
      && (!tag || item.tags.includes(tag))
      && (!agent || item.agents.includes(agent))
      && (!scripts || item.scripts === scripts);
    item.card.hidden = !matches;
    if (matches) visible++;
  }
  byId('visible-count').textContent = `${visible} of ${cards.length} ${cards.length === 1 ? 'skill' : 'skills'}`;
  byId('empty-results').hidden = visible > 0;
  byId('clear-filters').disabled = !(query || category || tag || agent || scripts);
}

const selectedCards = () => cards.filter((item) => item.checkbox.checked);
const selectedAgents = () => agentChoices.filter((agent) => agent.checked).map((agent) => agent.value);

function selectionURL() {
  const url = new URL(location.href);
  for (const key of ['skill', 'agent', 'scope']) url.searchParams.delete(key);
  for (const { skill } of selectedCards()) url.searchParams.append('skill', skill);
  for (const agent of selectedAgents()) url.searchParams.append('agent', agent);
  if (project.checked) url.searchParams.set('scope', 'project');
  return url;
}

function updateSelection(syncURL = false) {
  const selected = selectedCards();
  const repositories = new Map();
  const agents = selectedAgents();
  const scopeFlag = project.checked ? '' : ' -g';
  const agentFlags = agents.map((agent) => ` -a ${agent}`).join('');
  for (const { repository, skill } of selected) {
    if (!repositories.has(repository)) repositories.set(repository, []);
    repositories.get(repository).push(` --skill ${skill}`);
  }
  commandOutput.value = [...repositories].map(([repo, skills]) => (
    `npx skills add ${repo}${skills.join('')}${scopeFlag}${agentFlags}`
  )).join('\n');
  for (const { card, checkbox, command } of cards) {
    card.classList.toggle('selected', checkbox.checked);
    command.textContent = command.dataset.base + scopeFlag;
  }
  const list = byId('selected-skills');
  list.replaceChildren(...selected.map(({ skill }) => {
    const name = document.createElement('li');
    name.textContent = skill;
    return name;
  }));
  list.hidden = selected.length === 0;
  byId('selection-count').textContent = `${selected.length} ${selected.length === 1 ? 'skill' : 'skills'} selected`;
  byId('scope-hint').textContent = project.checked
    ? 'Project installs into the current repository.'
    : 'Global makes skills available across your projects.';
  byId('mixed-repos').hidden = repositories.size < 2;
  copyCommands.disabled = copyLink.disabled = clearSelection.disabled = !selected.length;
  if (syncURL) history.replaceState(null, '', selectionURL());
}

function restoreSelection() {
  const params = new URLSearchParams(location.search);
  const skills = new Set(params.getAll('skill'));
  const agents = new Set(params.getAll('agent'));
  for (const item of cards) item.checkbox.checked = skills.has(item.skill);
  for (const agent of agentChoices) agent.checked = agents.has(agent.value);
  project.checked = params.get('scope') === 'project';
  globalScope.checked = !project.checked;
  updateSelection();
}

const feedback = new WeakMap();

async function copy(button, value, message, fallback) {
  const status = byId('copy-status');
  try {
    await navigator.clipboard.writeText(value);
    status.textContent = message;
    if (!button.hasAttribute('aria-label')) button.setAttribute('aria-label', button.textContent);
    button.textContent = 'Copied';
    clearTimeout(feedback.get(button));
    feedback.set(button, setTimeout(() => { button.textContent = button.getAttribute('aria-label'); }, 1600));
  } catch {
    fallback?.();
    status.textContent = fallback ? 'Clipboard unavailable. Copy the selected text manually.'
      : 'Clipboard unavailable. Copy the link from your address bar.';
  }
}

filters.addEventListener('submit', (event) => event.preventDefault());
filters.addEventListener('input', updateResults);
byId('clear-filters').addEventListener('click', () => {
  filters.reset();
  byId('search').focus();
  updateResults();
});
for (const item of cards) {
  item.checkbox.addEventListener('change', () => updateSelection(true));
  const button = item.card.querySelector('[data-copy-skill]');
  button.addEventListener('click', () => copy(button, item.command.textContent, 'Command copied.', () => {
    const range = document.createRange();
    range.selectNodeContents(item.command);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
  }));
}
byId('target-agents').addEventListener('change', () => updateSelection(true));
byId('scope').addEventListener('change', () => updateSelection(true));
clearSelection.addEventListener('click', () => {
  for (const { checkbox } of cards) checkbox.checked = false;
  updateSelection(true);
  byId('install').focus({ preventScroll: true });
});
copyCommands.addEventListener('click', () => copy(copyCommands, commandOutput.value, 'Commands copied.', () => {
  commandOutput.focus();
  commandOutput.select();
}));
copyLink.addEventListener('click', () => {
  const url = selectionURL();
  url.hash = '';
  copy(copyLink, url.href, 'Selection link copied.');
});
window.addEventListener('popstate', restoreSelection);

document.querySelectorAll('[data-interactive]').forEach((item) => { item.hidden = false; });
updateResults();
restoreSelection();
