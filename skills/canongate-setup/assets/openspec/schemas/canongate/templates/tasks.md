# Tasks: <Change Title>

## Implementation
- [ ] Write failing test(s) covering delta scenarios and impacted rule IDs
- [ ] Implement minimal changes per `design.md`

## Verification
- [ ] Run local test suite, linter, and static/security checks
- [ ] Verify implementation matches all delta specs (`openspec-verify-change`)
- [ ] Record any newly uncovered legacy constraints in `domain-context/staging/<CARD-ID>-notes.md`

## Workflow Follow-Up
<!-- Plain bullets only (never checkboxes): executed after PR merge and OpenSpec archive. -->
- Archive the change after merge (`/openspec-archive-change`)
- Run `canongate-harvest` to promote factual rule changes into `domain-context/`
