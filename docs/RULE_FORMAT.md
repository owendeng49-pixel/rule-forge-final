# Rule format

A project contains typed inputs and ordered rules.

```json
{
  "name": "Shipping policy",
  "inputs": [
    {
      "name": "order_total",
      "label": "Order total",
      "type": "number",
      "default": 0
    }
  ],
  "rules": [
    {
      "id": "free-shipping",
      "name": "Free shipping over $50",
      "priority": 100,
      "enabled": true,
      "match": "all",
      "conditions": [
        {"field": "order_total", "operator": "gte", "value": 50}
      ],
      "actions": [
        {"field": "shipping_cost", "operation": "set", "value": 0}
      ],
      "else_actions": []
    }
  ]
}
```

## Input types

- `number`
- `text`
- `boolean`
- `date`
- `select`

## Condition operators

Equality and comparison: `eq`, `neq`, `gt`, `gte`, `lt`, `lte`, `between`

Text and collections: `contains`, `not_contains`, `starts_with`, `ends_with`, `in`, `not_in`, `regex`

Presence and booleans: `exists`, `not_exists`, `is_true`, `is_false`

Dates: `before`, `after`

## Action operations

- `set`
- `append`
- `increment`
- `decrement`
- `multiply`

Rules run from lower priority to higher priority. A higher-priority rule can intentionally override a general default. Different values written to the same field at the same priority are reported as a conflict.
