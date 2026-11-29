import fs from "node:fs";
import {
  HOME_URL,
  HOW_TO_LOGIN,
  HOW_TO_LOGIN_ZH,
  LOGIN_TIP,
  LOGIN_TIP_ZH,
  SKILL,
  SPACE_NAME,
  classifyGeneration,
  classifyLogin,
  needsRepaint,
  saveImage,
  strip,
} from "./pure.mjs";

function base(command) {
  return {
    skill: SKILL,
    command,
    ok: false,
    exitCode: 1,
    submitted: false,
    verified: false,
    logged_in: false,
    login_required: true,
    login_tip: LOGIN_TIP,
    login_tip_zh: LOGIN_TIP_ZH,
    code: "",
  };
}

export async function executeCheck(config = {}, { browser } = {}) {
  const summary = base("check-login");
  let session;
  try {
    if (!browser || typeof browser.open !== "function") throw new Error("browser open is required");
    session = await browser.open({
      taskName: config.taskName || SPACE_NAME,
      startUrl: HOME_URL,
      keepBrowser: Boolean(config.keep),
    });
    summary.spaceId = session.spaceId;
    let detected = await session.probe();
    if (needsRepaint(detected) && typeof session.goto === "function") {
      await session.goto(HOME_URL);
      detected = await session.probe();
    }
    const login = classifyLogin(detected || {});
    summary.logged_in = login.logged_in;
    summary.login_required = login.login_required;
    summary.code = login.code;
    summary.page = strip({ url: detected && detected.url, title: detected && detected.title });
    if (login.logged_in) {
      summary.ok = true;
      summary.exitCode = 0;
      summary.error = undefined;
    } else {
      summary.ok = false;
      summary.exitCode = 2;
      summary.how_to_login = HOW_TO_LOGIN;
      summary.how_to_login_zh = HOW_TO_LOGIN_ZH;
      summary.error = login.code === "login-unproven"
        ? "ChatGPT login was not proven in Ego Lite"
        : "ChatGPT login required in Ego Lite";
    }
  } catch (error) {
    summary.error = String(error && error.message ? error.message : error);
    summary.exitCode = 1;
    summary.code = "probe-failed";
  } finally {
    if (session && typeof session.finish === "function") {
      try {
        await session.finish();
      } catch (error) {
        summary.finish_error = String(error && error.message ? error.message : error);
      }
    }
  }
  return summary;
}

export async function executeGenerate(config = {}, deps = {}) {
  const summary = base("generate");
  const fsImpl = deps.fs || fs;
  summary.out = config.out || "";
  summary.domain = config.domain || "";
  let session;
  try {
    if (!config.message) {
      summary.code = "message-missing";
      summary.error = "message-missing";
      summary.submitted = false;
      return summary;
    }
    if (config.out && !config.force && fsImpl.existsSync(config.out)) {
      summary.code = "output-exists";
      summary.error = "output-exists";
      summary.submitted = false;
      return summary;
    }
    if (!deps.browser || typeof deps.browser.open !== "function") throw new Error("browser open is required");
    session = await deps.browser.open({
      taskName: config.taskName || SPACE_NAME,
      startUrl: HOME_URL,
      keepBrowser: false,
    });
    summary.spaceId = session.spaceId;
    const probe = await session.probe();
    const login = classifyLogin(probe || {});
    summary.logged_in = login.logged_in;
    summary.login_required = login.login_required;
    summary.code = login.code;
    if (!login.logged_in) {
      summary.ok = false;
      summary.exitCode = 2;
      summary.submitted = false;
      summary.how_to_login = HOW_TO_LOGIN;
      summary.how_to_login_zh = HOW_TO_LOGIN_ZH;
      summary.error = login.code === "login-unproven"
        ? "ChatGPT login was not proven in Ego Lite"
        : "ChatGPT login required in Ego Lite";
      return summary;
    }
    const before = await session.read();
    if (!before || before.ok === false) {
      summary.exitCode = 1;
      summary.code = "probe-failed";
      summary.submitted = false;
      summary.error = (before && before.error) || "probe-failed";
      return summary;
    }
    const filled = await session.fillComposer(config.message);
    if (!filled.ok) {
      summary.exitCode = 1;
      summary.code = filled.code || "composer-unproven";
      summary.submitted = false;
      summary.error = summary.code;
      return summary;
    }
    const sent = await session.submit();
    summary.submitted = Boolean(sent.submitted);
    if (!sent.ok) {
      summary.exitCode = 1;
      summary.code = sent.code || "submit-failed";
      summary.error = summary.code;
      return summary;
    }
    const attempts = config.pollAttempts ?? 3;
    const wait = config.pollWaitMs ?? 0;
    let last = { terminal: false, code: "pending" };
    for (let i = 0; i < attempts; i += 1) {
      const snap = await session.read();
      last = classifyGeneration(before, snap);
      if (last.terminal) break;
      if (i < attempts - 1 && typeof session.pause === "function") await session.pause(wait);
    }
    if (!last.terminal || !last.ok) {
      summary.exitCode = 1;
      summary.code = !last.terminal || last.code === "pending" ? "generation-timeout" : last.code;
      summary.notice = last.notice || "";
      summary.error = summary.code;
      return summary;
    }
    const fetched = await session.fetchImage(last.image.src);
    if (!fetched.ok) {
      summary.exitCode = 1;
      summary.code = fetched.code || "download-failed";
      summary.error = summary.code;
      return summary;
    }
    const saved = await saveImage({
      fsImpl,
      file: config.out,
      bytes: fetched.bytes,
      force: Boolean(config.force),
    });
    if (!saved.ok) {
      summary.exitCode = 1;
      summary.code = saved.code;
      summary.media_type = saved.media_type;
      summary.error = saved.code;
      return summary;
    }
    summary.ok = true;
    summary.exitCode = 0;
    summary.code = "saved";
    summary.state = "saved";
    summary.verified = true;
    summary.path = saved.path;
    summary.bytes = saved.bytes;
    summary.media_type = saved.media_type;
    summary.error = undefined;
    return summary;
  } catch (error) {
    summary.exitCode = 1;
    summary.code = summary.code || "failed";
    summary.error = String(error && error.message ? error.message : error);
    return summary;
  } finally {
    if (session && typeof session.finish === "function") {
      try {
        await session.finish();
      } catch (error) {
        summary.finish_error = String(error && error.message ? error.message : error);
      }
    }
  }
}

export async function executeCleanup(config = {}, { browser } = {}) {
  const summary = base("cleanup");
  try {
    if (!browser || typeof browser.finishSpace !== "function") throw new Error("browser finish is required");
    await browser.finishSpace({ name: config.taskName || SPACE_NAME });
    summary.ok = true;
    summary.exitCode = 0;
    summary.login_required = false;
    summary.code = "closed";
    summary.error = undefined;
  } catch (error) {
    summary.exitCode = 1;
    summary.code = "cleanup-failed";
    summary.error = String(error && error.message ? error.message : error);
  }
  return summary;
}
