<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# WordPress API

Every operation of the WordPress API this CLI offers is a command of its own. Read only the group
you need: `wordpress skill show api-<group>` prints it, as does the file `api/api-<group>.md` beside
this one. Each command lists its usage and flags as `--help` prints them. A large group is cut into parts,
runs of its commands in name order: read the part whose range holds the command.

Effects: `read` changes nothing; `write` changes the service; `destructive` deletes or overwrites there.

## Groups

| Group | Read with | Commands | read | write | destructive |
|---|---|---|---|---|---|
| block-directory | `wordpress skill show api-block-directory` | 1 | 1 | 0 | 0 |
| block-patterns | `wordpress skill show api-block-patterns` | 2 | 2 | 0 | 0 |
| block-types | `wordpress skill show api-block-types` | 3 | 3 | 0 | 0 |
| blocks | `wordpress skill show api-blocks` | 11 | 6 | 3 | 2 |
| categories | `wordpress skill show api-categories` | 5 | 2 | 2 | 1 |
| comments | `wordpress skill show api-comments` | 5 | 2 | 2 | 1 |
| font-collections | `wordpress skill show api-font-collections` | 1 | 1 | 0 | 0 |
| font-families | `wordpress skill show api-font-families` | 9 | 4 | 3 | 2 |
| global-styles | `wordpress skill show api-global-styles` | 2 | 2 | 0 | 0 |
| media | `wordpress skill show api-media` | 7 | 2 | 4 | 1 |
| menu-items | `wordpress skill show api-menu-items` | 8 | 4 | 3 | 1 |
| menu-locations | `wordpress skill show api-menu-locations` | 2 | 2 | 0 | 0 |
| menus | `wordpress skill show api-menus` | 5 | 2 | 2 | 1 |
| navigation | `wordpress skill show api-navigation` | 11 | 6 | 3 | 2 |
| pages | `wordpress skill show api-pages` | 11 | 6 | 3 | 2 |
| pattern-directory | `wordpress skill show api-pattern-directory` | 1 | 1 | 0 | 0 |
| plugins | `wordpress skill show api-plugins` | 2 | 1 | 1 | 0 |
| posts | `wordpress skill show api-posts` | 11 | 6 | 3 | 2 |
| search | `wordpress skill show api-search` | 1 | 1 | 0 | 0 |
| settings | `wordpress skill show api-settings` | 2 | 1 | 1 | 0 |
| sidebars | `wordpress skill show api-sidebars` | 3 | 2 | 1 | 0 |
| statuses | `wordpress skill show api-statuses` | 2 | 2 | 0 | 0 |
| tags | `wordpress skill show api-tags` | 5 | 2 | 2 | 1 |
| taxonomies | `wordpress skill show api-taxonomies` | 2 | 2 | 0 | 0 |
| template-parts | `wordpress skill show api-template-parts` | 3 | 2 | 1 | 0 |
| templates | `wordpress skill show api-templates` | 3 | 2 | 1 | 0 |
| themes | `wordpress skill show api-themes` | 1 | 1 | 0 | 0 |
| types | `wordpress skill show api-types` | 2 | 2 | 0 | 0 |
| users | `wordpress skill show api-users` | 10 | 3 | 3 | 4 |
| widget-types | `wordpress skill show api-widget-types` | 4 | 2 | 2 | 0 |
| widgets | `wordpress skill show api-widgets` | 5 | 2 | 2 | 1 |
| wp\_pattern\_category | `wordpress skill show api-wp-pattern-category` | 5 | 2 | 2 | 1 |