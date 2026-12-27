# Brands

<!-- Generated. Do not edit by hand. -->

When the person says "which brand am I on", "add a brand for my new shop", "set up a brand for my client".

The rules in [SKILL.md](../SKILL.md) come first.

## Your brands

1. `get_current_brand`: The brand this connection acts on, the person's other brands (`brands`) and what is left to set up (`include=setup`). Another brand's id goes in `brandId` on any call.
2. `list_brands`: Every brand the person can open, with its id, when they ask which brands they have or want another one's id. `include=connections` adds each brand's connected accounts.
3. `get_brand_settings`: One brand's name, website, time zone and business profile, when the person asks how a brand is set up.
4. `create_brand`: A new brand for another business or a client: `name`, and its `timezone` and `website` when the person gives them. Send `dryRun: true` first and say what it makes.
