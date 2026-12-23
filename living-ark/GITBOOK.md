# GitBook snapshots (experimental)

Living Ark's GitHub/GitLab mirrors are unchanged. If `GITBOOK_TOKEN` is set
locally, Update Ark additionally discovers the token-accessible GitBook
organizations/spaces and copies each published revision's hierarchy and pages
into the *existing local archive* at:

`GitBook/<organization-id>/<space-id>/revisions/<revision-id>/`

Each revision includes `revision.json`, page JSON documents, and a
SHA-256 manifest. Previous revision directories remain intact. Repeated runs
of an unchanged revision check local page hashes instead of downloading pages
again. The Ark passport records `gitbook:<organization-id>/<space-id>` source
observations, using the existing deterministic node slices.

## Authentication

Create a GitBook personal API token with read access to the desired spaces.
Set `GITBOOK_TOKEN` in the local process environment before starting Ark.
Do not commit the token or put it in a passport, archive, command argument, or
GitHub Actions variable in this repository. GitBook remains optional: when
the variable is absent, the original GitHub/GitLab backup behavior applies.

API routes used: `GET /v1/orgs`,
`GET /v1/orgs/{organizationId}/spaces`,
`GET /v1/spaces/{spaceId}/content`,
`GET /v1/spaces/{spaceId}/content/page/{pageId}`.
Pagination is followed for organization and space discovery.

## Scope and recovery

Only the **published** content tree and API page payloads are captured.
This is a source-material snapshot, **not** a one-click GitBook restore.
The revision metadata includes file references/URLs but this initial
implementation does **not** download asset binaries, unpublished drafts,
change requests, comments, site branding, redirects or analytics. A second
revision request rejects a capture if pages changed mid-run. Partial captures
remain in `staging/` for diagnosis, never recorded as successful snapshots.

GitBook's existing GitHub synchronization may already copy Markdown to a
repository mirrored by Ark. These snapshots separately preserve GitBook-native
page IDs, hierarchy, and revision metadata rather than assuming Git sync
equates to a full GitBook backup.

## Verification status

The new adapter has fixture tests in `test_gitbook.py`, but has not been
field-tested against a locally supplied API token or a full live archive.
Before release: test authenticated discovery, long/page-rich spaces, stable
repeat captures, changed revisions, and restoring page metadata manually.
Update `release.json` and the Ark installer distribution only after those
checks. The repository's published 3.6 installer does not include this adapter.
