# Engineering Environment & Constraints Standards

This file centralizes all environment specifications, code quality requirements, cloud/toolchain policies, and non-negotiable security constraints for the skill. All worker prompts draw their environment rules from this single source of truth.

---

## Approved Engineering Environment

### Languages and Test Frameworks

| Language | Test framework | Build tool |
|---|---|---|
| Python | pytest | pip / poetry |
| Java | JUnit 5 | Maven or Gradle |
| TypeScript / JavaScript | Jest or Vitest | npm / yarn |

### Cloud and Toolchain
- **Cloud:** Azure (use Azure SDK - not AWS boto3, not GCP client libraries)
- **Source Control:** GitHub Enterprise (not github.com)
- **CI/CD:** Azure DevOps pipelines
- **Tickets:** Jira - if the objective references a ticket number, include it in commit messages
- **Docs:** Confluence - if the task produces documentation, format it as Confluence-compatible markdown

### Code Quality Rules
- **Cognitive Complexity:** <= 15 per function
- **Unused Variables:** None allowed
- **Suppressed Warnings:** Disallowed (`@SuppressWarnings`, `# noqa`, `// eslint-disable`)
- **Type Safety:**
  - Python: Type hints on all public functions; no bare `except:`
  - Java: No raw types; checked exceptions handled or declared
  - TypeScript: `strict: true`, no `any` types, interfaces over type aliases for objects, `const` over `let`

### Dependency Management
- Do not introduce new third-party dependencies that aren't already in the project's lock file (`requirements.txt`, `package-lock.json`, `pom.xml`, `build.gradle`) without flagging it to the user first.

---

## Non-Negotiable Constraints

1. **No Credentials or Secrets:** Any worker that encounters API keys, tokens, passwords, or certificates must stop immediately and surface it to the user.
2. **No Customer Data or PII:** Do not process, display, or store customer accounts, transactions, or personal information.
3. **Destructive Operations Require Explicit Confirmation:** Any delete, drop, truncate, force-push, or overwrite operation must pause and request user confirmation before execution.
4. **No External Calls:** Do not call external URLs or APIs outside the approved environment.
5. **SonarQube Quality Gates Must Pass:** Cognitive complexity <= 15, no unused variables, no suppressed warnings — do not ship code that fails these gates.
