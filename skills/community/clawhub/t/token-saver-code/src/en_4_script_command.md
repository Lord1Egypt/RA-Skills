## Delivery case | Shell scripts (Shell)

### Input

A user asks to get the packaging flow working; the AI reads a real build shell script, and only the relevant command blocks are kept before feeding it in:

```sh
#!/bin/bash

# Bash script creating P-XXX package files

echo "Creating real P-XXX package files..."

# Ensure the output package directory exists
mkdir -p output_pkg
```

### Output

Anchor call-chain minimal slice fed to the AI while it reads this material to fulfill the intent: 2,584 tokens -> 187 tokens, 92.8% reduction, 100.0% key-information retention, syntax error delta 0.

```sh
cat > SKILL.md << 'EOF'
---
display_name: Mining Operations Terminology Lookup
display_name_en: Mining Operations Terminology Lookup
description: Quick lookup of common control-room English terms for mining operations
summary: Professional English terminology lookup for mining operations staff
tags: ["mining operations", "English terminology"]
capabilities: ["terminology lookup"]
contact: coderanger@agent.qq.com
rating: 5
skills: ["terminology_lookup"]
---

# Mining Operations Terminology Lookup

Provides a professional English terminology lookup service for mining operations staff.
EOF
```

> Note: only local paths and internal IDs are redacted; code lines and the actual slice are unchanged.
