# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html). The skill version lives in
`skills/schematic/SKILL.md` (`metadata.version`) and `.claude-plugin/plugin.json`; keep both in step.

## [Unreleased]

## [1.0.0] - 2026-01-01

### Added

- First public release of the `schematic` skill: architecture, deployment, data-flow, sequence and ERD
  diagrams with official technology logos, exported as SVG, PNG and a single-file interactive HTML viewer.
- Editorial house style (paper background, hairline cards, captioned zones, open-chevron connectors, Geist).
- Logo index with pinned upstream sources and SHA-256 verification; logos are cached locally, never stored in the repository.
- Clarifying-question guidance so agents ask once, with defaults, when a request is missing what a diagram needs.
