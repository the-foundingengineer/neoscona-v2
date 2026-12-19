# Corporate website publication runbook

## Current release posture

Source and local staging only. The active public host, deployment trigger,
DNS/TLS owner, publisher, policy approver, contact mailbox, brand-asset rights
record and rollback operator still require owner evidence. Do not deploy or
publish from this checkout until those gates close.

## Build and review a staging artifact

1. Start from a clean reviewed commit and confirm the CI run for that commit.
2. Build into a new, unique directory using an explicit HTTPS staging origin:

   ```powershell
   py -3 site_build.py --output "$env:TEMP\neoscona-stage-<commit>" --site-url https://<approved-staging-host> --build-id <commit>
   ```

   The output is non-indexable by default and contains only catalogue routes,
   `404.html`, `sitemap.xml`, `robots.txt`, a build manifest and allowlisted
   `static/site` files. It does not include the admin route or production data.
3. Review 360, 390, 768 and 1440 CSS-pixel widths; test keyboard navigation,
   no-JavaScript menu behavior, legacy aliases/fragments, direct nested routes,
   product status, contact subject selection and the empty Insights state.
4. Review synthetic workflow content and the NEOSCONA logo/source record with
   Brand, Maritime, Automation and website owners. Confirm legal publisher,
   privacy/terms policies, rights and public claims.
5. Open each prepared email and verify its allowlisted subject without sending.
   A mailbox owner must verify receipt and name the accountable responder
   before any public enquiry invitation is approved.

## Database/editorial migration

`init_db.py` adds `publication_status` (default `draft`) and `published_at`.
Existing rows receive the draft default and remain stored. Back up the editorial
database before a production migration, confirm the backup can be restored, then
run the initializer with the database owner's environment credentials. Review
existing entries and explicitly approve/date only publishable records. New
`/admin` submissions are drafts; the current admin flow cannot approve them.

Rollback: restore the pre-migration database backup only if the migration
causes a problem, then deploy the previous verified application. Do not remove
the new columns while an application version reads them. Retain draft content.
No database was migrated in this implementation.

## Production release and rollback

The authorized publisher selects the single host and deployment trigger, closes
credential rotation/history review, verifies redirects/DNS/TLS and checks the
previous artifact can be restored. Build an immutable artifact from the approved
commit. Only after approval, build with `--allow-indexing` and set
`PUBLIC_INDEXING_ENABLED=true` for the approved production host. Confirm its
served build ID, routes, metadata, favicon, images, contact draft, robots and
HTTPS after release. Any broken critical URL, inaccurate product status,
unapproved material or unexpected data exposure stops rollout.

Rollback by restoring the retained previous immutable artifact and its matching
redirect configuration, then verify the domain, critical routes, admin security
and build ID. Never restore literal credentials, token-in-query authentication
or an unreviewed database export. Record the incident, artifact IDs and result
in the internal release log.

## Open owner gates

- Identify one canonical host, release trigger and rollback operator.
- Confirm credential rotation/revocation and access-log review; decide any Git
  history rewrite with repository owners.
- Name the legal publisher and approve real privacy/terms policies.
- Record rights/provenance for the supplied logo assets and any added media.
- Verify contact mailbox delivery, responder and service expectations.
- Approve public claims and each product's availability state.
