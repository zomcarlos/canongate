# Tasks: <Change Title>

## Implementation
- [ ] Write failing test(s) covering delta scenarios and impacted rule IDs
- [ ] Implement minimal changes per `design.md`

## Verification
- [ ] Run local test suite, linter, and static/security checks
- [ ] Verify implementation matches all delta specs (`openspec-verify-change`)
- [ ] Record any newly uncovered legacy constraints in `domain-context/staging/<CARD-ID>-notes.md`

## Post-Merge Follow-Up (After PR Merge & OpenSpec Archive)
- [ ] Run `canongate-harvest` to promote factual rule changes into `domain-context/`
