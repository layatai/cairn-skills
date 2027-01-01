# Cairn Skills

Cairn Skills is a catalog of reusable agent skills you can preview and install individually.

[Browse the web catalog](https://layatai.github.io/cairn-skills/) to filter skills, share a selection, and build install commands. The web catalog will be available once GitHub Pages is enabled and the first deployment runs.

```bash
npx skills add layatai/cairn-skills
```

This opens the interactive picker for skills, target agents, and install scope. Choose **global** (user-wide) to use skills across projects, or **project** to install them only in the current repository. Pass `-g` to select global scope explicitly.

## Skills

<!-- catalog:start -->

| Skill | What it does | Requirements | Agents | Category | Tags | Install |
| --- | --- | --- | --- | --- | --- | --- |
| [lg-tv-optimize](https://github.com/layatai/lg-tv-optimize/blob/747d1ea65b13b5354fce03e679c527dce5fa96d1/SKILL.md) (external) | Diagnose and conservatively optimize LG webOS TVs for responsiveness, startup speed, and privacy. Measure first, preserve features, and use backups, scoped approval, and rollback before making changes. | LG webOS TV and authorized access for diagnosis. Root-only changes require an already-rooted TV with Homebrew Channel and SSH. | — | devices | lg, webos, tv | `npx skills add layatai/lg-tv-optimize -g --skill lg-tv-optimize` |
| [create-cow-worktree](skills/create-cow-worktree/SKILL.md) | Create isolated Git worktrees using filesystem copy-on-write when supported, with verified contents and ordinary Git fallback. Use before creating a worktree for implementation, review, testing, or parallel agent work, or when asked to reduce duplicated worktree data. Supports macOS and Linux clone backends and ordinary Git creation on other platforms. | Python 3.9+ and Git on PATH. Native cloning requires a supported macOS or Linux filesystem; other environments can use ordinary Git. | Codex, Claude Code | git | git, worktree, disk | `npx skills add layatai/cairn-skills -g --skill create-cow-worktree` |

<!-- catalog:end -->

## Install options

```bash
# Preview available skills without installing
npx skills add layatai/cairn-skills --list

# Install a selected skill globally for Codex and Claude Code
npx skills add layatai/cairn-skills -g --skill create-cow-worktree -a codex -a claude-code

# Install in the current project instead (omit -g and select project if prompted)
npx skills add layatai/cairn-skills --skill create-cow-worktree

# Preview a branch, tag, or commit using a GitHub tree URL
npx skills add 'https://github.com/layatai/cairn-skills/tree/<ref>' --list

# Copy files instead of using symlinks when needed
npx skills add layatai/cairn-skills -g --skill create-cow-worktree --copy

# Opt out of CLI telemetry
DISABLE_TELEMETRY=1 npx skills add layatai/cairn-skills
```

Replace `<ref>` with the desired ref. URL-encode any `/` in the ref as `%2F` (for example, `feat%2Fexample`). See the [skills CLI reference](https://github.com/vercel-labs/skills/blob/main/docs/commands.md) for more options.

## Create CoW Worktree

[`create-cow-worktree`](skills/create-cow-worktree/SKILL.md) creates isolated Git linked worktrees and uses filesystem copy-on-write when it can verify that the optimization is supported and compatible with the repository.

- Use native clone operations on macOS and Linux.
- Fall back to ordinary Git checkout when the filesystem or repository is unsuitable.
- Preserve branch intent, checkout hooks, content transformations, and existing user work.
- Verify cloned contents against a pinned Git commit.
- Report actual clone operations and logical bytes cloned without inventing disk-savings estimates.

The initial optimization reuses tracked files from a clean worktree at the same commit. Different commits and advanced checkout settings use ordinary Git. Ignored dependency directories and generated files are not copied.

### Use with an agent

Copy the complete `skills/create-cow-worktree` directory into the skills directory used by your agent, following that agent's installation instructions. Keep its `scripts`, `references`, and `agents` directories together. Alternatively, direct an agent that supports local skill files to the skill's `SKILL.md`.

Example request:

> Use create-cow-worktree to create a new worktree for this task, preferring copy-on-write when available.

### Run the helper directly

Requirements: Python 3.9 or newer and Git on `PATH`. Backend selection is automatic. Linux uses Python's `FICLONE` support when exposed, or GNU `cp --reflink=always` where available. Other platforms can use the ordinary Git path.

```bash
python3 skills/create-cow-worktree/scripts/cow_worktree.py create \
  --repo /path/to/repo \
  --path /path/to/repo-task \
  --new-branch agent/task-name \
  --start-point HEAD \
  --cow auto \
  --json
```

Use `--branch existing-local-branch` instead of `--new-branch` to attach an existing branch, and omit `--start-point` in that case. Use `--detach` for a detached worktree. Add `--track origin/main` with a new branch when upstream tracking is intended.

| Mode | Result |
| --- | --- |
| `--cow auto` | Attempt CoW and use ordinary Git when unavailable. |
| `--cow required` | Require the CoW path or return an error. |
| `--cow off` | Use ordinary Git. |
| `--dry-run` | Inspect eligibility without writing a worktree; filesystem support remains unprobed. |

The helper returns structured creation or error information with `--json`. Treat a reported fallback as an ordinary Git checkout, not as proof of cloning. See the [platform reference](skills/create-cow-worktree/references/platforms.md) and [Git behavior reference](skills/create-cow-worktree/references/git-semantics.md) for limits and implementation choices.

### Run tests

```bash
python3 -m unittest discover \
  -s skills/create-cow-worktree/scripts \
  -p 'test_*.py' \
  -v
```

Run native clone tests on their actual platforms and filesystems. Unsupported environments may skip those cases; mocked backend tests do not establish native-platform support.

Set `COW_REQUIRE_REAL=1` when testing on a filesystem that must support clones; the native checks then fail instead of skipping. The supplied CI workflow covers Python 3.9 and 3.12 on Linux, macOS, and Windows, requires actual APFS clones on macOS, and uses a disposable Btrfs loopback filesystem for Linux reflink checks. The filesystem setup belongs only to CI; the helper never installs tools or mounts filesystems.

## Catalog site preview and publishing

From the repository root, with the catalog requirements installed:

```bash
python3 scripts/catalog.py generate
python3 scripts/build_pages.py
python3 -m http.server 8000 --bind 127.0.0.1 --directory build
```

Open <http://127.0.0.1:8000/cairn-skills/> to preview under the same project path as GitHub Pages. The generated `build/cairn-skills/` directory is not committed. Pull requests build the site and run browser checks without uploading or deploying Pages. To run those checks locally with an installed Chromium or Chrome:

```bash
python3 -m pip install -r requirements-pages-test.txt
CHROMIUM_PATH=/usr/bin/chromium python3 -m unittest discover -s tests/browser -v
```

**One-time setup for the maintainer:** in the GitHub repository, open **Settings → Pages** and set **Build and deployment → Source** to **GitHub Actions**. Do this before the first planned deployment; the workflow does not enable Pages itself. After setup, a push to `master` builds and deploys the site to <https://layatai.github.io/cairn-skills/>. No release tag or custom domain is required.

## Contributing

Add each skill under `skills/<name>/SKILL.md` with [Agent Skills frontmatter](https://agentskills.io/specification). The catalog discovers new folders automatically. Use `compatibility` for requirements and comma-separated `metadata.agents` for agents documented for the skill (for example, `Codex, Claude Code`). The site does not infer agent compatibility when this field is absent. A nonempty `scripts/` directory adds a scripts marker automatically. Use `metadata.cairn-category` for a lowercase category ID (for example, `git` or `planning`) and `metadata.cairn-tags` for comma-separated tags (for example, `git,worktree,disk`). The table groups skills by category, with uncategorized skills last. Metadata keys and values must be strings; quote values that YAML would otherwise parse as numbers or booleans.

For MIT-licensed skills, use `license: MIT` and include a copy of the root [LICENSE](LICENSE) in the skill folder so it travels with a standalone install. The validator checks the frontmatter schema, not the presence of the license copy.

In a Python environment (CI uses Python 3.12), validate, regenerate, and test the catalog:

```bash
python3 -m pip install -r requirements-catalog.txt
python3 scripts/catalog.py generate
python3 scripts/catalog.py check
python3 -m unittest discover -s tests -v
```

External entries are maintained in [`catalog/external.json`](catalog/external.json). Verify the public repository, its `SKILL.md` path, license, and compatibility before adding or refreshing an entry. Pin the reviewed documentation to a commit SHA. Install commands still use the external repository's default branch, so mixed selections produce one command per repository.

Commit the generated `catalog.json` and README table with your changes; don't edit them by hand. If you change `create-cow-worktree`, also run its tests above.
