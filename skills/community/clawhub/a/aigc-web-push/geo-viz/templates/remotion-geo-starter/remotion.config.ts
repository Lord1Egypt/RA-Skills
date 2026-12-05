import { Config } from "@remotion/cli/config";

// One tab per browser: tabs share the browser's GPU process. The npm scripts run several browsers instead.
// The npm scripts fall back to swangle on machines without WebGL2; REMOTION_GL forces a renderer.
Config.setChromiumOpenGlRenderer((process.env.REMOTION_GL as "angle" | "swangle" | undefined) ?? "angle");
Config.setConcurrency(1);
// Software WebGL (swangle) can need over a minute to draw a large terrain plate once.
Config.setDelayRenderTimeoutInMilliseconds(600_000);
// Lossless frames: JPEG rings around thin map lines and small CJK labels.
Config.setVideoImageFormat("png");
Config.setCrf(16);
