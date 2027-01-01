const read = ["sites:read"];
const manage = [...read, "origins:write"];
export const config = {
  issuer: "https://chatpine.com",
  path: "/api/agent/v1",
  app: "ChatPine",
  list: "list_sites",
  id: /^(?:[a-f0-9]{24}|[a-f0-9]{32})$/,
  scopes: [...manage, "sites:create", "widget:write"],
  profiles: {
    install: read,
    manage,
    create: [...read, "sites:create"],
    appearance: [...read, "widget:write"],
  },
  required: {
    list_sites: read,
    get_site: read,
    list_origins: read,
    get_widget_config: read,
    get_install: read,
    verify_installation: read,
    add_origin: manage,
    remove_origin: manage,
    create_site: [...read, "sites:create"],
    update_widget_config: [...read, "widget:write"],
  },
  inputs: {
    list_page: ["offset"],
    get_site: ["id"],
    list_origins: ["id"],
    get_widget_config: ["id"],
    get_install: ["id", "lang"],
    verify_installation: ["id", "origin", "since"],
    add_origin: ["id", "origin", "confirmed"],
    remove_origin: ["id", "origin", "confirmed"],
    create_site: ["title", "name", "team", "lang", "requestId", "confirmed"],
    update_widget_config: ["id", "rev", "patch", "confirmed"],
  },
};
export function validate(action, d) {
  const keys = action === "validate" ? ["id", "origin"] : config.inputs[action];
  const check = (ok) => {
    if (!ok)
      throw Error(
        "Check " + action + " input and approval in references/commands.md",
      );
  };
  check(
    keys &&
      d &&
      typeof d === "object" &&
      !Array.isArray(d) &&
      Object.keys(d).every((k) => keys.includes(k)),
  );
  if (action === "create_site") {
    for (const k of ["title", "name", "team"])
      if (k === "title" || k in d)
        check(typeof d[k] === "string" && d[k].trim() && d[k].length <= 80);
    check(
      typeof d.requestId === "string" &&
        /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(d.requestId),
    );
  }
  if (keys.includes("id"))
    check(typeof d.id === "string" && config.id.test(d.id));
  if (keys.includes("origin")) {
    let url;
    try {
      url = new URL(d.origin);
    } catch {
      check(false);
    }
    check(
      url.protocol === "https:" &&
        !url.host.includes("*") &&
        url.origin === d.origin,
    );
  }
  if (keys.includes("confirmed")) check(d.confirmed === true);
  if (keys.includes("since"))
    check(
      Number.isSafeInteger(d.since) && d.since > 0 && d.since <= Date.now(),
    );
  if ("lang" in d)
    check(["en", "zh", "ja", "fr", "de", "es", "pt-BR"].includes(d.lang));
  if (action === "list_page")
    check(Number.isSafeInteger(d.offset) && d.offset >= 0);
  if (action === "update_widget_config")
    check(
      Number.isSafeInteger(d.rev) &&
        d.rev >= 0 &&
        d.patch &&
        typeof d.patch === "object" &&
        !Array.isArray(d.patch),
    );
}
