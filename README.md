# meeting-notes-automation

A zero-dependency Python toolkit that turns raw meeting transcripts into structured meeting notes, action items, and CSV trackers — no API keys, no network calls, no model downloads. Feed it the text your transcription tool already produced, and get back decisions, risks, owners, and deadlines you can act on.

## Use cases

- **Weekly team syncs:** paste the transcript, get a brief note with decisions and action items ready to drop into your team wiki or chat channel.
- **Client and project meetings:** track who promised what by when, export the action table to CSV, and flag overdue items before the next check-in.
- **Bilingual teams:** keyword rules cover both Chinese and English, so mixed-language transcripts classify without configuration.
- **Automation pipelines:** use the library as the deterministic core of a larger workflow — transcribe with any speech-to-text tool, then structure, render, and track with this package.

## Features

| Capability | Description |
|---|---|
| Transcript parsing | `Speaker: content` and `[HH:MM:SS] Speaker: content` lines, full-width colons, continuation lines |
| Point classification | Every utterance labelled decision / action / risk / discussion by bilingual keyword rules |
| Action extraction | Owners from `@name`, `由X负责`, `assigned to X`, `X will`, and self-commitments |
| Deadline parsing | `YYYY-MM-DD`, `MM-DD`, Chinese dates, `本周五`-style relative expressions, English weekday names |
| Note generation | Brief template (decisions, risks, actions) and detailed template (counts, discussion log, full transcript) in Markdown |
| Action tracking | CSV export/import, status updates (`pending` / `in_progress` / `done` / `overdue`), overdue marking against a given date |

## Installation

Requires Python 3.11 or newer. There are no third-party dependencies.

```bash
git clone <this-repository>
cd meeting-notes-automation
pip install .
```

Or run straight from the source tree without installing:

```bash
PYTHONPATH=src python examples/demo.py
```

## Quick start

```python
from datetime import date

from meeting_notes_automation import (
    ActionTracker,
    extract_actions,
    extract_points,
    generate_brief,
    parse_transcript,
)

transcript = """
[00:01:05] Alice: We decided to launch the beta next week.
[00:03:20] Carol: @Dave please prepare the release notes by 2026-12-18.
"""

utterances = parse_transcript(transcript)
points = extract_points(utterances)
actions = extract_actions(utterances, reference_date=date(2026, 12, 14))
print(generate_brief(points, actions, title="Beta Launch Meeting"))

tracker = ActionTracker(actions)
tracker.export_csv("actions.csv")
```

## Example

Running the bundled demo:

```bash
PYTHONPATH=src python examples/demo.py
```

produces exactly this output:

```text
=== Brief meeting notes ===
# Beta Launch Meeting

Date: 2026-12-14

## Decisions

- [00:01:05] Alice: We decided to launch the beta next week.

## Risks

- [00:02:10] Bob: There is a risk that the payment API delay blocks the release.

## Action Items

- [pending] @Dave please prepare the release notes by 2026-12-18. (owner: Dave, due: 2026-12-18)
- [pending] I will submit the test report by 12-20. (owner: Dave, due: 2026-12-20)
- [pending] 由王小明负责跟进客户反馈，本周五前完成。 (owner: 王小明, due: 2026-12-18)

Overdue after 2026-12-21 check: [1, 2, 3]
=== Action tracker CSV ===
id,task,owner,deadline,status
1,@Dave please prepare the release notes by 2026-12-18.,Dave,2026-12-18,overdue
2,I will submit the test report by 12-20.,Dave,2026-12-20,overdue
3,由王小明负责跟进客户反馈，本周五前完成。,王小明,2026-12-18,overdue
```

## How it works

1. **Parse** — `parse_transcript` splits the transcript into `Utterance` records with speaker, content, optional timestamp, and line number. Lines without a speaker prefix continue the previous utterance.
2. **Classify** — `extract_points` labels each utterance with keyword rules. When several categories match, priority is decision, then risk, then action, then discussion.
3. **Extract actions** — `extract_actions` builds an `ActionItem` for every action utterance (plus utterances with an explicit owner pattern), resolving the owner and deadline against a reference date you supply.
4. **Render** — `generate_brief` emits decisions, risks, and action items; `generate_detailed` adds participant lists, category counts, a discussion log, and the full transcript summary.
5. **Track** — `ActionTracker` exports CSV, accepts status updates, and marks unfinished items overdue relative to any date you pass in, so results are reproducible in tests and scheduled jobs.

## Limitations

- Classification is rule-based, not semantic: sarcasm, negation ("we will not ship"), and implicit commitments can be mislabelled. Keyword lists are deliberately transparent and easy to extend in `classifier.py`.
- Speaker detection expects a `Name:` prefix per line; free-form paragraphs without speaker labels are treated as continuations.
- `MM-DD` deadlines resolve into the reference date's year; they do not roll into the next year when the date has already passed.
- Relative expressions cover common forms (`本周五`, `下周五`, `明天`, `next Friday`, weekday names) but not open-ended phrases like "end of quarter".
- One action item is produced per qualifying utterance; a single sentence assigning three tasks to three people yields one item with the first detected owner.

## Commercial use

This package is the delivery foundation for an AI workflow-automation service (Fiverr Gig 5, AI workflow automation): a client-facing meeting-notes pipeline is assembled from these modules — transcript intake, structuring, Markdown/CSV delivery, and scheduled overdue digests — and then customized per client (their templates, keyword sets, owners directory, and delivery channels such as email, Notion, or Feishu/Slack webhooks). The zero-dependency, fully offline design keeps client data on the client's own machine and makes the pipeline cheap to run and easy to audit.

## Roadmap

- Configurable keyword and owner-pattern packs per team, loaded from JSON.
- Multi-task splitting for utterances that assign several actions at once.
- HTML and plain-text renderers alongside Markdown.
- Recurring-meeting diff: compare action items across consecutive meetings and surface carried-over items.
- Optional LLM enrichment layer behind the same interfaces, keeping the rule-based core as the deterministic fallback.

## Testing

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

The suite covers parsing, classification, owner/deadline extraction, report generation, and CSV tracking, plus seeded randomized differential tests that compare the library against independent brute-force reference implementations (classifier keyword scan, parser round-trips, day-by-day weekday search, and brute-force overdue selection).

## License

MIT — see [LICENSE](LICENSE).
