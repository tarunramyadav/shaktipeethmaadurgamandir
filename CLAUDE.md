# Working on this repo

- **Changes made by hand go through a pull request.** Create a branch, commit, push the branch, and open a PR
  against `main` for Tarun to review and merge. Do not push hand-made changes straight to `main`.
- **The scheduled "Mandir website sync"** (see `tools/RUNBOOK.md`) is the one exception: it copies content
  from the admin page and pushes to `main` directly, so daily shringar photos appear without waiting.
- The site is built from `tools/index.html` + `tools/snapshot.json` with `sh tools/deploy.sh`; never hand-edit
  the built `index.html`, `sw.js` or `img/` in the repo root.
- Commit as `Tarun Yadav <tarunramyadav@users.noreply.github.com>`.
