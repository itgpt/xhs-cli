## Summary

## Changes

- [ ] CLI command
- [ ] API / signing layer
- [ ] Docs
- [ ] Tests

## Safety

- [ ] No cookies, session files, tokens, or account data in the diff
- [ ] Write/delete commands require confirmation or `--dry-run`
- [ ] Tests do not hit the real platform

## Verification

```bash
make lint
make test
make build
```
