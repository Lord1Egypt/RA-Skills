# The documentation site

A documentation site in `docs/`, built and deployed to GitHub Pages by a
workflow on every push to the default branch. It carries what is too long for
the README, so the README stays a short front door that links to the site.

## Before making one

- **Private repository:** ask first. Pages needs a paid plan there, and the
  published site is usually public even though the code is not.
- **A site or a docs generator is already there:** keep it. Add only what it
  lacks, such as the deploy workflow.
- **Not on GitHub:** see [Another host](#another-host).
- **A small tool whose README says it all:** a site is still the default. Turn it
  off with `"parts": { "site": false }`.

## The site's files

| File | What it is | Template |
| --- | --- | --- |
| `docs/_config.yml` | title, description and `menu_position` | [docs-config.yml](../templates/docs-config.yml) |
| `docs/_layouts/default.html` | the page with its fixed menu | [docs-layout.html](../templates/docs-layout.html) |
| `docs/_includes/head-custom.html` | the favicon link | [head-custom.html](../templates/head-custom.html) |
| `docs/_includes/site-menu-link.html` | one entry of the menu | [site-menu-link.html](../templates/site-menu-link.html) |
| `docs/_data/menu.yml` | the menu's one list of pages | [docs-menu.yml](../templates/docs-menu.yml) |
| `docs/assets/site-menu.css` | the menu's styles | [site-menu.css](../templates/site-menu.css) |
| `docs/assets/site-menu.js` | the menu's small script | [site-menu.js](../templates/site-menu.js) |
| `docs/index.md` | the home page | [docs-index.md](../templates/docs-index.md) |
| `docs/favicon.ico` | or `favicon.png`, from `assets/icon.svg` | [graphics.md](graphics.md) |
| `docs/images/` | screenshots and labelled diagrams, when there are any | [graphics.md](graphics.md) |
| `docs/<page>.md` | one page per topic too long for the README | |
| `.github/workflows/pages.yml` | builds and deploys the site | [pages.yml](../templates/pages.yml) |

- GitHub's Jekyll action builds the Markdown with the Primer theme
  (`_config.yml`). Links between pages use the `.md` names, as on GitHub; the
  build turns them into page links.
- The workflow copies `assets/logo.svg` and `assets/icon.svg` to the site's top,
  so a page shows the logo as `logo.svg` with no second copy in `docs/`.
- In `_config.yml`, keep the title and description in double quotes, and write a
  double quote inside them as `\"`.
- A file or folder whose name starts with `_` or `.` is not published. Jekyll
  reads the four the site uses (`_config.yml`, `_layouts/`, `_includes/`,
  `_data/`) to build the pages.
- Copy the layout and the menu link as they are. Their `{{ ... }}` and
  `{% ... %}` are Jekyll's own, not placeholders of this skill.

### Another generator

When the request, the settings (`site.generator`) or the project names one
(MkDocs, Docusaurus, VitePress, Astro and others), use it, with its own menu set
so that it stays fixed. From the workflow, keep the triggers, the permissions,
the concurrency group and the `deploy` job. Replace the build steps with the
generator's own, and let the build job's last step be `upload-pages-artifact`
with the folder it built.

Most generators need the path the site is served under: `/<repo>/`, or `/` on a
custom domain.

## The menu

Every site the skill makes has a menu that stays in place while the page
scrolls. An existing site keeps a fixed menu it already has. One without gets
one.

### Where it goes

Decide in this order, and stop at the first that applies:

1. **What the request or `site.menu` names**: the side or the top.
2. **What the theme or generator already has**: use its own menu, set so that it
   stays fixed, and never add a second one beside it.
3. **The side (left)**, when the pages are nested in categories, or the menu has
   more than six entries, or the pages are long enough that a reader needs their
   sections listed.
4. **The top**, for a site of a few short pages with no categories.

### The list of pages

`_data/menu.yml` is the menu's one list. Each entry is a `title` and either a
`page`, the file in `docs/` it opens, or a `url`, for anything else, such as the
demo. An entry with `pages` in their place is a category:

```yaml
- title: Home
  page: index.md
- title: Guides
  pages:
    - title: Installing
      page: guides/installing.md
    - title: Settings
      page: guides/settings.md
- title: Demo
  url: /demo/
```

Replace `{{MENU_ENTRIES}}` with the list, and `{{MENU_POSITION}}` in
`_config.yml` with `side` or `top`. A page added later goes in the list too.

- `site-menu.css` takes its colors from one short list at its top. Change that
  list to restyle the menu, keeping each text color at a contrast of 4.5 to 1 or
  more.
- `site-menu.js` is small and optional: every page can be reached without it.
- No framework, and nothing loaded from another site.

### How the menu and the page behave

Hold any change to the menu, or another menu used in its place, to this:

- **The menu never covers the text.** A jump to a heading stops below a top bar.
  A side menu taller than the window scrolls by itself.
- **Where the reader is.** The current page is marked, for the eye and with
  `aria-current="page"`. Categories open and close, and the current page's
  category is open at the side and marked at the top. At the side, a page with
  three or more level 2 sections lists them under its entry, and the one being
  read is marked as the page scrolls.
- **Narrow screens** (under 768 pixels wide): either menu becomes a fixed bar at
  the top with one labelled button that says whether the menu is open
  (`aria-expanded`). Escape, a press outside it, or choosing a link closes it,
  and the focus goes back to the button.
- **Without JavaScript** the menu is a plain list at the top of a narrow page.
- **Keyboard and screen reader:** a "Skip to content" link comes first, the menu
  is a named `<nav>` and the page a `<main>`, the focus ring is always visible,
  every target is at least 44 pixels high on a touch screen, and text has a
  contrast of at least 4.5 to 1.
- **No sideways scrolling,** down to 320 pixels wide and at 200 percent zoom.
  Wide tables and code blocks scroll inside their own box, pictures shrink to
  fit, and a line of text stays under about 80 characters.
- **Motion** is dropped for a reader who asks for less of it, and the menu is
  left out when the page is printed.

## The workflow

[../templates/pages.yml](../templates/pages.yml), as
`.github/workflows/pages.yml`:

- runs on a push to the default branch (`{{BRANCH}}`), and by hand
  (`workflow_dispatch`);
- `permissions`: `contents: read`, `pages: write`, `id-token: write`, and no
  more;
- one `pages` concurrency group, with `cancel-in-progress: false`, so a queued
  deploy waits for the one running;
- `build`: checks the repository out, builds `docs/` into `_jekyll`, assembles a
  fresh `_site` with the logo, the icon and the demo, and uploads it;
- `deploy`: `actions/deploy-pages`, in the `github-pages` environment.

Replace `{{DEMO_SOURCE}}` with the folder the preview runs from (for example
`src`), or delete the "Add the demo" step and its comment when there is no
preview. A preview that needs a build gets its build steps before that one, and
`{{DEMO_SOURCE}}` is the folder they write.

The action versions in the template are major versions. Check the newest one with
`gh api repos/actions/deploy-pages/releases/latest --jq .tag_name`, and pin to a
commit where the project's rules ask for that.

## The address

```text
https://<owner>.github.io/<repo>/        the site
https://<owner>.github.io/<repo>/demo/   the demo, when there is a preview
```

- **`site.url` in the settings** wins, such as a custom domain. The domain itself
  is set in the repository's Pages settings.
- **`<owner>`, always in lower case** (`AcmeCorp` gives `acmecorp`), is the first
  of these that applies:
  1. the owner in the remote's URL (`git remote get-url origin`);
  2. the owner the request names;
  3. the signed-in account: `gh api user --jq .login`. Say which one was used.
- **`<repo>`** is the repository's name on GitHub: the name in the remote's URL,
  else the folder's name.
- **A repository named `<owner>.github.io`** is the owner's main site, at
  `https://<owner>.github.io/` with nothing after it.

## On GitHub: only when the request asks

Making the repository on GitHub, pushing it, and turning Pages on are done only
when the request asks for the repository to be made or published there.
Otherwise the report lists them as left to do, with the commands:

```shell
gh repo create <owner>/<repo> --private --source . --remote origin --push
gh api -X POST repos/<owner>/<repo>/pages -f build_type=workflow
```

- `--private` or `--public` is the user's choice. Ask when the request does not
  say, and never make a private repository public to get a site.
- `--push` needs a commit first.
- When Pages is already on, the second command answers 409: set the source with
  `gh api -X PUT repos/<owner>/<repo>/pages -f build_type=workflow`.
- A push made before Pages was on has a failed deploy. Run it again:
  `gh workflow run pages.yml`.
- The first deploy finishes a few minutes after the push. Check it with
  `gh run list --workflow pages.yml --limit 1`, then open the address.

## Another host

With `"host": "other"` (GitLab, Codeberg, Bitbucket, a company's own server, or
no host at all), the site is `docs/` as plain Markdown, read where it is:

- `docs/index.md`, and one page per topic, linked to each other by their `.md`
  names. The home page lists every page.
- No `_config.yml`, layout, menu or workflow: those files need GitHub's Jekyll
  action.
- The README links to `docs/index.md`, or to `site.url` when the settings give
  one.

A host with its own pages service (GitLab Pages, Codeberg Pages) can publish the
same folder. Follow that host's current documentation for the build and the
address, and take the menu from the generator it runs.
