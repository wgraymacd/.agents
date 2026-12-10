---
paths:
  - "**/*.ts"
  - "**/*.tsx"
  - "**/*.js"
  - "**/*.jsx"
  - "**/*.mjs"
  - "**/*.cjs"
  - "**/tsconfig*.json"
  - "**/package.json"
---
# TypeScript (read only when touching TS/JS)
- Use the package manager indicated by the lockfile; no global installs.
- Run `tsc --noEmit` and the project's lint + test scripts before finishing.
- No `any` unless justified in a comment.

