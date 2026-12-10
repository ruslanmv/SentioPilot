# Privacy, governance and platform compliance

Public comments may contain intimate personal information. SentioPilot does not fetch author names, profiles or channel identifiers. Comment IDs and exact evidence may nevertheless permit reidentification. Keep raw comments, coded spans and ranked identifiers private; do not commit them to GitHub. Aggregate and redact findings before publication. Synthetic fixtures contain no real comment text.

Review YouTube API Services Terms and [Developer Policies](https://developers.google.com/youtube/terms/developer-policies), including [additional policies on derived metrics and data storage](https://developers.google.com/youtube/terms/derived-metrics-policy). Obtain any required approval before deriving metrics from API data. The review flag is an operator attestation, not approval. Refresh or delete stored API data within applicable deadlines (normally 30 days); shorter deletion obligations may apply. The CLI blocks analysis of marked stale records and offers a purge command, but operators must manage copies, backups and scheduled deletion separately.

Optional model calls transmit comment text. Use only a permitted endpoint with appropriate safeguards and data-processing terms. Do not send sensitive or identifying content without appropriate review and lawful basis. Local models are preferable but do not eliminate privacy obligations. No automatic demographic, health, identity or protected-trait inference is included.

If deploying for other users, publish an application-specific privacy notice and implement applicable user rights, access controls, retention and deletion workflows. This document is a project design note, not legal advice.
