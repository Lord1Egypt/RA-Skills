```bash
npx skills add lisayaka/person-to-cat
```

[English](README.md) | [简体中文](README.zh-CN.md)

# person-to-cat

Turn people in reference photos into expressive kitten characters while preserving their hairstyle, expression, clothing and accessories.

The default combines an oversized kitten head, a small body, round eyes and a short muzzle with detailed fur and fabric textures. A requested style or a separate style reference guides the proportions and rendering.

## Install

Run the command above and select your agent in the Skills CLI installer. You can also ask Codex to install the skill from this repository.

## Use

Attach a portrait and describe the result you want.

> Turn this person into an adorable kitten character. Keep the hairstyle, outfit and calm expression.

For a separate style reference, identify each image's role.

> Image 1 is the person. Image 2 is the kitten style reference. Preserve the person's hair and clothes, and follow the reference's rounded face and large-head proportions.

You can also attach a generated result and ask for a comparison, a different expression or a scene change. The skill supports Chinese and English image-generation prompts, negative prompts and iterative refinement.

## Example

<img width="1440" height="958" alt="16afb2db2cd15a5358b7bbce4af84ea6" src="https://github.com/user-attachments/assets/71dd91f0-d9fd-4d2d-97e8-367be5d9106e" />

<img width="1536" height="1024" alt="image" src="https://github.com/user-attachments/assets/54fd75db-c465-4207-8626-51ad07d5d2a6" />

## Image generation

The host agent needs an image-generation tool to produce images directly. When that tool is unavailable, the skill produces prompts for an image-generation tool of your choice. Available models and image quality depend on the host environment.

## Repository structure

```text
person-to-cat/
├── SKILL.md
├── LICENSE
├── references/
│   ├── feature-mapping.md
│   └── diagnose-and-fix.md
├── README.md
└── README.zh-CN.md
```

`SKILL.md` contains the workflow and default style. The reference files cover feature translation and result diagnosis. The root `SKILL.md` keeps this single-skill repository directly discoverable by skill installers.

## License

Released under [MIT-0](LICENSE), which permits use, modification and redistribution without an attribution requirement.
