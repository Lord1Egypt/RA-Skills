import { generate, integer, onError, options } from "./media-client.mjs";

async function main() {
  const args = options(
    ["prompt", "model", "duration", "aspect-ratio", "resolution", "type", "image"],
    ["models", "yes"],
    `node video-generate.js --prompt <text> [--model <id>] [--duration <seconds>]
  [--aspect-ratio 16:9] [--resolution 1080p] [--type text2video|img2video]
  [--image <url>] [--yes]
Default: seedance-2.0-pro, 5 seconds, 1080p. Omit --yes for a free local preview. Use --models alone to list available models.`,
  );
  if (!args) return;
  // 网关要求明确的模型标识，默认模型与 Builder 的视频回退模型一致。
  const model = args.model ?? "seedance-2.0-pro";
  await generate(args, {
    type: "video",
    prompt: args.prompt,
    model,
    duration: integer(args.duration ?? 5, "duration", 1, Number.MAX_SAFE_INTEGER),
    aspectRatio: args["aspect-ratio"],
    resolution: args.resolution ?? (model === "seedance-2.0-pro" ? "1080p" : undefined),
    imageUrl: args.image,
  });
}
main().catch(onError);
