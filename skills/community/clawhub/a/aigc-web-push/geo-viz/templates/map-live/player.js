(function () {
  /**
   * map-live · 交片相机 = 关键帧时间轴（线性 lerp + 原生 setZoomAndCenter）
   * - brief.timeline：直接用关键帧
   * - brief.from/to（路线）：路径就绪后烘焙成 timeline
   * 预览与交片同一时间轴 / applyAt；交片经 __renderAt(+settle)
   */
  const cfg = window.__MAP_LIVE__;
  const sub = document.getElementById("sub");
  const tip = document.getElementById("tip");
  const progress = document.getElementById("progress");
  const errEl = document.getElementById("err");
  const titleEl = document.getElementById("title");
  const skinLabel = document.getElementById("skinLabel");
  const compassEl = document.getElementById("compass");

  const SKINS = {
    plane: { label: "平面路网", satellite: false, buildings: false, prefer3d: false, street: false },
    satellite: { label: "卫星平面", satellite: true, buildings: false, prefer3d: false, street: false },
    satellite3d: { label: "卫星 3D", satellite: true, buildings: false, prefer3d: true, street: false },
    building3d: { label: "楼块 2.5D", satellite: false, buildings: true, prefer3d: true, street: false },
    street: { label: "街景感 2.5D", satellite: false, buildings: true, prefer3d: true, street: true },
  };

  function showErr(msg) {
    errEl.style.display = "grid";
    errEl.textContent = msg;
  }

  if (!cfg || !cfg.credentials) {
    showErr("缺少 runtime/config.js。请先在本目录执行 npm run prepare-runtime");
    return;
  }

  titleEl.textContent =
    cfg.title ||
    (cfg.from && cfg.to ? `${cfg.from} → ${cfg.to}` : "地图推镜");

  if (/(?:^|[?&])clean=1(?:&|$)/.test(location.search)) {
    document.body.classList.add("clean");
    const btn = document.getElementById("btnClean");
    if (btn) btn.textContent = "显示控件";
  }

  window._AMapSecurityConfig = {
    securityJsCode: cfg.credentials.amapSecurityJsCode,
  };
  window.forceWebGL = true;
  window.forceWebGLBaseRender = true;
  window.__zoomMode = "nativeLive";
  document.body.dataset.zoomMode = "nativeLive";

  const script = document.createElement("script");
  script.src =
    "https://webapi.amap.com/maps?v=2.0&key=" +
    encodeURIComponent(cfg.credentials.amapWebKey);
  script.onerror = function () {
    showErr("高德 JS API 加载失败");
  };
  script.onload = function () {
    start();
  };
  document.head.appendChild(script);

  function setProgress(p) {
    progress.style.width = (Math.max(0, Math.min(1, p)) * 100).toFixed(2) + "%";
  }

  const bake = window.__MAP_LIVE_ROUTE_BAKE__;
  if (!bake || typeof bake.routeToTimeline !== "function") {
    showErr("缺少 route-bake.js（路线→时间轴生成器）");
    return;
  }

  function lerp(a, b, t) {
    return a + (b - a) * t;
  }
  function lerpAngle(a, b, t) {
    let d = ((b - a + 540) % 360) - 180;
    return (a + d * t + 360) % 360;
  }
  function normalizeSkin(name) {
    return SKINS[name] ? name : "plane";
  }

  /** 线性插值关键帧（交片唯一插值） */
  function camAt(timeline, tSec) {
    const s = timeline;
    if (!s || s.length < 1) return null;
    const t = Math.max(0, tSec);
    if (t <= s[0].t) {
      const a = s[0];
      return {
        center: a.cam.center.slice(),
        zoom: a.cam.zoom,
        pitch: a.cam.pitch || 0,
        rotation: a.cam.rotation || 0,
        skin: a.skin || "plane",
        zoomWant: a.cam.zoom,
      };
    }
    if (t >= s[s.length - 1].t) {
      const b = s[s.length - 1];
      return {
        center: b.cam.center.slice(),
        zoom: b.cam.zoom,
        pitch: b.cam.pitch || 0,
        rotation: b.cam.rotation || 0,
        skin: b.skin || "plane",
        zoomWant: b.cam.zoom,
      };
    }
    let i = 0;
    while (i < s.length - 1 && s[i + 1].t <= t) i++;
    const a = s[i];
    const b = s[Math.min(i + 1, s.length - 1)];
    const span = Math.max(1e-6, b.t - a.t);
    const u = Math.max(0, Math.min(1, (t - a.t) / span));
    return {
      center: [
        lerp(a.cam.center[0], b.cam.center[0], u),
        lerp(a.cam.center[1], b.cam.center[1], u),
      ],
      zoom: lerp(a.cam.zoom, b.cam.zoom, u),
      pitch: lerp(a.cam.pitch || 0, b.cam.pitch || 0, u),
      rotation: lerpAngle(a.cam.rotation || 0, b.cam.rotation || 0, u),
      skin: u < 0.5 ? a.skin || "plane" : b.skin || a.skin || "plane",
      zoomWant: lerp(a.cam.zoom, b.cam.zoom, u),
    };
  }

  function detectWebGL() {
    try {
      const c = document.createElement("canvas");
      const gl =
        c.getContext("webgl", { failIfMajorPerformanceCaveat: false }) ||
        c.getContext("experimental-webgl", { failIfMajorPerformanceCaveat: false });
      if (!gl) return false;
      if (AMap.Browser) {
        AMap.Browser.isWebGL = true;
        AMap.Browser.any3d = true;
      }
      return true;
    } catch (_) {
      return false;
    }
  }

  function start() {
    const shots =
      Array.isArray(cfg.shots) && cfg.shots.length
        ? cfg.shots
        : [
            { mode: "overview", weight: 0.2, skin: "plane" },
            { mode: "approach", weight: 0.25, skin: "satellite" },
            { mode: "street3d", weight: 0.4, skin: "street" },
            { mode: "wide", weight: 0.15, skin: "satellite3d" },
          ];
    const explicitTimeline =
      Array.isArray(cfg.timeline) && cfg.timeline.length >= 2 ? cfg.timeline : null;

    const webglOk = detectWebGL();
    const skinFromUrl = (function () {
      const m = location.search.match(/[?&]skin=([a-z0-9]+)/i);
      return m ? normalizeSkin(m[1]) : null;
    })();
    // brief.mapMode：仅开场默认皮肤（不永久锁定；之后跟 timeline/shots.skin）
    const skinFromBrief =
      cfg.mapMode && SKINS[normalizeSkin(cfg.mapMode)]
        ? normalizeSkin(cfg.mapMode)
        : null;

    function timelineWants3D(tl) {
      if (!tl) return false;
      return tl.some(function (k) {
        const pitch = k.cam && k.cam.pitch;
        const skin = normalizeSkin(k.skin || "plane");
        return (pitch != null && Math.abs(pitch) > 1) || !!(SKINS[skin] && SKINS[skin].prefer3d);
      });
    }

    const wantTilt = explicitTimeline
      ? timelineWants3D(explicitTimeline)
      : shots.some(function (s) {
          return (
            s.mode === "street3d" ||
            s.mode === "approach" ||
            s.mode === "wide" ||
            SKINS[normalizeSkin(s.skin)]?.prefer3d
          );
        }) || !!(skinFromUrl && SKINS[skinFromUrl]?.prefer3d);
    const use3D = webglOk && wantTilt;

    const openCenter = explicitTimeline
      ? explicitTimeline[0].cam.center
      : Array.isArray(cfg.fromLngLat)
        ? cfg.fromLngLat
        : [116.461, 39.909];
    const openZoom =
      explicitTimeline && explicitTimeline[0].cam.zoom
        ? explicitTimeline[0].cam.zoom
        : 14;

    const mapOpts = {
      viewMode: use3D ? "3D" : "2D",
      pitchEnable: use3D,
      rotateEnable: use3D,
      animateEnable: false,
      zoomEnable: true,
      scrollWheel: false,
      doubleClickZoom: false,
      dragEnable: false,
      keyboardEnable: false,
      jogEnable: false,
      pitch: 0,
      zoom: openZoom,
      center: openCenter,
      features: ["bg", "road", "building", "point"],
      showBuildingBlock: use3D,
      buildingAnimation: false,
      WebGLParams: { preserveDrawingBuffer: true, antialias: true },
    };
    if (cfg.mapStyle) mapOpts.mapStyle = cfg.mapStyle;
    else mapOpts.layers = [new AMap.TileLayer()];

    const map = new AMap.Map("map", mapOpts);
    window.__amap = map;

    const baseRender =
      map.baseRender ||
      (window.AMap && AMap.Browser && AMap.Browser.baseRender) ||
      "unknown";
    window.__baseRender = baseRender;
    document.body.dataset.baseRender = baseRender;
    if (baseRender === "d") {
      const msg =
        "AMap DOM 渲染器（baseRender=d）：浮点 setZoom 会吸成整数来回跳。请确认 forceWebGL 已在加载 maps 前设置。";
      window.__pushError = msg;
      showErr(msg);
      return;
    }
    if (map.getStatus && map.getStatus().zoomEnable === false) {
      const msg = "zoomEnable=false：程序化 setZoom 会被忽略";
      window.__pushError = msg;
      showErr(msg);
      return;
    }

    let path = [];
    let distMeta = { dist: [0], total: 1 };
    let car = null;
    let raf = 0;
    let startAt = 0;
    let durationSec = Number(cfg.durationSec) || 90;
    let timeline = null;
    let routeStarted = false;
    let previewStarted = false;
    let currentSkin = "";
    // 仅 ?skin= 永久锁肤；mapMode 只作开场种子，不写入 skinLocked
    let skinLocked = skinFromUrl;
    let lastApplied = { zoom: null, lng: null, lat: null };
    let layers = {
      satellite: null,
      roadNet: null,
      default: null,
      buildings: null,
      traffic: null,
    };
    let buildingsOn = false;
    let trafficOn = false;
    let trafficWanted = !!cfg.traffic;
    const sm = cfg.smooth || {};
    const lookAhead = Number(sm.lookAhead) || 0.02;
    const edge = Number(sm.edge) || 0.2;
    const pathSmoothN = Number(sm.pathSmooth) || 0;

    function ensureLayers() {
      if (!layers.satellite) layers.satellite = new AMap.TileLayer.Satellite();
      if (!layers.roadNet) layers.roadNet = new AMap.TileLayer.RoadNet();
      if (!layers.default) layers.default = new AMap.TileLayer();
      if (!layers.traffic && typeof AMap.TileLayer.Traffic === "function") {
        layers.traffic = new AMap.TileLayer.Traffic({ zIndex: 12, opacity: 0.75 });
      }
      if (!layers.buildings && typeof AMap.Buildings === "function") {
        layers.buildings = new AMap.Buildings({
          zooms: [15, 20],
          zIndex: 10,
          heightFactor: 2.2,
        });
      }
    }

    function setTrafficVisible(on) {
      ensureLayers();
      if (!layers.traffic) return;
      try {
        if (on && !trafficOn) {
          map.add(layers.traffic);
          trafficOn = true;
        } else if (!on && trafficOn) {
          map.remove(layers.traffic);
          trafficOn = false;
        }
      } catch (_) {}
      const btn = document.querySelector('[data-overlay="traffic"]');
      if (btn) btn.classList.toggle("active", !!on);
    }

    function setBuildingsVisible(on) {
      if (!use3D) return;
      ensureLayers();
      if (!layers.buildings) return;
      try {
        if (on && !buildingsOn) {
          map.add(layers.buildings);
          buildingsOn = true;
        } else if (!on && buildingsOn) {
          map.remove(layers.buildings);
          buildingsOn = false;
        }
      } catch (_) {}
    }

    function applySkin(name, force) {
      const skin = normalizeSkin(name);
      if (!force && skin === currentSkin) return;
      currentSkin = skin;
      const meta = SKINS[skin];
      ensureLayers();
      try {
        if (meta.satellite) {
          map.setLayers(cfg.roadNet ? [layers.satellite, layers.roadNet] : [layers.satellite]);
        } else if (cfg.mapStyle) {
          map.setLayers([layers.default]);
          map.setMapStyle(cfg.mapStyle);
        } else {
          map.setLayers([layers.default || new AMap.TileLayer()]);
        }
        buildingsOn = false;
        trafficOn = false;
      } catch (_) {}
      try {
        map.setFeatures(cfg.poi ? ["bg", "road", "building", "point"] : ["bg", "road", "building"]);
      } catch (_) {}
      setBuildingsVisible(!!(use3D && meta.buildings));
      setTrafficVisible(trafficWanted);
      if (skinLabel) skinLabel.textContent = meta.label;
      document.querySelectorAll("[data-skin]").forEach(function (btn) {
        btn.classList.toggle("active", btn.getAttribute("data-skin") === skin);
      });
    }

    function stopPreview() {
      if (raf) cancelAnimationFrame(raf);
      raf = 0;
    }

    function incompleteImgs() {
      let n = 0;
      document.querySelectorAll("#map img").forEach(function (img) {
        if (img.width < 32 && img.naturalWidth < 32) return;
        if (!img.complete || img.naturalWidth === 0) n++;
      });
      return n;
    }

    function shortSettle(minMs, maxMs) {
      const t0 = performance.now();
      return new Promise(function (resolve) {
        function tick() {
          const el = performance.now() - t0;
          const incomplete = incompleteImgs();
          if (el >= maxMs || (el >= minMs && incomplete === 0)) {
            requestAnimationFrame(function () {
              requestAnimationFrame(function () {
                resolve({
                  waitedMs: Math.round(el),
                  timedOut: el >= maxMs - 1,
                  incomplete: incomplete,
                });
              });
            });
            return;
          }
          setTimeout(tick, 30);
        }
        tick();
      });
    }

    /** 立即摆镜头：预览与交片共用 */
    function applyAt(tSec) {
      if (!timeline || timeline.length < 2) {
        throw new Error("时间轴未就绪");
      }
      const st = camAt(timeline, tSec);
      if (!st) throw new Error("camAt 失败");

      const wantSkin = skinLocked || st.skin;
      if (wantSkin && wantSkin !== currentSkin) applySkin(wantSkin, true);

      const prevZ = lastApplied.zoom;
      const prevLng = lastApplied.lng;
      const prevLat = lastApplied.lat;
      map.setZoomAndCenter(st.zoom, st.center, true, 0);
      if (use3D) {
        try {
          map.setPitch(st.pitch, true);
          map.setRotation(st.rotation, true);
        } catch (_) {}
      }
      lastApplied = {
        zoom: st.zoom,
        lng: st.center[0],
        lat: st.center[1],
      };

      if (car && path.length >= 2) {
        const u = durationSec > 0 ? Math.min(1, Math.max(0, tSec / durationSec)) : 0;
        car.setPosition(bake.pointAt(path, distMeta.dist, distMeta.total, u));
      }
      if (compassEl) {
        compassEl.style.transform =
          "rotate(" + (-(st.rotation || 0)).toFixed(2) + "deg)";
      }

      const dist =
        prevLng == null
          ? 1
          : Math.hypot(st.center[0] - prevLng, st.center[1] - (prevLat || st.center[1]));
      const dz = Math.abs(st.zoom - (prevZ == null ? st.zoom : prevZ));
      return {
        zoomWant: st.zoomWant,
        moved: dist > 1e-7,
        zChanged: dz > 1e-4,
        bigMove: dist > 0.02 || dz > 0.18,
        skin: currentSkin,
      };
    }

    async function renderAt(tSec, opts) {
      opts = opts || {};
      document.body.dataset.frameReady = "0";
      const tt = Math.max(0, Math.min(durationSec, Number(tSec) || 0));
      const mv = applyAt(tt);
      const kind = opts.open
        ? "open"
        : mv.bigMove
          ? "big"
          : mv.moved || mv.zChanged
            ? "small"
            : "still";
      const budget =
        currentSkin === "plane"
          ? { open: [800, 2800], big: [80, 400], small: [30, 180], still: [0, 0] }
          : { open: [1200, 4000], big: [120, 600], small: [50, 280], still: [0, 0] };
      const range = budget[kind] || budget.small;
      const settled =
        range[1] > 0 && opts.settle !== false
          ? await shortSettle(range[0] + (opts.extraMs || 0), range[1] + (opts.extraMs || 0))
          : { waitedMs: 0, timedOut: false, incomplete: incompleteImgs() };
      const zActual = map.getZoom();
      document.body.dataset.zoom = Number(zActual).toFixed(3);
      document.body.dataset.zoomWant = Number(mv.zoomWant).toFixed(3);
      document.body.dataset.settleKind = kind;
      document.body.dataset.baseRender = baseRender;
      document.body.dataset.tileIncomplete = String(settled.incomplete || 0);
      document.body.dataset.frameReady = "1";
      document.body.dataset.t = String(tt);
      document.body.dataset.ready = "1";
      setProgress(durationSec > 0 ? tt / durationSec : 0);
      return {
        t: tt,
        zoom: zActual,
        zoomWant: mv.zoomWant,
        kind: kind,
        moved: mv.moved,
        zChanged: mv.zChanged,
        bigMove: mv.bigMove,
        waitedMs: settled.waitedMs,
        timedOut: settled.timedOut,
        incomplete: settled.incomplete,
      };
    }

    // 与 record 默认 FPS 对齐；可用 ?fps=30 覆盖
    const previewFps = (function () {
      const m = location.search.match(/[?&]fps=(\d+)/i);
      const n = m ? Number(m[1]) : 30;
      return Math.max(12, Math.min(60, n || 30));
    })();

    function previewPlay() {
      if (!timeline || timeline.length < 2) return;
      stopPreview();
      previewStarted = true;
      startAt = performance.now();
      let lastFrame = -1;
      sub.textContent = "播放中（与交片同一时间轴 · " + previewFps + "fps 量化）";
      applyAt(0);
      const tick = function (now) {
        const elapsed = (now - startAt) / 1000;
        // 与 record 一致：帧号 0..N-1，t = f/FPS（末帧略小于 durationSec）
        const totalFrames = Math.max(1, Math.round(durationSec * previewFps));
        const frame = Math.min(totalFrames - 1, Math.floor(elapsed * previewFps));
        if (frame !== lastFrame) {
          lastFrame = frame;
          const t = frame / previewFps;
          applyAt(t);
          setProgress(durationSec > 0 ? Math.min(1, t / durationSec) : 0);
        }
        if (frame < totalFrames - 1) raf = requestAnimationFrame(tick);
        else {
          sub.textContent = "结束 · 点重播";
          setProgress(1);
        }
      };
      raf = requestAnimationFrame(tick);
    }

    function mountTimeline(tl, opts) {
      opts = opts || {};
      timeline = tl;
      if (opts.durationSec != null) durationSec = Number(opts.durationSec);
      else if (tl.length) {
        durationSec = Math.max(durationSec, tl[tl.length - 1].t);
      }
      window.__pushReady = true;
      document.body.dataset.ready = "1";
      window.__nativeMeta = {
        zoomMode: "nativeLive",
        interp: "linear",
        baseRender: baseRender,
        use3D: use3D,
        keys: timeline.length,
        source: opts.source || (explicitTimeline ? "timeline" : "route"),
      };
      applySkin(
        skinLocked ||
          (timeline[0] && timeline[0].skin) ||
          skinFromBrief ||
          "plane",
        true
      );
      try {
        applyAt(0);
      } catch (_) {}
      sub.textContent =
        "时间轴 " +
        timeline.length +
        " 关键帧 · " +
        Math.round(durationSec) +
        "s" +
        (opts.source === "route" ? "（由路线烘焙）" : "");
      tip.textContent = "同一时间轴 · 交片 npm run record";
      // nopreview=1：录制页不自动播预览 rAF，避免与 __renderAt 抢镜头
      if (!/\bnopreview=1(?:&|$)/.test(location.search)) {
        setTimeout(previewPlay, 400);
      }
    }

    function drawRouteDecor() {
      if (path.length < 2) return;
      map.add(
        new AMap.Polyline({
          path: path,
          strokeColor: "#35d0ff",
          strokeWeight: 9,
          strokeOpacity: 0.92,
          showDir: true,
          zIndex: 50,
          lineJoin: "round",
          lineCap: "round",
        })
      );
      new AMap.Marker({
        map: map,
        position: path[0],
        label: { content: "起点", direction: "right" },
      });
      new AMap.Marker({
        map: map,
        position: path[path.length - 1],
        label: { content: "终点", direction: "right" },
      });
      car = new AMap.Marker({
        map: map,
        position: path[0],
        content:
          '<div style="width:14px;height:14px;border-radius:50%;background:#7cffb2;border:2px solid #fff;box-shadow:0 0 12px #7cffb2"></div>',
        offset: new AMap.Pixel(-7, -7),
        zIndex: 100,
      });
    }

    function drawStops() {
      (cfg.stops || []).forEach(function (stop, i) {
        if (!stop || !Array.isArray(stop.lngLat) || stop.lngLat.length !== 2) return;
        new AMap.Marker({
          map: map,
          position: stop.lngLat,
          label: {
            content: String(stop.name || "途经" + (i + 1)),
            direction: "top",
          },
          zIndex: 80,
        });
      });
    }

    function mountPath(nextPath, km) {
      path =
        pathSmoothN > 0 ? bake.smoothPath(nextPath, pathSmoothN) : nextPath.slice();
      if (path.length < 2) {
        showErr("路径点不足");
        return;
      }
      if (km != null && cfg.distanceKm == null && !cfg._explicitDuration) {
        const spk = Number(cfg.secPerKm) || 12;
        durationSec = Math.max(60, Math.round(km * spk));
      }
      distMeta = bake.buildDist(path);
      drawRouteDecor();
      drawStops();
      const tl = bake.routeToTimeline(path, shots, durationSec, {
        use3D: use3D,
        headingMode: cfg.headingMode || "auto",
        lookAhead: lookAhead,
        edge: edge,
      });
      mountTimeline(tl, { durationSec: durationSec, source: "route" });
    }

    function beginRoute() {
      if (routeStarted) return;
      routeStarted = true;

      if (explicitTimeline) {
        drawStops();
        if (Array.isArray(cfg.path) && cfg.path.length >= 2) {
          path =
            pathSmoothN > 0 ? bake.smoothPath(cfg.path, pathSmoothN) : cfg.path.slice();
          distMeta = bake.buildDist(path);
          drawRouteDecor();
        }
        mountTimeline(explicitTimeline, {
          durationSec: durationSec,
          source: "timeline",
        });
        return;
      }

      sub.textContent = "规划路线中…";
      if (Array.isArray(cfg.path) && cfg.path.length >= 2) {
        mountPath(cfg.path, cfg.distanceKm);
        return;
      }

      const travelMode = String(cfg.travelMode || "driving").toLowerCase();
      const pluginName =
        travelMode === "walking"
          ? "AMap.Walking"
          : travelMode === "riding"
            ? "AMap.Riding"
            : "AMap.Driving";

      AMap.plugin([pluginName], function () {
        const hasLL =
          Array.isArray(cfg.fromLngLat) &&
          cfg.fromLngLat.length === 2 &&
          Array.isArray(cfg.toLngLat) &&
          cfg.toLngLat.length === 2;
        const origin = hasLL
          ? new AMap.LngLat(cfg.fromLngLat[0], cfg.fromLngLat[1])
          : cfg.from;
        const dest = hasLL
          ? new AMap.LngLat(cfg.toLngLat[0], cfg.toLngLat[1])
          : cfg.to;

        function onRoute(status, result) {
          const route =
            result && (result.routes || result.rides || result.walks || [])[0];
          if (status === "complete" && route) {
            const pts = [];
            (route.steps || []).forEach(function (step) {
              (step.path || []).forEach(function (p) {
                pts.push([p.lng, p.lat]);
              });
            });
            mountPath(pts, (route.distance || 0) / 1000);
          } else if (hasLL) {
            mountPath([cfg.fromLngLat, cfg.toLngLat], cfg.distanceKm);
          } else {
            showErr(
              "路径规划失败（" +
                travelMode +
                "）：" +
                status +
                "。请检查起终点，或改用 timeline 关键帧。"
            );
          }
        }

        const viaLngLats = (cfg.stops || [])
          .filter(function (s) {
            return s && Array.isArray(s.lngLat) && s.lngLat.length === 2;
          })
          .slice(0, 16)
          .map(function (s) {
            return new AMap.LngLat(s.lngLat[0], s.lngLat[1]);
          });

        if (travelMode === "walking") {
          new AMap.Walking().search(origin, dest, onRoute);
        } else if (travelMode === "riding") {
          new AMap.Riding().search(origin, dest, onRoute);
        } else {
          const driving = new AMap.Driving({
            policy: AMap.DrivingPolicy.LEAST_TIME,
          });
          if (viaLngLats.length) {
            driving.search(origin, dest, { waypoints: viaLngLats }, onRoute);
          } else {
            driving.search(origin, dest, onRoute);
          }
        }
      });
    }

    document.getElementById("btnReplay").onclick = function () {
      skinLocked = null;
      previewPlay();
    };
    function setCleanMode(on) {
      document.body.classList.toggle("clean", !!on);
      const label = document.body.classList.contains("clean") ? "显示控件" : "纯净出片";
      const btn = document.getElementById("btnClean");
      if (btn) btn.textContent = label;
    }
    document.getElementById("btnClean").onclick = function () {
      setCleanMode(!document.body.classList.contains("clean"));
    };
    const btnCleanFloat = document.getElementById("btnCleanFloat");
    if (btnCleanFloat) {
      btnCleanFloat.onclick = function () {
        setCleanMode(false);
      };
    }
    document.querySelectorAll("[data-skin]").forEach(function (btn) {
      btn.onclick = function () {
        skinLocked = btn.getAttribute("data-skin");
        applySkin(skinLocked, true);
      };
    });
    const btnUnlock = document.getElementById("btnSkinAuto");
    if (btnUnlock) {
      btnUnlock.onclick = function () {
        skinLocked = null;
        tip.textContent = "已恢复按时间轴皮肤";
      };
    }
    const btnTraffic = document.querySelector('[data-overlay="traffic"]');
    if (btnTraffic) {
      btnTraffic.onclick = function () {
        trafficWanted = !trafficOn;
        setTrafficVisible(trafficWanted);
        tip.textContent = trafficOn ? "路况层已开" : "路况层已关";
      };
      if (trafficWanted) setTrafficVisible(true);
    }

    map.on("complete", beginRoute);
    setTimeout(beginRoute, 2500);
    window.addEventListener("resize", function () {
      try {
        map.resize();
      } catch (_) {}
    });

    window.__renderAt = renderAt;
    window.__extraSettle = function (extraMs) {
      const ms = Math.max(0, Number(extraMs) || 0);
      return shortSettle(Math.min(60, ms), ms);
    };
    window.__getDuration = function () {
      return durationSec;
    };
    window.__mapLive = {
      applySkin: function (s) {
        skinLocked = s;
        applySkin(s, true);
      },
      unlockSkin: function () {
        skinLocked = null;
      },
      replay: previewPlay,
      renderAt: renderAt,
      getTimeline: function () {
        return timeline;
      },
      getState: function () {
        return {
          skin: currentSkin,
          use3D: use3D,
          webglOk: webglOk,
          previewing: previewStarted,
          ready: !!window.__pushReady,
          baseRender: baseRender,
          zoomMode: "nativeLive",
          keys: timeline ? timeline.length : 0,
          durationSec: durationSec,
          pitch: map.getPitch && map.getPitch(),
          zoom: map.getZoom && map.getZoom(),
        };
      },
    };
  }
})();
