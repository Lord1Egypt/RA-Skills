#!/usr/bin/env node
"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
const local_media_1 = require("./local-media");
const oauth_media_uploader_1 = require("./oauth-media-uploader");
const result_downloader_1 = require("./result-downloader");
async function main() {
    const command = process.argv[2];
    if (command === "--help" || command === "-h") {
        process.stdout.write('Usage: 550w-upload inspect|upload|download < input.json\ninspect: {"filePath":"absolute or working-directory-relative path","mediaType":"image|video"}\nupload: prepared upload ticket, selected file and region; requires processing confirmation.\ndownload: {"resultUrl":"service result URL","outputPath":"absolute output path"}; no credentials or processing charge.\n');
        return;
    }
    if (command !== "inspect" && command !== "upload" && command !== "download")
        throw new Error("Expected inspect or upload");
    const chunks = [];
    let size = 0;
    for await (const chunk of process.stdin) {
        size += chunk.length;
        if (size > 16 * 1024)
            throw new Error("Input too large");
        chunks.push(chunk);
    }
    const input = JSON.parse(Buffer.concat(chunks).toString("utf8"));
    if (command === "download") {
        process.stdout.write(JSON.stringify(await (0, result_downloader_1.downloadResult)(input)) + "\n");
    }
    else if (process.argv[2] === "inspect") {
        if (!input || typeof input.filePath !== "string")
            throw new Error("Invalid input");
        process.stdout.write(JSON.stringify((0, oauth_media_uploader_1.inspectLocalMedia)(input.filePath, input.mediaType)) + "\n");
    }
    else if (process.argv[2] === "upload") {
        if (!input || typeof input.filePath !== "string" || (input.region !== "cn" && input.region !== "global"))
            throw new Error("Invalid input");
        process.stdout.write(JSON.stringify(await (0, oauth_media_uploader_1.uploadPreparedMedia)(input)) + "\n");
    }
    else
        throw new Error("Expected inspect or upload");
}
main().catch((error) => {
    if (error instanceof local_media_1.SnapshotSpaceError) {
        process.stderr.write(error.message + "\n");
        process.exitCode = 1;
        return;
    }
    if (process.argv[2] === "download")
        process.stdout.write(JSON.stringify({ saved: false, errorCode: error instanceof result_downloader_1.DownloadError ? error.code : "DOWNLOAD_FAILED", nextAction: "Open the original result URL; do not resubmit processing." }) + "\n");
    // Do not print tickets, user paths, or raw server errors.
    if (process.argv[2] !== "download")
        process.stderr.write("Local file inspection or upload failed; verify the task before retrying.\n");
    process.exitCode = 1;
});
//# sourceMappingURL=oauth-upload-cli.js.map