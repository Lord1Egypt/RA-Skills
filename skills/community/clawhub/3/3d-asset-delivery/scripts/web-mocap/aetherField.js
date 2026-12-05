import * as THREE from 'three';

/**
 * 红色以太粒子（第二版）。
 *
 * 用户反馈修正：
 *  - 「一坨粉光」→ 去掉大面积星云/辉光 Sprite 底（那是糊成团的元凶），只保留真粒子；
 *  - 「做成 3D 粒子的形式」→ 每颗粒子渲染成**立体小球**观感：
 *      片元着色器画「带球面明暗的圆点」（法线近似 + 高光 + 边缘亮环），
 *      加 depthTest（真 3D 前后遮挡），粒子本身有大小随机与前后层次；
 *  - 「不规则圆团」→ 初始分布不再是均匀压扁球，而是**低频噪声变形的不规则团块**
 *      （用 simplex 式噪声把基点推开/拉拢，形成分叉、团簇、丝缕状结构）；
 *  - 「根据手部动作微调变换形状」→ 手不再只是「吸过去」：
 *      张开度(openness)控制团块膨胀/收缩，手腕速度控制拉伸方向，
 *      手位置仍是引力核心（漩涡缠绕）。
 */

const VERT = /* glsl */`
  attribute float aSeed;
  attribute float aSize;

  uniform float uTime;
  uniform float uSize;
  uniform float uPixelRatio;
  uniform float uBurst;
  uniform vec3  uHand[2];
  uniform float uHandW[2];
  uniform float uOpen[2];
  uniform vec3  uVel[2];

  varying float vHeat;
  varying float vAlpha;
  varying float vSeed;

  void main() {
    float t = uTime;
    vec3 p = position;

    // —— 慢速漂移：每颗粒子绕自身基点小幅游动（团是活的，但形状大体保持）——
    float dr = 0.06 + 0.05 * aSeed;
    p.x += sin(t * (0.35 + aSeed * 0.4) + aSeed * 40.0) * dr;
    p.y += cos(t * (0.28 + aSeed * 0.35) + aSeed * 55.0) * dr;
    p.z += sin(t * (0.32 + aSeed * 0.3) + aSeed * 25.0) * dr;

    // —— 手部交互 ——
    float heat = 0.0;
    for (int i = 0; i < 2; i++) {
      if (uHandW[i] > 0.5) {
        vec3 d = uHand[i] - p;
        float dist = length(d);
        // 引力范围随张开度变大：张开 = 更大的影响半径（团被「摊开」）
        float reach = mix(1.1, 2.1, uOpen[i]);
        float infl = smoothstep(reach, 0.05, dist) * uHandW[i];
        // 漩涡切向：绕手打旋而不是直线吸过去
        vec3 tang = normalize(cross(vec3(0.0, 1.0, 0.0), d + vec3(1e-4)));
        // 手速决定拉伸：动得快，团被甩长（速度方向的拉伸 + 垂直压缩）
        vec3 vdir = normalize(uVel[i] + vec3(1e-4));
        float speed = clamp(length(uVel[i]) * 0.35, 0.0, 1.2);
        float along = dot(d, vdir);
        p += d * infl * 0.42 * (1.0 - speed * 0.35);
        p += tang * infl * 0.30;
        p -= vdir * along * infl * speed * 0.55;
        // 张开度：张开时把附近粒子往外推（团膨胀），握拳时收拢
        p -= normalize(d + vec3(1e-4)) * infl * (uOpen[i] - 0.5) * 0.5;
        heat += infl;
      }
    }

    // —— 施法爆发：径向外推 ——
    if (uBurst > 0.001) {
      vec3 dir = normalize(p + vec3(1e-4));
      p += dir * uBurst * (0.5 + 0.8 * fract(sin(aSeed * 7.0) * 43758.5453));
      heat += uBurst * 0.7;
    }

    vHeat = clamp(heat, 0.0, 1.0);
    vSeed = aSeed;

    vec4 mv = modelViewMatrix * vec4(p, 1.0);
    gl_Position = projectionMatrix * mv;

    // 前后层次：近大远小，配合球面着色形成 3D 感
    float depthFade = clamp(3.2 / -mv.z, 0.3, 1.15);
    gl_PointSize = uSize * uPixelRatio * aSize * depthFade * (1.0 + vHeat * 1.1);
    vAlpha = (0.45 + 0.55 * vHeat) * (0.8 + 0.2 * sin(t * 1.7 + aSeed * 60.0));
  }
`;

const FRAG = /* glsl */`
  precision highp float;
  uniform vec3 uColorDeep;
  uniform vec3 uColorBright;
  uniform vec3 uColorCore;
  varying float vHeat;
  varying float vAlpha;
  varying float vSeed;

  void main() {
    vec2 uv = gl_PointCoord - 0.5;
    float r = length(uv);
    if (r > 0.5) discard;

    // —— 球面法线近似：把圆点当小球着色 ——
    // n.z 朝观察者，n.xy 是切向分量 → 中心亮、边缘暗的经典球面
    vec3 n = vec3(uv * 2.0, sqrt(max(0.0, 1.0 - dot(uv * 2.0, uv * 2.0))));
    float lambert = clamp(dot(n, normalize(vec3(-0.35, 0.5, 0.8))), 0.0, 1.0);
    // 高光：小球左上一点亮斑
    float spec = pow(clamp(dot(reflect(-normalize(vec3(-0.35, 0.5, 0.8)), n), vec3(0.0, 0.0, 1.0)), 0.0, 1.0), 24.0);
    // 边缘亮环：以太的「能量边」读感
    float rim = smoothstep(0.5, 0.42, r) * smoothstep(0.30, 0.46, r);

    vec3 col = mix(uColorDeep, uColorBright, vHeat);
    col = col * (0.35 + 0.75 * lambert) + uColorBright * rim * 0.35;
    col += uColorCore * spec * (0.4 + vHeat * 0.8);

    float a = smoothstep(0.5, 0.32, r) * vAlpha;
    gl_FragColor = vec4(col, a);
  }
`;

/** 2D 噪声（simplex 简化版）：生成「不规则团块」的基点扰动场 */
function makeNoise2D() {
  // 值噪声 + 双线性平滑，足够做团块形状
  const SIZE = 64;
  const grid = new Float32Array(SIZE * SIZE);
  for (let i = 0; i < grid.length; i++) grid[i] = Math.random() * 2 - 1;
  const at = (x, y) => {
    const xi = ((Math.floor(x) % SIZE) + SIZE) % SIZE;
    const yi = ((Math.floor(y) % SIZE) + SIZE) % SIZE;
    return grid[yi * SIZE + xi];
  };
  const fade = (t) => t * t * (3 - 2 * t);
  return (x, y) => {
    const fx = fade(x - Math.floor(x));
    const fy = fade(y - Math.floor(y));
    const a = at(x, y), b = at(x + 1, y), c = at(x, y + 1), d = at(x + 1, y + 1);
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy;
  };
}

/** 值噪声 hash */
function hash3(n) {
  return fract(Math.sin(n) * 43758.5453123);
}
function fract(x) { return x - Math.floor(x); }

export class AetherField {
  constructor(opts = {}) {
    this.count = opts.count ?? 16000;
    this.radius = opts.radius ?? 1.35;
    this.group = new THREE.Group();
    this.group.name = 'aether-field';

    const geo = new THREE.BufferGeometry();
    const pos = new Float32Array(this.count * 3);
    const seed = new Float32Array(this.count);
    const size = new Float32Array(this.count);

    // —— 不规则团块分布 ——
    // 思路：先均匀撒在球内，再用低频噪声场把点沿径向推挤/拉伸，
    // 噪声大的方向凸出（分叉丝缕），小的方向凹陷（沟壑）→ 不规则圆团
    const noise = makeNoise2D();
    // 给噪声场选一个随机相位，每次刷新页面团块形状都不同
    const phase = Math.random() * 100;
    // 少量粒子做成拖出的「触须」（团块的不规则延伸）
    const tendrilCount = Math.floor(this.count * 0.18);

    for (let i = 0; i < this.count; i++) {
      const u = Math.random(), v = Math.random(), w = Math.random();
      let rr = this.radius * Math.cbrt(u);
      const theta = 2 * Math.PI * v;
      const phi = Math.acos(2 * w - 1);
      let x = rr * Math.sin(phi) * Math.cos(theta);
      let y = rr * Math.cos(phi);
      let z = rr * Math.sin(phi) * Math.sin(theta);

      // 低频噪声沿方向角扰动半径：形成团块凹凸
      const n1 = noise(Math.cos(theta) * 2.2 + phase, Math.sin(theta) * 2.2 + phase);
      const n2 = noise(Math.cos(phi) * 2.6 + phase * 1.7, Math.sin(phi) * 2.6 + phase * 1.7);
      const shape = 0.62 + 0.55 * (n1 * 0.6 + n2 * 0.4);
      x *= shape; y *= shape; z *= shape;

      // 触须：把一部分点沿随机方向拉长甩出，制造分叉丝缕
      if (i < tendrilCount) {
        const ang = Math.random() * Math.PI * 2;
        const elev = (Math.random() - 0.5) * Math.PI;
        const len = this.radius * (1.1 + Math.random() * 0.9);
        x += Math.cos(ang) * Math.cos(elev) * len * 0.45;
        y += Math.sin(elev) * len * 0.30;
        z += Math.sin(ang) * Math.cos(elev) * len * 0.45;
      }

      pos[i * 3] = x;
      pos[i * 3 + 1] = y * 0.82;   // 轻微竖向压扁：团而不是正球
      pos[i * 3 + 2] = z;
      seed[i] = Math.random();
      size[i] = 0.55 + Math.random() * 1.3;
    }
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('aSeed', new THREE.BufferAttribute(seed, 1));
    geo.setAttribute('aSize', new THREE.BufferAttribute(size, 1));

    this.material = new THREE.ShaderMaterial({
      uniforms: {
        uTime: { value: 0 },
        uSize: { value: 10.5 },
        uPixelRatio: { value: Math.min(window.devicePixelRatio || 1, 2) },
        uBurst: { value: 0 },
        uHand: { value: [new THREE.Vector3(0, 0, 0), new THREE.Vector3(0, 0, 0)] },
        uHandW: { value: [0, 0] },
        uOpen: { value: [0.5, 0.5] },
        uVel: { value: [new THREE.Vector3(), new THREE.Vector3()] },
        uColorDeep: { value: new THREE.Color(0x4a040c) },
        uColorBright: { value: new THREE.Color(0xd41026) },
        uColorCore: { value: new THREE.Color(0xff8a6a) },
      },
      vertexShader: VERT,
      fragmentShader: FRAG,
      transparent: true,
      depthWrite: false,
      depthTest: true,          // 真 3D 前后遮挡
      blending: THREE.AdditiveBlending,
    });

    this.points = new THREE.Points(geo, this.material);
    this.points.frustumCulled = false;
    this.group.add(this.points);

    // 一盏暗红点光：让粒子之外的舞台有微弱红光呼应
    this.light = new THREE.PointLight(0xff2a2a, 0.7, 6.0, 1.6);
    this.light.position.set(0, 0.1, 0.4);
    this.group.add(this.light);

    this.time = 0;
    this.burst = 0;
    // 手速度平滑值（喂给 uVel）
    this._vel = [new THREE.Vector3(), new THREE.Vector3()];
    this._prevHand = [new THREE.Vector3(), new THREE.Vector3()];
    this._tintTimer = 0;
  }

  /**
   * @param {number} dt
   * @param {Array<{palm:THREE.Vector3, openness:number}>} hands 手数据（位置 + 张开度）
   */
  update(dt, hands = []) {
    this.time += dt;
    const u = this.material.uniforms;
    u.uTime.value = this.time;

    const w = [0, 0];
    const open = [0.5, 0.5];
    for (let i = 0; i < 2; i++) {
      const h = hands[i];
      if (h && h.palm) {
        u.uHand.value[i].copy(h.palm);
        w[i] = 1;
        open[i] = h.openness ?? 0.5;
        // 手速（平滑）：决定团块被甩的程度
        const v = this._vel[i];
        v.copy(h.palm).sub(this._prevHand[i]).multiplyScalar(1 / Math.max(dt, 1e-3));
        v.multiplyScalar(0.12);   // 缩放到合适范围
        v.clampLength(0, 2.2);
        this._prevHand[i].copy(h.palm);
        u.uVel.value[i].lerp(v, 0.25);
      }
    }
    u.uHandW.value = w;
    u.uOpen.value = open;

    // 爆发衰减
    if (this.burst > 0) {
      this.burst = Math.max(0, this.burst - dt * 1.5);
      u.uBurst.value = this.burst;
    }

    this.light.intensity = 0.6 + Math.sin(this.time * 2.0) * 0.12 + (w[0] ? 0.4 : 0) + (w[1] ? 0.4 : 0);

    this._tickTint(dt);
  }

  /** 施法时触发一次粒子爆发 */
  triggerBurst(strength = 1) {
    this.burst = Math.max(this.burst, strength);
  }

  /**
   * 法术联动染色：临时改变粒子色板并随时间回落。
   */
  setTint(hex, strength = 1, seconds = 1) {
    void strength;
    const u = this.material.uniforms;
    u.uColorBright.value.setHex(hex);
    u.uColorCore.value.setHex(hex).lerp(new THREE.Color(0xffffff), 0.35);
    this._tintTimer = seconds;
  }

  _tickTint(dt) {
    if (this._tintTimer > 0) {
      this._tintTimer -= dt;
      if (this._tintTimer <= 0) {
        const u = this.material.uniforms;
        u.uColorBright.value.setHex(0xd41026);
        u.uColorCore.value.setHex(0xff8a6a);
      }
    }
  }

  dispose() {
    this.points.geometry.dispose();
    this.material.dispose();
  }
}

export { hash3 };
