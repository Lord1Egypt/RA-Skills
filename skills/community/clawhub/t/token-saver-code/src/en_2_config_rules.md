## Delivery case | Config & rule files (YAML/rules)

### Input

A user states the desired output constraints; the AI reads a real YAML config file to follow the rules, and only the active keys are kept before feeding it in:

```yaml
applications:
  - name: Dashboard
    locator: app_locator_1
  - name: Factory Assistant
    locator: app_locator_2
```

### Output

Anchor call-chain minimal slice fed to the AI while it reads this material to fulfill the intent: 82 tokens -> 81 tokens, 1.2% reduction, 100.0% key-information retention, syntax error delta 0.

```yaml
applications:
  - name: Dashboard
    locator: app_locator_1
  - name: Factory Assistant
    locator: app_locator_2
```

> Note: only local paths and internal IDs are redacted; code lines and the actual slice are unchanged.
