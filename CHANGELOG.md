# Changelog

## v0.8.0 (2026-11-30)

### Feat

- LaTeX hooks for citation spacing, chktex and undefined references in the build log

### Fix

- LaTeX hooks catch hard-wrapped citations, broken .chktexrc and wrapped non-ASCII log keys

## v0.7.1 (2026-11-09)

### Fix

- refresh uv.lock in the release bump commit

## v0.7.0 (2026-11-09)

### Feat

- Claude Code plugin, checks every markdown file Claude writes
- doc-check-code-refs, symbol links keep their line anchor on the definition

## v0.6.0 (2026-11-03)

### Feat

- doc-check-links, every file reference in markdown is a link that resolves

## v0.5.2 (2026-10-20)

### Fix

- resolve src-layout packages in doc-check-py-imports (#13)

## v0.5.1 (2026-06-19)

### Fix

- env-vars skips ClassVar attributes on BaseSettings (#10)

## v0.5.0 (2026-06-19)

### Feat

- recursive Makefile discovery with per-directory scoping

### Fix

- per-block opt-out for conceptual trees in doc-check-trees (#9)
- recursive default excludes for nested venvs (#8)
- cd-refs skips quoted vars and placeholder-URL clones (#5, #7)

## v0.4.0 (2026-06-19)

### Feat

- add env-vars and endpoints doc checks (#6)

## v0.3.0 (2026-06-18)

### Feat

- add doc-check-trees hook for stale ASCII project-trees (#4)

## v0.2.1 (2026-06-18)

### Fix

- don't flag clone-then-cd install idiom in cd-refs check
- pass make-refs check when no refs exist and no Makefile

## v0.2.0 (2026-06-11)

### Feat

- support [tool.doc-checks] in pyproject.toml as config source

## v0.1.1 (2026-06-11)

### Fix

- **ci**: extract lychee binary from nested tarball directory
- **ci**: python 3.13 for consumer job, lychee 0.24.2 to match config

## v0.1.0 (2026-06-11)

### Feat

- doc-check pre-commit hooks (make refs, cd refs, py imports, mermaid, lychee)

### Refactor

- convert to consumable pre-commit hook repo
