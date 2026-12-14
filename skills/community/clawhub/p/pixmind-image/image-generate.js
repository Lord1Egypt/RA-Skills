import { generate, integer, onError, options } from "./media-client.mjs";

async function main() {
  const args = options(
    ["prompt", "model", "count", "aspect-ratio", "resolution", "quality", "type", "image"],
    ["models", "yes", "enhance"],
    `node image-generate.js --prompt <text> [--model <id>] [--count 1-4] [--enhance]
  [--aspect-ratio 1:1] [--resolution <tier>] [--quality <level>]
  [--type text2img|img2img] [--image <url>] [--yes]
Default: gpt-image-2, one image. Omit --yes for a free local preview. Use --models alone to list available models.`,
  );
  if (!args) return;
  // 与 Builder 保持一致，显式传递画质和分辨率，防止静默回退。
  await generate(args, {
    type: "image",
    prompt: args.prompt,
    model: args.model ?? "gpt-image-2",
    aspectRatio: args["aspect-ratio"] ?? "1:1",
    sampleCount: integer(args.count ?? 1, "count", 1, 4),
    enhancePrompt: args.enhance ?? false,
    quality: args.quality,
    resolution: args.resolution,
    image: args.image,
  });
}
main().catch(onError);
