# README: the links and "Getting Started"

The README is the front door. It opens with the links to the site, then says in
a few steps how to get the project running. What is too long for it goes on the
site ([github-pages.md](github-pages.md)), so it stays under about 300 lines.

## The shape

```markdown
# Demo App

`Ctrl + click` to [read the docs](https://acmecorp.github.io/demo-app/).

<img src="assets/logo.svg" alt="Demo App logo" width="240">

A command line tool that prints the size of each file in a folder.

## Getting Started

...

## Documentation

...

## License

MIT. See [LICENSE](LICENSE).
```

[../templates/README.txt](../templates/README.txt) is this shape with `{{NAME}}`
placeholders.

## The links

They come right after the title, before the first level-2 heading. The addresses
come from [the site's rule](github-pages.md#the-address).

**A preview** is something a reader can open and see working:

- a browser app or a page;
- anything served on a port;
- a game;
- scripts that act out the features so they can be shown.

`readme.links` in the settings picks the form:

| Value | Nothing to preview | A preview, at `demo/` under the site |
| --- | --- | --- |
| `ctrl-click` | one line, ending with a period | two list items, with no period |
| `plain` | `[Documentation](<site>)` | `[Documentation](<site>) \| [Demo](<site>demo/)` |
| `none` | no links | no links |

`ctrl-click` tells the reader how to open the link in a new tab, since a README
cannot do that for them. Use the backticks, the spacing and the words exactly as
shown:

```markdown
`Ctrl + click` to [read the docs](https://acmecorp.github.io/demo-app/).
```

```markdown
- `Ctrl + click` to [read the docs](https://acmecorp.github.io/demo-app/)
- `Ctrl + click` to [view demo](https://acmecorp.github.io/demo-app/demo/)
```

`plain` suits a project whose readers are mostly on macOS, where the key is Cmd.

With no published site, link to the first page in the repository instead:
`[read the docs](docs/index.md)`. With the site turned off, leave the links and
the "Documentation" section out.

## Getting Started

The first level-2 section. Short numbered steps, each one a command or one
action:

1. **Download:** clone the repository, or name the release to get.
2. **Install:** what to install, in the stack's usual way. Say "Nothing to
   install" when that is true.
3. **Run:** the one command or action that starts it.
4. **Check it works:** one small check that proves the install, with what the
   reader should see: a command and its output, or a GUI step and what appears.
   Not a literal "Hello World".

Every step must work on the entry point the skill writes, since the features
come later. Run them before the report.

A step that differs between Windows, macOS and Linux shows each form.

### Example: a command line tool (Python)

````markdown
## Getting Started

1. **Download.** Clone the repository:

   ```shell
   git clone https://github.com/acmecorp/demo-cli.git
   cd demo-cli
   ```

2. **Install.** Make a virtual environment and install the tool into it:

   ```shell
   python -m venv .venv
   .venv\Scripts\activate        # Windows
   source .venv/bin/activate     # macOS and Linux
   python -m pip install -e .
   ```

3. **Run.** The tool is now on `PATH` as `demo-cli`.
4. **Check it works.** Ask for its version:

   ```shell
   demo-cli --version
   ```

   It prints `demo-cli 1.0.0a0`.
````

### Example: a browser page

````markdown
## Getting Started

1. **Download.** Clone the repository:

   ```shell
   git clone https://github.com/janedoe/demo-counter.git
   cd demo-counter
   ```

2. **Install.** Nothing to install: the page needs only Node.js 18 or later to
   serve it.
3. **Run.** Start the local server:

   ```shell
   npm start
   ```

4. **Check it works.** Open <http://localhost:8080/>. The page shows the title
   "Demo Counter".
````

### Example: a library

````markdown
## Getting Started

1. **Download and install.** Add it to your project:

   ```shell
   npm install @acmecorp/demo-units
   ```

2. **Run.** Import it where you need it:

   ```js
   import { toMiles } from '@acmecorp/demo-units';
   ```

3. **Check it works.** From your project's folder:

   ```shell
   node --input-type=module -e "import { toMiles } from '@acmecorp/demo-units'; console.log(toMiles(1.609344))"
   ```

   It prints `1`.
````

A library that is not on a registry yet installs from its repository:
`npm install github:acmecorp/demo-units`.

## Bringing an existing README up to this

- No link line before the first level-2 heading: add it right after the title.
- No "Getting Started" section: add it as the first level-2 section, above the
  ones already there. A section that already does this job under another name,
  such as "Installation" or "Quickstart", stays as it is: say so in the report,
  and offer to rename it.
- Change nothing else, and name both in the report.
