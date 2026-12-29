# No .gitignore, so agent worktrees show up as untracked files

Severity: low. Source: `.planning/audits/drift-2026-12-29.md` D10, checked at `8b48d25`.

## Evidence
- The main checkout lists `?? .claude/`; it holds full worktree copies of the repo, one `git add -A` away from a commit.
- It also skews dup-sweep: in the main checkout it reported 7 clones / 915 lines, every listed pair a file against its own worktree copy. The clean tree has 0.

## Do
Add a `.gitignore` with `.claude/worktrees/`, `.codegraph/`, `__pycache__/` and `.DS_Store`. In agent-board, dup-sweep should ignore `**/.claude/worktrees/**`: it runs with `--no-gitignore`, so a .gitignore here does not fix the count.
