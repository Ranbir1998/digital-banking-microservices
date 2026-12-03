---
name: sdlc-stack-java
description: >-
  Java (Spring Boot) guidelines: structure, recipes, secure coding, pitfalls. Use when writing,
  reviewing or testing Java code.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: knowledge
  buddies: "cody, tess, aldo, rex"
  phase: "any"
  source: sdlc-pack
  version: "1.42.0"
  generated-from: "framework/guidelines/java.md"
  source-digest: "77b39ccb60007976"
---

# sdlc-stack-java — Java (Spring Boot) guidelines

> Generated from `framework/guidelines/java.md` — do not edit here. To change it: edit the source, list it in `.framework-customized`, run `python framework/scripts/knowledge_skills.py` and commit both.

> **When does Cody load this?** Whenever an approved spec targets a Java/Spring Boot backend. Assumes
> **Spring Boot 4.x** (4.1 current; 3.x left open-source support on 2026-06-30), Spring Framework 7,
> Spring Security 7, Jakarta EE 11, Jackson 3, Hibernate 7, and Maven or Gradle as build tool.
> **Java 21 or 25** (an LTS; Boot 4's floor is 17). On an existing Boot 3 codebase, follow the
> project's version (`agent.md §12.2`) and plan the upgrade with the Spring Boot 4.0 Migration Guide —
> do not mix the two APIs in one module.

---

## How to use this skill

1. Read this index — not the topic files — to find what the change needs (the *Covers* column lists the sections inside each topic).
2. Open **only** the topic files the change touches (a new endpoint: the endpoint recipe, its error handling and the security topics it touches — not the whole guide).
3. Code that handles external input, auth, data or secrets: always read the **Security-sensitive patterns › Secure coding approach** topic and the topics for the risks involved.
4. Adding files or folders: also read **1. Canonical Folder Structure**.
5. Before you hand the change over (self-review): read **3. Common Pitfalls**.
6. Follow the recipe's structure; don't invent a new pattern where one exists here.

## Topics

| Topic | Covers | File | Size |
|---|---|---|---|
| 1. Canonical Folder Structure |  | [references/01-canonical-folder-structure.md](references/01-canonical-folder-structure.md) | 3 KB |
| 2. Recipes › Recipe: Dependencies (Spring Boot 4 starters) | Recipe: Dependencies (Spring Boot 4 starters) | [references/02-recipe-dependencies-spring.md](references/02-recipe-dependencies-spring.md) | 3 KB |
| 2. Recipes › Recipe: New Endpoint |  | [references/03-recipe-new-endpoint.md](references/03-recipe-new-endpoint.md) | 3 KB |
| 2. Recipes › Recipe: New Service / Domain Logic |  | [references/04-recipe-new-service-domain.md](references/04-recipe-new-service-domain.md) | 2 KB |
| 2. Recipes › Recipe: New Data Model / Entity |  | [references/05-recipe-new-data-model-entity.md](references/05-recipe-new-data-model-entity.md) | 3 KB |
| 2. Recipes › Recipe: Error Handling |  | [references/06-recipe-error-handling.md](references/06-recipe-error-handling.md) | 4 KB |
| 2. Recipes › Recipe: Logging |  | [references/07-recipe-logging.md](references/07-recipe-logging.md) | 2 KB |
| 2. Recipes › Recipe: Configuration |  | [references/08-recipe-configuration.md](references/08-recipe-configuration.md) | 2 KB |
| 2. Recipes › Recipe: Security (resource server, CORS, CSRF) |  | [references/09-recipe-security-resource.md](references/09-recipe-security-resource.md) | 3 KB |
| 2. Recipes › Recipe: Testing |  | [references/10-recipe-testing.md](references/10-recipe-testing.md) | 7 KB |
| Security-sensitive patterns › Overview |  | [references/11-security-sensitive-patterns.md](references/11-security-sensitive-patterns.md) | 1 KB |
| Security-sensitive patterns › Secure coding approach |  | [references/12-secure-coding-approach.md](references/12-secure-coding-approach.md) | 5 KB |
| Security-sensitive patterns › SQL injection |  | [references/13-sql-injection.md](references/13-sql-injection.md) | 1 KB |
| Security-sensitive patterns › OS command injection |  | [references/14-os-command-injection.md](references/14-os-command-injection.md) | 1 KB |
| Security-sensitive patterns › Broken access control / IDOR |  | [references/15-broken-access-control-idor.md](references/15-broken-access-control-idor.md) | 1 KB |
| Security-sensitive patterns › Secrets handling |  | [references/16-secrets-handling.md](references/16-secrets-handling.md) | 1 KB |
| Security-sensitive patterns › Insecure deserialization |  | [references/17-insecure-deserialization.md](references/17-insecure-deserialization.md) | 1 KB |
| Security-sensitive patterns › XML external entities (XXE) |  | [references/18-xml-external-entities-xxe.md](references/18-xml-external-entities-xxe.md) | 1 KB |
| Security-sensitive patterns › SSRF |  | [references/19-ssrf.md](references/19-ssrf.md) | 4 KB |
| Security-sensitive patterns › Input validation & output encoding |  | [references/20-input-validation-output.md](references/20-input-validation-output.md) | 1 KB |
| Security-sensitive patterns › Authentication & token validation |  | [references/21-authentication-token.md](references/21-authentication-token.md) | 2 KB |
| Security-sensitive patterns › Password storage |  | [references/22-password-storage.md](references/22-password-storage.md) | 3 KB |
| Security-sensitive patterns › Cryptography & secure randomness |  | [references/23-cryptography-secure.md](references/23-cryptography-secure.md) | 2 KB |
| Security-sensitive patterns › Path traversal & file upload |  | [references/24-path-traversal-file-upload.md](references/24-path-traversal-file-upload.md) | 2 KB |
| Security-sensitive patterns › Mass assignment & excessive data exposure |  | [references/25-mass-assignment-excessive.md](references/25-mass-assignment-excessive.md) | 1 KB |
| Security-sensitive patterns › Rate limiting & resource consumption |  | [references/26-rate-limiting-resource.md](references/26-rate-limiting-resource.md) | 2 KB |
| Security-sensitive patterns › CORS, CSRF & security headers |  | [references/27-cors-csrf-security-headers.md](references/27-cors-csrf-security-headers.md) | 1 KB |
| Security-sensitive patterns › Security logging & error handling |  | [references/28-security-logging-error.md](references/28-security-logging-error.md) | 3 KB |
| Security-sensitive patterns › Regular-expression DoS (ReDoS) |  | [references/29-regular-expression-dos-redos.md](references/29-regular-expression-dos-redos.md) | 1 KB |
| Security-sensitive patterns › Supply chain & dependencies |  | [references/30-supply-chain-dependencies.md](references/30-supply-chain-dependencies.md) | 2 KB |
| 3. Common Pitfalls |  | [references/31-common-pitfalls.md](references/31-common-pitfalls.md) | 3 KB |
| 4. Integration with the SDLC Framework | Specs → Code; OpenAPI Alignment; Test ↔ test_preview Mapping; ADR Compliance; CI Integration | [references/32-integration-with-the-sdlc.md](references/32-integration-with-the-sdlc.md) | 3 KB |
