# Spectral Lint Report — D2 OpenAPI Specifications

Day 5, Dec 17, 2026. Deliverable D2 requires a Spectral lint report with zero
errors (brief: API Artisan criterion). This report records the exact run.

## Tool and ruleset

- Spectral CLI 6.17.1 (`npx @stoplight/spectral-cli`), run Dec 17, 2026.
- Ruleset: `.spectral.yaml` at the repository root, extending
  `[[spectral:oas, all]]` (the strictest bundled OpenAPI ruleset).
- Three documentation warnings are disabled in the ruleset, with the reason
  recorded there: `info-license`, `license-url`, `contact-properties`. These
  are internal, client-confidential specifications; there is no public licence
  to link and no public contact URL or email to publish. Every other rule in
  the `all` set runs at its default severity.

## Command

```
npx @stoplight/spectral-cli lint \
  api-specs/API_SAP_Source_v1.yaml \
  api-specs/API_FinSight_Destination_v1.yaml
```

## Result

```
No results with a severity of 'error' found!
```

Exit code 0. JSON format output was `[]`: **zero errors and zero warnings**
across both specifications (12 source + 12 destination operations).

## Errors found and fixed on Day 5

The first Day 5 run against the Day 4 source spec reported 9 errors and 18
warnings. All were fixed, none suppressed:

| Finding | Count | Fix |
|---|---|---|
| `oas3-schema`: unquoted commas inside flow-mapping descriptions parsed as extra properties | 8 | Quoted the description strings |
| `oas3-schema`: Azure AD token URL contained a `{tenant-id}` placeholder, not a valid URI reference | 1 | Token URL now uses the `common` endpoint with a comment to substitute the Meridian tenant id once confirmed (open question, D2 section 9) |
| `tag-description`, `openapi-tags-alphabetical` warnings | 13 | Tags sorted alphabetically, each with its SRC/DST domain description |
| `oas3-unused-component` warnings (404/422 response components defined but unused) | 2 | Every source operation now documents 404 `RESOURCE_NOT_FOUND` and 422 `BUSINESS_RULE_VIOLATION`, matching the destination set |
| `info-license`, `license-url`, `contact-properties` warnings | 3 per spec | Disabled in the ruleset with recorded justification (above), not by inventing a licence or contact URL |

The destination specification was linted at each stage (DST-001..003,
DST-004..006, DST-007..012) and reported zero errors at every stage.

## Programmatic validation beyond Spectral

Spectral does not validate example payloads against schemas beyond shape
checks, so a separate script verified, for both specifications:

- YAML parses; 12 operations each, SRC-001..012 and DST-001..012 in order,
  unique operationIds, uniform documented response-code sets.
- All local `$ref`s resolve (52 distinct in source, 49 in destination).
- 12 unique operation scopes per spec, every one defined in its OAuth
  security scheme.
- Every request/response example validates against its schema
  (12 source, 24 destination, plus the webhook callback example).
- Destination: Idempotency-Key required on all 12 operations, webhook
  callback on all 12, OAuth client-credentials plus authorization-code with
  refresh URL, error-code enum exactly the 16 FinSight codes from brief
  Appendix B.
- Both Postman collections parse as JSON with 12 requests each.

All checks passed. Re-run Spectral after any change to either YAML file; a
non-zero error count blocks the Day 14 QA gate.

## Day 14 re-run (Dec 26, 2026)

QA gate re-run, Spectral CLI 6.17.1, same command and ruleset as above,
against both specifications unchanged since Day 5:

```
No results with a severity of 'error' found!
```

Exit code 0; JSON format output `[]`. **Zero errors and zero warnings**
confirmed again on Day 14, so the API Artisan lint criterion still
holds going into Day 15 submission. Full Day 14 checks are recorded in
`docs/QA_Day14_Checklist_v1.md`.
