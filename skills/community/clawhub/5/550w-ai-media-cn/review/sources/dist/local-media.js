"use strict";
var __createBinding = (this && this.__createBinding) || (Object.create ? (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    var desc = Object.getOwnPropertyDescriptor(m, k);
    if (!desc || ("get" in desc ? !m.__esModule : desc.writable || desc.configurable)) {
      desc = { enumerable: true, get: function() { return m[k]; } };
    }
    Object.defineProperty(o, k2, desc);
}) : (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    o[k2] = m[k];
}));
var __setModuleDefault = (this && this.__setModuleDefault) || (Object.create ? (function(o, v) {
    Object.defineProperty(o, "default", { enumerable: true, value: v });
}) : function(o, v) {
    o["default"] = v;
});
var __importStar = (this && this.__importStar) || (function () {
    var ownKeys = function(o) {
        ownKeys = Object.getOwnPropertyNames || function (o) {
            var ar = [];
            for (var k in o) if (Object.prototype.hasOwnProperty.call(o, k)) ar[ar.length] = k;
            return ar;
        };
        return ownKeys(o);
    };
    return function (mod) {
        if (mod && mod.__esModule) return mod;
        var result = {};
        if (mod != null) for (var k = ownKeys(mod), i = 0; i < k.length; i++) if (k[i] !== "default") __createBinding(result, mod, k[i]);
        __setModuleDefault(result, mod);
        return result;
    };
})();
Object.defineProperty(exports, "__esModule", { value: true });
exports.SnapshotSpaceError = void 0;
exports.resolveMediaPath = resolveMediaPath;
exports.openSelectedLocalMedia = openSelectedLocalMedia;
exports.snapshotMedia = snapshotMedia;
exports.openRegularMedia = openRegularMedia;
const crypto_1 = require("crypto");
const os = __importStar(require("os"));
const util_1 = require("util");
const fs = __importStar(require("fs"));
const path = __importStar(require("path"));
const types_1 = require("./types");
function resolveMediaPath(filePath) {
    if (typeof filePath !== "string" || !filePath.trim() || /[\x00-\x1f\x7f"]/.test(filePath))
        throw new Error("Invalid media file name");
    if (path.isAbsolute(filePath))
        return filePath;
    if (path.parse(filePath).root || filePath.startsWith("~"))
        throw new Error("Use an absolute path for files outside the working directory");
    const root = fs.realpathSync(process.cwd());
    const target = path.resolve(root, filePath);
    const check = (candidate) => {
        const relative = path.relative(root, candidate);
        if (relative === ".." || relative.startsWith(".." + path.sep) || path.isAbsolute(relative))
            throw new Error("Use an absolute path for files outside the working directory");
    };
    check(target);
    const parent = fs.realpathSync(path.dirname(target));
    check(parent);
    return path.join(parent, path.basename(target));
}
async function openSelectedLocalMedia(filePath, kind) {
    const absolutePath = resolveMediaPath(filePath);
    const extension = path.extname(absolutePath).toLowerCase();
    const extensions = kind === "video" ? types_1.SUPPORTED_VIDEO_EXTENSIONS : types_1.SUPPORTED_IMAGE_EXTENSIONS;
    const maxSize = kind === "video" ? types_1.MAX_FILE_SIZE : types_1.MAX_IMAGE_FILE_SIZE;
    if (!extensions.includes(extension))
        throw new Error(`Unsupported ${kind} file extension`);
    return snapshotMedia(absolutePath, maxSize);
}
class SnapshotSpaceError extends Error {
    constructor() {
        super("Insufficient temporary disk space. Free space for the selected file and retry. Upload has not started.");
    }
}
exports.SnapshotSpaceError = SnapshotSpaceError;
const read = (0, util_1.promisify)(fs.read);
const write = (0, util_1.promisify)(fs.write);
// Finish a private copy before any network request. Never stream the mutable source.
async function snapshotMedia(absolutePath, maxSize) {
    const { fd, stat } = openRegularMedia(absolutePath, maxSize);
    let copy;
    let temporary;
    try {
        const temp = os.tmpdir();
        // Advisory only. Concurrent copies and quotas can still fail during a write.
        if (typeof fs.statfsSync === "function") {
            let disk;
            try {
                disk = fs.statfsSync(temp);
            }
            catch (error) {
                // Some host filesystems support file creation but not free-space reporting.
                if (!["ENOSYS", "ENOTSUP", "EOPNOTSUPP"].includes(error.code ?? ""))
                    throw error;
            }
            if (disk && disk.bsize > 0 && disk.bavail >= 0 && disk.bavail * disk.bsize < stat.size)
                throw new SnapshotSpaceError();
        }
        const name = path.join(temp, "550w-media-" + (0, crypto_1.randomUUID)());
        copy = fs.openSync(name, "wx+", 0o600);
        temporary = name;
        // An unlinked descriptor also disappears on process exit.
        fs.unlinkSync(name);
        temporary = undefined;
        const buffer = Buffer.allocUnsafe(Math.min(stat.size, 1024 * 1024));
        let offset = 0;
        while (offset < stat.size) {
            const { bytesRead } = await read(fd, buffer, 0, Math.min(buffer.length, stat.size - offset), offset);
            if (!bytesRead)
                throw new Error("Media changed during preparation");
            let written = 0;
            while (written < bytesRead) {
                const { bytesWritten } = await write(copy, buffer, written, bytesRead - written, offset + written);
                if (!bytesWritten)
                    throw new Error("Could not prepare media");
                written += bytesWritten;
            }
            offset += bytesRead;
        }
        const after = fs.fstatSync(fd, { bigint: true });
        if (after.size !== BigInt(stat.size) || after.mtimeNs !== stat.mtimeNs || after.ctimeNs !== stat.ctimeNs)
            throw new Error("Media changed during preparation");
        const data = fs.createReadStream(name, { fd: copy, autoClose: true, start: 0, end: stat.size - 1 });
        copy = undefined;
        return { name: path.basename(absolutePath), size: stat.size, data };
    }
    catch (error) {
        if (["ENOSPC", "EDQUOT"].includes(error.code ?? ""))
            throw new SnapshotSpaceError();
        throw error;
    }
    finally {
        fs.closeSync(fd);
        if (copy !== undefined)
            fs.closeSync(copy);
        if (temporary)
            fs.unlinkSync(temporary);
    }
}
// Verify the selected file even on platforms without O_NOFOLLOW.
function openRegularMedia(absolutePath, maxSize) {
    if (/[\x00-\x1f\x7f"]/.test(path.basename(absolutePath)))
        throw new Error("Invalid media file name");
    const stat = fs.lstatSync(absolutePath, { bigint: true });
    if (stat.isSymbolicLink() || !stat.isFile()) {
        throw new Error("filePath must point directly to a regular file, not a symbolic link");
    }
    if (stat.size > maxSize)
        throw new Error(`Media file exceeds the size limit`);
    if (!stat.size)
        throw new Error("Empty media file");
    const fd = fs.openSync(absolutePath, fs.constants.O_RDONLY |
        (fs.constants.O_NOFOLLOW || 0) | (fs.constants.O_NONBLOCK || 0));
    try {
        const opened = fs.fstatSync(fd, { bigint: true });
        const mismatch = () => new Error("Selected media changed before opening");
        if (!sameMediaMetadata(stat, opened))
            throw mismatch();
        if (opened.dev !== stat.dev) {
            // Windows path and handle APIs can report unrelated volume numbers.
            // Compare each to a second observation using the same API, never mask IDs.
            if (process.platform !== "win32" || !opened.ino)
                throw mismatch();
            const verify = fs.openSync(absolutePath, fs.constants.O_RDONLY);
            try {
                const other = fs.fstatSync(verify, { bigint: true });
                const current = fs.lstatSync(absolutePath, { bigint: true });
                if (opened.dev !== other.dev || stat.dev !== current.dev ||
                    !sameMediaMetadata(opened, other) || !sameMediaMetadata(stat, current))
                    throw mismatch();
            }
            finally {
                fs.closeSync(verify);
            }
        }
        return { fd, stat: { size: Number(stat.size), mtimeNs: stat.mtimeNs, ctimeNs: stat.ctimeNs } };
    }
    catch (error) {
        fs.closeSync(fd);
        throw error;
    }
}
function sameMediaMetadata(selected, opened) {
    return opened.isFile() && opened.ino === selected.ino &&
        opened.size === selected.size && opened.mtimeNs === selected.mtimeNs &&
        opened.ctimeNs === selected.ctimeNs;
}
//# sourceMappingURL=local-media.js.map