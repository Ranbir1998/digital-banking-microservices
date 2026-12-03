<!-- Asset of the sdlc-assess-brownfield skill — codebase map template (Layer 1). Copy everything below this line to docs/codebase-map.md and fill it. -->

# Codebase Map — [project name]

> How this system is built. Loaded into AI context alongside product-context.md.
> Produced during brownfield discovery; kept current as the architecture changes.
> status: `draft` | `official`   (draft until the team reviews it; Lex sets official on Dev Lead approval)
> Revision: [date] · Scan depth: deep

## Module / package boundaries
| Module | Responsibility | Path |
|---|---|---|
| `<e.g. payments>` | `<what it owns>` | `src/payments/` |

## Where things live (layering)
- Entry points / routes: `<path>`
- Services / business logic: `<path>`
- Data access / repositories: `<path>`
- UI components: `<path>`
- Shared utilities: `<path>`

## Key domain entities
| Entity | Lives in | Persisted as |
|---|---|---|
| `<e.g. Order>` | `src/payments/models/order.py` | `orders` table |

## Integration points
- Databases: `<engines + what they hold>`
- Queues / events: `<names + purpose>`
- External systems: `<upstream / downstream>`

## Cross-cutting conventions
- Auth: `<how it's enforced>`
- Logging: `<library + idiom>`
- Error handling: `<pattern>`
- Config / secrets: `<where>`

## How to add a feature here
1. `<step — e.g. add a strategy class under src/payments/strategies/>`
2. `<step — wire it into the service registry>`
3. `<step — extend the endpoint + add tests in tests/payments/>`

## Canonical exemplars (copy the shape of these)
| Want to build… | Look at | Why it's the model |
|---|---|---|
| `<a new payout type>` | `src/payments/payouts/bank_transfer_payout.py` | `<clean strategy + retry + tests>` |

## Revision History

| Rev | Date | Author | Summary of changes |
|-----|------|--------|--------------------|
| 1.0 | YYYY-MM-DD | <buddy> + <user> | Initial version — draft from the brownfield assessment |
| 1.1 | YYYY-MM-DD | Lex + <Dev Lead> | Marked official — Dev Lead approval |

> status: `draft` | `official`   (same value as the header — checklist item 12 checks both)
