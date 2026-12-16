// Keep the NextConfig annotation so wrappers receive the literal "export" type.
import type { NextConfig } from "next";

const isTauri = process.env.TAURI_BUILD === "1"; // set by `yarn build:tauri`

const nextConfig: NextConfig = {
  // ...your existing config...
  ...(isTauri ? { output: "export", trailingSlash: true } : {}),
  images: {
    // ...preserve existing image settings...
    ...(isTauri ? { unoptimized: true } : {}),
  },
};

export default nextConfig;
