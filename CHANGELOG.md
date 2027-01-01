# Changelog

This file follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- MIT license for Cairn Skills, bundled with `create-cow-worktree` for standalone installs.
- Agent Skills frontmatter validation, a generated `catalog.json` index, and a generated README skills table.
- Instructions for selecting skills and agents with the `skills` CLI, with global installation recommended and project installation supported.
- CI checks for catalog validation, generated-file freshness, catalog tests, and Gitleaks secret scanning.
- A GitHub Pages catalog with search and filters, shareable skill selections, and copyable install commands for global or project use.
- An external catalog entry for `lg-tv-optimize`, installed from its own repository.
- Read-only Pages build and browser checks for pull requests, and a master-only deployment workflow for when Pages is enabled manually.
