# Style and layout

Sources: C# identifier names and coding conventions (Microsoft Learn); Framework Design Guidelines, names of namespaces. Member order, one type per file and folder placement are common convention, not a Microsoft rule.

Order of authority: `.editorconfig`, then the file you are editing, then the files beside it, then this file. Everything below applies only where those are silent.

## Names

- Standard .NET casing, with constants in `PascalCase` (private ones too) and private or internal fields in `_camelCase`. Use `s_camelCase` for static fields only if the project already does.
- Async methods end in `Async` where the neighbours' do. Controller actions keep the neighbours' naming.
- Acronyms follow the project; with none to follow, `Id` and `Url`.
- `[Flags]` enums are plural, other enums singular.

## Files, members and folders

- One top-level type per file, named after the type. A type used by one class may stay in that class's file if it is private and small.
- Member order: fields, constructors, properties, methods, nested types, with public before private in each group.
- Make a member `private` or `internal` until something needs more, and a field `readonly` when only the constructor sets it. Expose properties, not public fields.
- A new file declares the namespace its folder implies, in the neighbours' form (file-scoped or block), with `using` directives above it.
- Don't give a type the same name as its namespace, or a generic name (`Node`, `Message`, `Log`) that clashes with a framework type.
- A new type goes in the folder that holds its siblings of the same role. Create a folder only when none fits and the task needs the new role, and say so under `Changed`.

## Syntax

- Use only syntax the project's `LangVersion` supports, and match the form the neighbours use. With no neighbours, use the newer form: file-scoped namespaces, target-typed `new()`, collection expressions, raw string literals, primary constructors, `required` members.
- Use `var` when the right side shows the type (a `new`, a cast, a literal) and the explicit type otherwise, including in `foreach`.
- Four spaces, Allman braces, one statement per line, a blank line between members.

## Comments

Add none unless the reason behind the code can't be seen from the code, and then one short line that states the reason: `// The API returns UTC; the store keeps local time.` Don't restate the code or signature, add section headers, or cite ticket numbers. This overrides Microsoft's advice to put XML comments on public members. Leave other people's comments alone.
