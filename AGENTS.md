# AGENTS.md

Keep this file a short context router. Put product truth in `BUSINESS.md` and
focused `business/*` modules instead of expanding this file.

## Local rules

- Preserve durable user explanations and corrections in the appropriate local
  source of truth during the same task.
- Add project-specific routing here only when it prevents repeated mistakes or
  unnecessary context loading.
- Write authored code, comments, notes, docs, plans and commit messages in English
  unless the user explicitly requests another language; preserve verbatim source data.

- For CLI commands, local installation and releases, read README.md and the
  relevant scripts/* owner. Preserve the neighbouring CLI conventions documented
  there; documentation alone does not satisfy a request for a working CLI.
- Before making the repository public or publishing a public release, read
  `business/google-publication.md` and complete its content-and-history privacy
  preflight. Public visibility authorization is not consent to expose private
  identifiers or user data.
