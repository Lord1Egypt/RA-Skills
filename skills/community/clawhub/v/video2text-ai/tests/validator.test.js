const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const {
  isUrl,
  presignFileName,
  safeDownloadName,
} = require("../scripts/utils/validator");

describe("isUrl", () => {
  it("accepts http(s)", () => {
    assert.equal(isUrl("https://cdn.example.com/a.mp4"), true);
    assert.equal(isUrl("http://cdn.example.com/a.mp4"), true);
    assert.equal(isUrl("/tmp/a.mp4"), false);
  });
});

describe("presignFileName", () => {
  it("accepts .mp4 and normalizes .MP4", () => {
    assert.equal(presignFileName("/x/y/z.mp4"), "z.mp4");
    assert.equal(presignFileName("C:\\v\\Clip.MP4"), "Clip.mp4");
  });

  it("rejects non-mp4", () => {
    assert.throws(() => presignFileName("/x/a.mov"), /仅支持 mp4/);
  });
});

describe("safeDownloadName", () => {
  it("sanitizes illegal characters", () => {
    const name = safeDownloadName("a<b>.mp4");
    assert.match(name, /\.mp4$/i);
    assert.equal(name.includes("<"), false);
  });
});
