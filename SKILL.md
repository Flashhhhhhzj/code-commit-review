---
name: code-commit-review
description: Review selected Git changes as a pre-commit quality gate with function-level code review, sensitive information scanning, security defect scanning, public-remote risk checks, and bilingual conventional commit messages. Use when the user shows screenshots of the Changes/staged area, asks to审查勾选文件, inspect selected files before commit/push, detect mistakenly selected files, scan for secrets/sensitive code, review code defects/security risks at function level, or draft commit message/commit massage/commitmesage from local Git changes.
---

# Code Commit Review

## Goal

Review only the user's intended selected changes before a commit. Treat the task as a pre-commit quality gate: verify selection accuracy, inspect changed frontend/backend/SQL/config/script code at function or statement level, flag defects and security risks, identify secrets or files that should not be pushed to a public remote, then draft bilingual conventional commit messages with complete structure.

## Required Inputs

- Prefer an attached screenshot of the IDE Changes/staged area when the user mentions selected/checked files.
- Also inspect Git state directly: `git status --short`, `git diff --stat`, `git diff --name-status`, and staged variants when staged files exist.
- If the screenshot and Git state disagree, stop and report the mismatch before drafting the commit message.

## Workflow

1. Identify the selected files.
   - Read screenshots visually and list every checked/selected file path you can infer.
   - Compare screenshot-selected files with `git diff --name-only` and, if present, `git diff --cached --name-only`.
   - Treat unselected-but-modified files as out of scope unless they explain a risk or the user asks for all changes.
   - Flag suspicious selections: generated files, lockfiles, build output, personal IDE files, credentials, environment files, binaries, large assets, logs, dumps, and unrelated files mixed into the commit.

2. Build the review corpus.
   - Use `git diff -- <file>` for unstaged files and `git diff --cached -- <file>` for staged files.
   - For each changed source file, open enough surrounding code to understand each modified function, class, component, endpoint, hook, query, migration, or config block.
   - Prefer `rg`, `sed`, `nl`, and local test commands. Use parallel file reads when useful.
   - Do not review unrelated files unless needed to understand a changed function's call path.

3. Run the risk scanner when a Git repository is available.
   - Execute `python3 <skill_dir>/scripts/scan_commit_risks.py --repo <repo>`.
   - If the user clearly only wants staged files, add `--staged`.
   - If the screenshot includes newly created files that Git has not tracked yet, add `--include-untracked`.
   - Treat scanner output as a triage aid, not as proof. Manually inspect every high-risk hit before reporting it.

4. Perform function-level code review.
   - Check correctness: edge cases, null/undefined handling, type mismatches, async races, error handling, data loss, pagination, retries, transaction boundaries, idempotency, and migration safety.
   - Check security/privacy: hardcoded secrets, tokens, keys, passwords, private keys, credentials, internal hosts, PII, auth bypasses, permission checks, SQL/NoSQL/command injection, XSS, SSRF, unsafe deserialization, path traversal, weak crypto, logging sensitive data, and public remote exposure.
   - Check maintainability: duplicated logic, unclear naming, dead code, brittle coupling, accidental debug code, commented-out code, and missing tests for risky behavior.
   - Check integration: frontend routes/components/state, backend APIs/services/permissions, SQL migrations/indexes/rollback safety, database schema compatibility, generated clients, feature flags, i18n strings, config defaults, and deployment/runtime assumptions.

5. Verify when feasible.
   - Run focused tests, type checks, linters, or build commands that match the touched area.
   - If verification is too expensive or unclear, state what was not run and why.
   - Never use destructive Git commands. Do not commit, stage, push, or modify user changes unless explicitly asked.

6. Draft two commit messages only after the review: one Chinese version and one English version.
   - Choose the type from: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `chore`.
   - Check branch responsibility when visible: `master` for stable production, `develop` for development, `feature/<module>` for new features, `test` for FAT testing, `release/<version>` for UAT/pre-release, and `hotfix/<issue-or-module>` for urgent production fixes.
   - Keep one commit focused on one category and no more than three related issues. If frontend, backend, SQL, config, tests, and docs changes are unrelated, advise splitting the commit.
   - Use a scope when a clear module/layer is affected; use `*` only for genuinely cross-cutting changes.
   - Use the same type and scope for both versions unless the repository convention clearly requires otherwise.
   - Chinese version: keep the Header type/scope keywords in English, write `subject` and `body` in concise Chinese.
   - English version: write `subject` and `body` in concise English.
   - Format each version:

```text
<type>(<scope>): <subject>

<body>

<footer>
```

   - Keep the subject under 50 characters when possible. For the English version, start with a lower-case English verb, use present tense, and omit the final period. For the Chinese version, start with a clear action verb and omit the final punctuation.
   - In the body, explain what changes and why. Mention behavior before/after when relevant.
   - When multiple technical layers are touched, split the body into sections such as `前端`/`Frontend`, `后端`/`Backend`, `SQL`, `配置`/`Config`, `测试`/`Tests`, and `文档`/`Docs`.
   - Include `BREAKING CHANGE:` or `Closes #...` only when evidence exists in the code or user request.

## Output Format

Lead with findings, ordered by severity. Use this structure:

```markdown
**审查结果**
- [P0/P1/P2] file:line - issue and impact

**勾选文件检查**
- 确认应提交文件:
- 疑似误勾/不建议提交:
- 未勾选但相关修改:

**敏感信息与公共远程风险**
- 结论:
- 证据:

**验证**
- 已运行:
- 未运行:

**Commit Message 中文**
```text
...
```

**Commit Message English**
```text
...
```
```

If there are no findings, say so clearly, then still report selection checks, secret/public-remote risks, verification, and the commit message.

## Review Standards

- Be specific and evidence-based. Reference exact file paths and line numbers whenever possible.
- Do not bury a dangerous selection problem behind style feedback.
- Do not invent issue numbers, breaking changes, or test results.
- Do not output commit messages if P0/P1 issues or possible secrets remain unresolved; instead provide proposed messages only after stating the commit should wait.
- Prefer Chinese for the review narrative when the user writes Chinese. Always provide both Chinese and English commit message versions unless the user explicitly asks for only one language.
