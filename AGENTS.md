# NEXUS AI repository guidance

- Keep existing changes intact and commit only the files for the current phase.
- Make every execution claim traceable to actual evidence. Label fixtures and
  unverified integrations.
- Use local disposable fixtures for testing. Never take external deployment,
  publishing, merge, or credential actions as part of a default workflow.
- Keep defensive review distinct from offensive testing. Human approval is
  required for delivery and never substitutes for passing validation.
- Do not store credentials, local databases, or dependency environments in Git.
