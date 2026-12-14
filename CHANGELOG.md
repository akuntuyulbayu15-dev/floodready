# Changelog

All notable changes to FloodReady are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-14

### Added

- `floodready assess` — Normal/Waspada/Siaga/Awas alert assessment from
  24-hour rainfall (BMKG-style categories), river level relative to a
  configurable bankfull threshold, and optional upstream rainfall,
  with per-level recommended actions and `--json` output.
- `floodready gobag` — go-bag (tas siaga bencana) checklist generator by
  household profile (adults, children, elderly, pets, medical needs),
  3-day quantities by default, text / checkbox-Markdown / JSON output.
- Library API: `assess_flood_risk`, `build_go_bag`, `rain_category`.
- Input validation with clear errors; standard library only; fully offline.
