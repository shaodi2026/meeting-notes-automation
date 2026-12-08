# Changelog

All notable changes to this project are documented here.

## [1.0.0] - 2026-12-09

### Added
- Transcript parser supporting `Speaker: content` and `[HH:MM:SS] Speaker: content` lines, including full-width colons and continuation lines.
- Rule-based point classification into decision / action / risk / discussion with Chinese and English keyword sets.
- Action-item extraction with owner detection (`@name`, `由X负责`, `assigned to X`, `X will`, self-commitments) and deadline parsing (`YYYY-MM-DD`, `MM-DD`, Chinese dates, 本周五-style relative expressions, English weekday names).
- Brief and detailed Markdown meeting-note templates.
- Action tracker with CSV export/import, status updates and overdue marking against a given date.
- Runnable end-to-end demo in `examples/demo.py`.
- Unit tests plus seeded randomized differential tests against independent reference implementations.
