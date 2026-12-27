# Templu — Consolidated QA Queue & Evidence Index (Phase 1A)

Preserves automated `QA-*` and human `HQA-*` ticket IDs independently without overwriting or renumbering.
Separates verified technical facts, simulated judgments, and human observations.

## Automated QA Queue (`QA-*`)

| ID | Class | Severity | Confidence | Room / World | Repro Count | Human Validation | Status | Related | Title |
|---|---|---|---|---|---:|---|---|---|---|
| QA-001 | `confirmed_technical_defect` | Major | high | bookshop (W1) | 1 | pending | open | — | Backroom collision snags around Uncle P'taxx's stool, main table, and far-table aisle |
| QA-002 | `probable_usability_issue` | Major | medium | market-street (W1) | 1 | pending | open | — | Apple crates hiding prompt fails directly behind the front crate |
| QA-003 | `confirmed_technical_defect` | Minor-Cosmetic | high | market-street (W1) | 1 | not_required | open | — | Holding Space in free-walk outside the bookshop floats Sory'n to windowsill height |
| QA-004 | `confirmed_technical_defect` | Minor-Cosmetic | high | proving-ground (W1) | 1 | not_required | open | — | Missing space in 'Spaceto go on.' HUD prompt text |
| QA-005 | `confirmed_technical_defect` | Minor-Cosmetic | high | market-street (W1) | 1 | not_required | open | — | Tiny white untextured strip/gap under Market Street brick wall |
| QA-006 | `confirmed_technical_defect` | Minor-Cosmetic | high | market-street (W1) | 1 | not_required | open | — | Sackcloth cat's tail clips through back of robe |
| QA-007 | `confirmed_technical_defect` | Minor-Cosmetic | high | global | 1 | not_required | open | — | favicon.ico returns HTTP 404 twice on load |

## Human QA Queue (`HQA-*`)

_No imported human QA tickets yet (`playtests/human-qa/tickets.json` not present or empty). Run `python3 tools/import_human_qa.py <export.json>` after Phase 1B live verification._

## Cross-Links (`QA-*` ↔ `HQA-*`)

_No cross-links yet._
