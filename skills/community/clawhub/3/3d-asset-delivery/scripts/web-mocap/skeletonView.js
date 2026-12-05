import * as THREE from 'three';

/**
 * 下层主展示区：动捕骨架 3D 视图。
 *
 * 定位：这是「骨架构建效果」的主视图，所以：
 *  - 尺寸最大、可拖拽旋转、滚轮缩放；
 *  - 两只手用不同色相（左手翡翠绿、右手琥珀橙），关节球带辉光贴片，骨骼有描边光；
 *  - 带地面网格、坐标轴、暗角背景，读起来像动捕软件的工程视图；
 *  - 没有手时显示引导文案，不空白。
 *
 * 另附 2D 人体骨架画布（Pose 33 点），作为辅助视图。
 */

const POSE_EDGES = [
  [11, 12], [11, 13], [13, 15], [12, 14], [14, 16],
  [11, 23], [12, 24], [23, 24],
  [23, 25], [25, 27], [24, 26], [26, 28],
  [27, 29], [29, 31], [28, 30], [30, 32],
  [27, 31], [28, 32],
  [0, 11], [0, 12],
];

const HAND_EDGES = [
  [0, 1], [1, 2], [2, 3], [3, 4],
  [0, 5], [5, 6], [6, 7], [7, 8],
  [5, 9], [9, 10], [10, 11], [11, 12],
  [9, 13], [13, 14], [14, 15], [15, 16],
  [13, 17], [17, 18], [18, 19], [19, 20],
  [0, 17],
];

/** 关键点名称（用于 3D 视图里的关键标注） */
const JOINT_NAMES = [
  '腕', '拇指根', '拇指节', '拇指节', '拇指尖',
  '食指根', '食指节', '食指节', '食指尖',
  '中指根', '中指节', '中指节', '中指尖',
  '无名指根', '无名指节', '无名指节', '无名指尖',
  '小指根', '小指节', '小指节', '小指尖',
];

/** 左/右手的配色 */
const HAND_COLORS = {
  left: { joint: 0x6de0b8, bone: 0x1f7a63, glow: 0x7dffe0 },
  right: { joint: 0xffb072, bone: 0x8a4a1c, glow: 0xffc48a },
};

/** 径向辉光贴图（程序化生成，不依赖图片） */
let _glowTex = null;
function glowTexture() {
  if (_glowTex) return _glowTex;
  const size = 128;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const ctx = canvas.getContext('2d');
  const g = ctx.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  g.addColorStop(0, 'rgba(255,255,255,1)');
  g.addColorStop(0.3, 'rgba(255,255,255,0.5)');
  g.addColorStop(0.7, 'rgba(255,255,255,0.08)');
  g.addColorStop(1, 'rgba(255,255,255,0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, size, size);
  _glowTex = new THREE.CanvasTexture(canvas);
  _glowTex.colorSpace = THREE.SRGBColorSpace;
  return _glowTex;
}

export class SkeletonView {
  /**
   * @param {HTMLCanvasElement} canvas 2D canvas（人体骨架）
   */
  constructor(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    this.dpr = Math.min(window.devicePixelRatio || 1, 2);

    /* ---------- 3D 主视图 ---------- */
    this.scene = new THREE.Scene();
    this.scene.fog = new THREE.Fog(0x070b14, 3.2, 9);

    this.camera = new THREE.PerspectiveCamera(38, 1, 0.05, 60);
    this.camera.position.set(0, 0.35, 1.75);

    this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
    this.renderer.setPixelRatio(this.dpr);
    this.renderer.setClearColor(0x070b14, 1);
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.15;

    this.root = new THREE.Group();
    this.scene.add(this.root);

    // 灯光：柔和环境 + 两侧补光，让金属/发光材质有层次
    this.scene.add(new THREE.AmbientLight(0x6f8fbf, 0.7));
    const key = new THREE.DirectionalLight(0xffffff, 1.1);
    key.position.set(2, 3, 3);
    this.scene.add(key);
    const rim = new THREE.DirectionalLight(0x4a7fd4, 0.7);
    rim.position.set(-2.5, -1, -2);
    this.scene.add(rim);

    // 地面网格 + 坐标轴
    const grid = new THREE.GridHelper(3.2, 26, 0x1b3a5c, 0x0e1c2e);
    grid.position.y = -0.42;
    grid.material.transparent = true;
    grid.material.opacity = 0.55;
    this.scene.add(grid);

    const axes = new THREE.AxesHelper(0.22);
    axes.position.set(-0.62, -0.42, 0.35);
    this.scene.add(axes);

    // 地面淡光斑（给画面一个落点）
    const pool = new THREE.Mesh(
      new THREE.CircleGeometry(0.95, 48),
      new THREE.MeshBasicMaterial({
        color: 0x123050, transparent: true, opacity: 0.35,
        blending: THREE.AdditiveBlending, depthWrite: false,
      })
    );
    pool.rotation.x = -Math.PI / 2;
    pool.position.y = -0.415;
    this.scene.add(pool);

    /* ---------- 手部骨架对象 ---------- */
    this.handSlots = [];
    this.hands = [];

    /* ---------- 2D 数据 ---------- */
    this.poseLandmarks = null;

    /* ---------- 交互：拖拽旋转 / 滚轮缩放 ---------- */
    this.orbit = { yaw: 0.0, pitch: 0.12, dist: 1.75, dragging: false, px: 0, py: 0 };
    this._bindOrbit();

    this._resize();
    window.addEventListener('resize', () => this._resize());
  }

  mount3D(container) {
    container.appendChild(this.renderer.domElement);
    this.orbitEl = container;
    this._bindOrbit();
    // 挂载后容器才有真实布局尺寸，此时再算一次；并用 ResizeObserver 跟随面板变化
    this.sync3DSize();
    if (typeof ResizeObserver !== 'undefined') {
      this._ro = new ResizeObserver(() => this.sync3DSize());
      this._ro.observe(container);
    }
  }

  _bindOrbit() {
    const el = this.orbitEl || this.renderer.domElement;
    if (el.dataset.orbitBound) return;
    el.dataset.orbitBound = '1';

    el.addEventListener('pointerdown', (e) => {
      this.orbit.dragging = true;
      this.orbit.px = e.clientX;
      this.orbit.py = e.clientY;
      el.setPointerCapture?.(e.pointerId);
    });
    el.addEventListener('pointermove', (e) => {
      if (!this.orbit.dragging) return;
      const dx = e.clientX - this.orbit.px;
      const dy = e.clientY - this.orbit.py;
      this.orbit.px = e.clientX;
      this.orbit.py = e.clientY;
      this.orbit.yaw -= dx * 0.008;
      this.orbit.pitch = THREE.MathUtils.clamp(this.orbit.pitch + dy * 0.006, -1.1, 1.1);
    });
    const up = () => { this.orbit.dragging = false; };
    el.addEventListener('pointerup', up);
    el.addEventListener('pointercancel', up);
    el.addEventListener('wheel', (e) => {
      e.preventDefault();
      this.orbit.dist = THREE.MathUtils.clamp(this.orbit.dist * (1 + e.deltaY * 0.0012), 0.7, 4.5);
    }, { passive: false });
  }

  _resize() {
    /* 2D canvas */
    const rect = this.canvas.getBoundingClientRect();
    const w = Math.max(200, rect.width);
    const h = Math.max(120, rect.height);
    this.canvas.width = Math.floor(w * this.dpr);
    this.canvas.height = Math.floor(h * this.dpr);
    this.canvas.style.width = w + 'px';
    this.canvas.style.height = h + 'px';
    this.ctx.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
    this.w = w;
    this.h = h;

    this.sync3DSize();
  }

  sync3DSize() {
    const box = this.orbitEl;
    if (!box) return;
    const w3 = Math.max(220, box.clientWidth);
    const h3 = Math.max(140, box.clientHeight);
    // 尺寸没变就不重设，避免每帧重建画布
    if (this._w3 === w3 && this._h3 === h3) return;
    this._w3 = w3;
    this._h3 = h3;
    this.renderer.setSize(w3, h3, false);
    const c = this.renderer.domElement;
    c.style.width = w3 + 'px';
    c.style.height = h3 + 'px';
    this.camera.aspect = w3 / h3;
    this.camera.updateProjectionMatrix();
  }

  /* ------------------------------------------------------------------ */
  /* 数据入口                                                            */
  /* ------------------------------------------------------------------ */

  setPose(landmarks) {
    this.poseLandmarks = landmarks;
  }

  setHands(hands) {
    this.hands = hands || [];
    this._syncHandObjects(this.hands.length);
  }

  /** 按手数量懒创建/复用骨架对象 */
  _syncHandObjects(count) {
    while (this.handSlots.length < count) {
      const slot = this._buildHandSlot();
      this.handSlots.push(slot);
      this.root.add(slot.group);
    }
    for (let i = 0; i < this.handSlots.length; i++) {
      this.handSlots[i].group.visible = i < count;
    }
  }

  _buildHandSlot() {
    const group = new THREE.Group();

    // 左手/右手配色由 setHands 时的 handedness 决定，这里先给默认
    const colorSet = HAND_COLORS.right;
    const jointMat = new THREE.MeshStandardMaterial({
      color: colorSet.joint,
      emissive: colorSet.joint,
      emissiveIntensity: 0.85,
      roughness: 0.35,
      metalness: 0.15,
    });
    const boneMat = new THREE.MeshStandardMaterial({
      color: colorSet.bone,
      emissive: colorSet.bone,
      emissiveIntensity: 0.5,
      roughness: 0.45,
      metalness: 0.35,
    });

    const joints = [];
    const glows = [];
    for (let i = 0; i < 21; i++) {
      const r = i === 0 ? 0.021 : (i % 4 === 0 ? 0.012 : 0.0145);
      const mesh = new THREE.Mesh(new THREE.SphereGeometry(r, 18, 14), jointMat);
      joints.push(mesh);
      group.add(mesh);

      // 辉光贴片：用 Sprite 叠加，骨架读起来更「动捕软件」
      const spr = new THREE.Sprite(new THREE.SpriteMaterial({
        map: glowTexture(),
        color: colorSet.glow,
        transparent: true,
        opacity: 0.5,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      }));
      spr.scale.setScalar(0.075);
      glows.push(spr);
      group.add(spr);
    }

    const bones = [];
    for (let i = 0; i < HAND_EDGES.length; i++) {
      const mesh = new THREE.Mesh(new THREE.CylinderGeometry(0.0075, 0.0075, 1, 10), boneMat);
      bones.push(mesh);
      group.add(mesh);
    }

    // 掌面轮廓：五点连线，强化「骨架构建」读感
    const palmGeo = new THREE.BufferGeometry().setFromPoints(
      Array.from({ length: 5 }, () => new THREE.Vector3())
    );
    const palmLine = new THREE.LineLoop(
      palmGeo,
      new THREE.LineBasicMaterial({ color: colorSet.glow, transparent: true, opacity: 0.35 })
    );
    group.add(palmLine);

    // 关键点名称标签（只标 3 个：腕、中指尖、食指尖）
    const labels = [0, 8, 12].map((idx) => {
      const c = document.createElement('canvas');
      c.width = 128; c.height = 40;
      const tex = new THREE.CanvasTexture(c);
      tex.colorSpace = THREE.SRGBColorSpace;
      const spr = new THREE.Sprite(new THREE.SpriteMaterial({
        map: tex, transparent: true, depthWrite: false, depthTest: false,
      }));
      spr.scale.set(0.16, 0.05, 1);
      group.add(spr);
      return { idx, canvas: c, tex, sprite: spr };
    });

    return { group, joints, bones, glows, palmLine, labels, jointMat, boneMat, colorSet };
  }

  /** 根据手的左右标签更新配色 */
  _applyHandColor(slot, isLeft) {
    const colorSet = isLeft ? HAND_COLORS.left : HAND_COLORS.right;
    if (slot.colorSet === colorSet) return;
    slot.colorSet = colorSet;
    slot.jointMat.color.setHex(colorSet.joint);
    slot.jointMat.emissive.setHex(colorSet.joint);
    slot.boneMat.color.setHex(colorSet.bone);
    slot.boneMat.emissive.setHex(colorSet.bone);
    slot.palmLine.material.color.setHex(colorSet.glow);
    for (const g of slot.glows) g.material.color.setHex(colorSet.glow);
  }

  /* ------------------------------------------------------------------ */
  /* 渲染                                                                */
  /* ------------------------------------------------------------------ */

  update3D() {
    const up = new THREE.Vector3(0, 1, 0);
    const a = new THREE.Vector3();
    const b = new THREE.Vector3();
    const dir = new THREE.Vector3();
    const q = new THREE.Quaternion();

    for (let h = 0; h < this.hands.length; h++) {
      const slot = this.handSlots[h];
      if (!slot) continue;
      const hand = this.hands[h];
      const wl = hand.worldLandmarks;
      if (!wl) { slot.group.visible = false; continue; }
      slot.group.visible = true;

      this._applyHandColor(slot, hand.handedness === 'Left');

      // 居中：以手部几何中心为原点（worldLandmarks 原点即几何中心）
      for (let i = 0; i < 21; i++) {
        const p = wl[i];
        // MediaPipe 世界坐标：x 右、y 下、z 朝镜头为负 → 场景 y 上、z 朝镜头
        a.set(p.x, -p.y, -p.z);
        slot.joints[i].position.copy(a);
        slot.glows[i].position.copy(a);
        // 关节球大小按远近微调，制造层次
        slot.glows[i].scale.setScalar(i === 0 ? 0.10 : 0.06);
      }

      for (let i = 0; i < HAND_EDGES.length; i++) {
        const [ia, ib] = HAND_EDGES[i];
        a.copy(slot.joints[ia].position);
        b.copy(slot.joints[ib].position);
        dir.subVectors(b, a);
        const len = dir.length();
        if (len < 1e-6) continue;
        dir.normalize();
        q.setFromUnitVectors(up, dir);
        slot.bones[i].position.copy(a).addScaledVector(dir, len * 0.5);
        slot.bones[i].quaternion.copy(q);
        slot.bones[i].scale.set(1, len, 1);
      }

      // 掌面轮廓
      const palmIds = [0, 5, 9, 13, 17];
      const pos = slot.palmLine.geometry.attributes.position;
      for (let i = 0; i < palmIds.length; i++) {
        const p = slot.joints[palmIds[i]].position;
        pos.setXYZ(i, p.x, p.y, p.z);
      }
      pos.needsUpdate = true;

      // 标签跟随
      for (const lb of slot.labels) {
        const p = slot.joints[lb.idx].position;
        lb.sprite.position.set(p.x, p.y + 0.035, p.z);
        this._drawLabel(lb, JOINT_NAMES[lb.idx]);
      }

      // 两只手时各自平移，避免重叠
      if (this.hands.length > 1) {
        slot.group.position.x = h === 0 ? -0.16 : 0.16;
        slot.group.position.y = 0.02;
      } else {
        slot.group.position.set(0, 0.02, 0);
      }
    }

    // 轨道相机
    const o = this.orbit;
    this.camera.position.set(
      Math.sin(o.yaw) * Math.cos(o.pitch) * o.dist,
      Math.sin(o.pitch) * o.dist + 0.12,
      Math.cos(o.yaw) * Math.cos(o.pitch) * o.dist
    );
    this.camera.lookAt(0, 0.02, 0);

    this.renderer.render(this.scene, this.camera);
  }

  _drawLabel(lb, text) {
    const c = lb.canvas;
    const ctx = c.getContext('2d');
    ctx.clearRect(0, 0, c.width, c.height);
    ctx.font = '600 20px "PingFang SC", system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillStyle = 'rgba(180,220,255,0.9)';
    ctx.fillText(text, c.width / 2, c.height / 2);
    lb.tex.needsUpdate = true;
  }

  /** 2D 绘制人体骨架 */
  drawPose() {
    const ctx = this.ctx;
    const { w, h } = this;
    ctx.clearRect(0, 0, w, h);

    // 背景网格
    ctx.strokeStyle = 'rgba(120,170,220,0.07)';
    ctx.lineWidth = 1;
    const step = 26;
    ctx.beginPath();
    for (let x = 0; x <= w; x += step) { ctx.moveTo(x + 0.5, 0); ctx.lineTo(x + 0.5, h); }
    for (let y = 0; y <= h; y += step) { ctx.moveTo(0, y + 0.5); ctx.lineTo(w, y + 0.5); }
    ctx.stroke();

    const lm = this.poseLandmarks;
    if (!lm || lm.length < 33) {
      ctx.fillStyle = 'rgba(150,180,210,0.42)';
      ctx.font = '11px ui-monospace, Menlo, monospace';
      ctx.textAlign = 'center';
      ctx.fillText('等待人体骨架 · 请确保上半身入镜', w / 2, h / 2);
      return { points: 0, edges: 0 };
    }

    const X = (p) => p.x * w;
    const Y = (p) => p.y * h;

    let edgeCount = 0;
    ctx.lineWidth = 2;
    for (const [a, b] of POSE_EDGES) {
      const pa = lm[a], pb = lm[b];
      if (!pa || !pb) continue;
      if (pa.visibility !== undefined && (pa.visibility < 0.35 || pb.visibility < 0.35)) continue;
      ctx.strokeStyle = 'rgba(110,200,255,0.5)';
      ctx.beginPath();
      ctx.moveTo(X(pa), Y(pa));
      ctx.lineTo(X(pb), Y(pb));
      ctx.stroke();
      edgeCount++;
    }

    let pointCount = 0;
    for (let i = 0; i < 33; i++) {
      const p = lm[i];
      if (!p) continue;
      if (p.visibility !== undefined && p.visibility < 0.35) continue;
      const left = [11, 13, 15, 23, 25, 27, 29, 31].includes(i);
      const right = [12, 14, 16, 24, 26, 28, 30, 32].includes(i);
      ctx.fillStyle = left ? 'rgba(120,235,190,0.9)' : right ? 'rgba(255,180,120,0.9)' : 'rgba(150,205,255,0.9)';
      ctx.beginPath();
      ctx.arc(X(p), Y(p), 3, 0, Math.PI * 2);
      ctx.fill();
      pointCount++;
    }

    return { points: pointCount, edges: edgeCount };
  }

  /** 统计手部骨架规模 */
  handStats() {
    let joints = 0, bones = 0;
    for (const h of this.hands) {
      if (!h.worldLandmarks) continue;
      joints += 21;
      bones += HAND_EDGES.length;
    }
    return { joints, bones };
  }

  dispose() {
    this.renderer.dispose();
  }
}

export { HAND_EDGES, POSE_EDGES };
