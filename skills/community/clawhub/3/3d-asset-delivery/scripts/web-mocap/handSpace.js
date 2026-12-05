import * as THREE from 'three';

/**
 * 手部坐标空间统一模块。
 *
 * 背景：MediaPipe 同时给出两套坐标，含义不同，直接混用会导致手「不跟手」「左右反」「穿模」：
 *   - landmarks（图像归一化）：x/y ∈ [0,1]，z 与 x 同尺度，表示相对腕点的深度。
 *     携带「手在画面里的位置与投影形状」，但尺寸是投影值。
 *   - worldLandmarks（米制）：原点在手部几何中心，尺度真实。
 *     携带「手的立体结构与真实比例」，但不含画面位置。
 *
 * 方案：形状用 worldLandmarks，位置用 landmarks，二者在同一「相机坐标系」里对齐后合并。
 *
 * 对齐方式：不假设两套坐标轴同向，而是**用数据自校准**。
 *   取「腕点 → 中指掌指」「腕点 → 小指掌指」两组差值，
 *   在世界坐标与图像坐标中分别计算它们的点积符号。
 *   两者描述的是同一根物理向量，符号一致说明该轴同向，相反说明该轴反了。
 *   累计多帧后确定每轴符号，从而对任何 MediaPipe 版本/模型的轴约定都成立。
 *
 * 尺寸与深度：手的真实长度固定（米），画面投影长度随距离变化。
 *   用投影长度反推手离镜头的相对远近 → 映射成场景深度，让手「推近拉远」有视差。
 *
 * 镜像：在 CSS 层做（canvas 与 video 一起 scaleX(-1)），不对几何取反。
 *   几何取反会翻转三角形绕序，导致背面剔除出错、手变黑面。
 */

/** 全局视图参数 */
export const view = {
  aspect: 16 / 9,      // 视频宽高比
  fov: 46,             // 相机垂直视场角（度），与 main.js 保持一致
  depth: 2.0,          // 手部所在的标称深度（场景单位）
  unitScale: 1.7,      // 画面全高对应的场景长度
  metersToScene: 2.6,  // 米 → 场景单位
  /** 自校准得到的每轴符号：世界坐标 → 场景坐标 */
  axisX: 1, axisY: -1, axisZ: -1,
  /** 校准累计 */
  accX: 0, accY: 0, accZ: 0,
  samples: 0,
  calibrated: false,
};

export function setViewParams({ aspect, fov, depth }) {
  if (aspect) view.aspect = aspect;
  if (fov) view.fov = fov;
  if (depth) view.depth = depth;
  _refreshUnitScale();
}

function _refreshUnitScale() {
  const halfH = view.depth * Math.tan((view.fov * Math.PI) / 360);
  view.unitScale = halfH * 2;
}

/** 场景单位下的半高 / 半宽（给定深度处） */
export function frustumHalf(depth = view.depth) {
  const halfH = depth * Math.tan((view.fov * Math.PI) / 360);
  return { halfH, halfW: halfH * view.aspect };
}

/**
 * 图像归一化坐标 → 场景坐标（位于标称深度平面，保持相机原始朝向）。
 */
export function imageToScene(x, y, depth = view.depth) {
  const { halfH, halfW } = frustumHalf(depth);
  return new THREE.Vector3((x - 0.5) * 2 * halfW, (0.5 - y) * 2 * halfH, 0);
}

/* ------------------------------------------------------------------ */
/* 轴向自校准                                                            */
/* ------------------------------------------------------------------ */

/**
 * 用世界坐标与图像坐标在同一批关键点上做点积符号比对，逐轴确定方向。
 * 累计到一定样本量后才锁定，避免单帧抖动导致左右翻转。
 */
export function calibrateAxes(world, img) {
  if (!world || !img || world.length < 21 || img.length < 21) return;

  // 取腕点与几个指关节构成的差值向量
  const pairs = [[0, 9], [0, 17], [0, 5], [5, 17], [9, 12], [0, 4]];
  let sx = 0, sy = 0, sz = 0;
  for (const [i, j] of pairs) {
    const wx = world[j].x - world[i].x;
    const wy = world[j].y - world[i].y;
    const wz = world[j].z - world[i].z;
    const ix = img[j].x - img[i].x;
    const iy = img[j].y - img[i].y;
    const iz = img[j].z - img[i].z;
    sx += wx * ix;
    sy += wy * iy;
    sz += wz * iz;
  }
  view.accX += sx;
  view.accY += sy;
  view.accZ += sz;
  view.samples++;

  if (!view.calibrated && view.samples >= 8) {
    view.axisX = view.accX >= 0 ? 1 : -1;
    view.axisY = view.accY >= 0 ? 1 : -1;
    view.axisZ = view.accZ >= 0 ? 1 : -1;
    view.calibrated = true;
  }
}

/** 强制设定轴向（调试与测试用） */
export function setAxisSigns({ x, y, z }) {
  if (x !== undefined) view.axisX = x;
  if (y !== undefined) view.axisY = y;
  if (z !== undefined) view.axisZ = z;
  view.calibrated = true;
}

/* ------------------------------------------------------------------ */
/* 世界坐标 → 场景局部坐标                                              */
/* ------------------------------------------------------------------ */

/**
 * 把米制世界关键点转成场景单位的局部坐标。
 *
 * 轴向关系分两层：
 *   1. 固定层：场景 y 向上、图像/世界 y 向下 → 恒取反；
 *      相机在场景 +z，MediaPipe「z 越小越靠近镜头」→ 恒取反。
 *   2. 校准层：axisX/Y/Z 是世界轴相对图像轴的符号（数据自校准）。
 *
 * @param {Array} world 米制关键点
 * @param {number} scale 米 → 场景单位
 * @param {THREE.Vector3[]} out 复用的输出数组（长度需 ≥ 21）
 */
export function worldToLocal(world, scale, out) {
  const { axisX, axisY, axisZ } = view;
  for (let i = 0; i < world.length; i++) {
    const p = world[i];
    out[i].set(
      p.x * scale * axisX,
      -p.y * scale * axisY,
      -p.z * scale * axisZ,
    );
  }
  return out;
}

/* ------------------------------------------------------------------ */
/* 画面位置与深度                                                       */
/* ------------------------------------------------------------------ */

/** 手在画面中的投影跨度（归一化，x 已按宽高比校正） */
function projectedSpan(img) {
  const dx = (img[9].x - img[0].x) * view.aspect;
  const dy = img[9].y - img[0].y;
  return Math.hypot(dx, dy);
}

/** 名义投影跨度：普通手臂前伸、手腕到中指掌指约占画面宽度 16% */
const NOMINAL_SPAN = 0.16;

/**
 * 计算一只手在场景中的位置信息。
 * @param {{landmarks:Array, worldLandmarks:Array}} hand
 */
export function handSceneInfo(hand) {
  const img = hand.landmarks;
  const wl = hand.worldLandmarks;
  if (!img || !wl) {
    return { center: new THREE.Vector3(0, 1.1, 0), palm: new THREE.Vector3(0, 1.1, 0), depth: 0 };
  }

  // 深度：手在画面里越大 → 离镜头越近 → 场景 z 越大（相机在 +z）
  const span = projectedSpan(img);
  const dz = THREE.MathUtils.clamp((span / NOMINAL_SPAN - 1) * view.depth * 0.55, -0.7, 0.95);

  let cx = 0, cy = 0;
  for (let i = 0; i < 21; i++) { cx += img[i].x; cy += img[i].y; }
  cx /= 21; cy /= 21;

  const center = imageToScene(cx, cy);
  center.z = dz;

  const palmIds = [0, 5, 9, 13, 17];
  let px = 0, py = 0;
  for (const i of palmIds) { px += img[i].x; py += img[i].y; }
  px /= palmIds.length; py /= palmIds.length;
  const palm = imageToScene(px, py);
  palm.z = dz;

  return { center, palm, depth: dz };
}

/**
 * 依据手的投影大小微调「米 → 场景单位」比例，
 * 让虚拟手在画面中的大小跟真人手一致（远近变化时自动补偿）。
 */
export function tuneMetersToScene(world, img) {
  if (!world || !img) return view.metersToScene;
  const imgSpan = projectedSpan(img);
  const worldSpan = Math.hypot(
    world[9].x - world[0].x,
    world[9].y - world[0].y,
    world[9].z - world[0].z,
  );
  if (imgSpan < 1e-4 || worldSpan < 1e-4) return view.metersToScene;

  // 手在屏幕上应有的长度 = 投影跨度 × 每单位场景长度
  const target = imgSpan * view.unitScale;
  // 真实长度在屏幕上的投影会因手的倾斜而略短，留 12% 余量
  const raw = target / (worldSpan * 0.88);
  const clamped = THREE.MathUtils.clamp(raw, 1.2, 9);
  view.metersToScene += (clamped - view.metersToScene) * 0.12;
  return view.metersToScene;
}
