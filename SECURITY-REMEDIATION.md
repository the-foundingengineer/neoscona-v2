# Public repository security remediation

## Status

The current source no longer contains the literal database connection settings
previously present in `export_static.py`. That exporter now requires
`DATABASE_URL` from its environment, refuses to start without it, and emits
generic database failure output so driver exceptions cannot print connection
secrets. The Flask `/admin` route now returns 404 unless an `ADMIN_TOKEN` is
configured and supplied as an Authorization Bearer header. Tokens in query
strings are rejected. Blog database errors are logged without exception text.

Focused regression tests pass: `py -3 -m pytest tests/test_security_baseline.py -q`
(5 passed). This does not establish that a previously exposed credential is
revoked or that it was never used.

## Required owner action

The provider/database owner must identify the credential's scope and rotate or
revoke it in the provider, inspect relevant access logs, and record a redacted
incident reference. No provider access was available in this local checkout.
Treat that action as **open** until the owner supplies evidence.

The credential may remain in Git history and existing clones. After rotation,
the repository owner should decide whether coordinated history removal is
needed, considering forks, cached references and collaborator clones. History
rewriting alone does not invalidate credentials. See GitHub's
[sensitive data removal guidance](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository).

## Rollback

Do not restore literal credentials or token-in-query access. If exporter rollback
is required, preserve the environment-only configuration and generic error
handling. If admin publishing must be rolled back, disable the route until an
approved authenticated publishing flow exists. Keep regression tests and this
open provider-action record with the rollback.
