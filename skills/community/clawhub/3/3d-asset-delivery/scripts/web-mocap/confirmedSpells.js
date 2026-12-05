import * as THREE from 'three';

/**
 * 确认版四法术效果（批次 E）。
 *
 * 依据用户确认的哈利波特风格概念图重做，替代 spells.js 里的初版效果。
 * 关键变化——每个法术都「借用」红色以太粒子场（批次 B 的 AetherField）：
 *   - 呼唤神卫：银白丝缕守护神，把周围以太粒子洗成银白并汇入鹿形轮廓
 *   - 发射爆破：绯红爆裂，冲击波环 + 碎片 + 与以太粒子的 burst 联动
 *   - 屏幕内变天：室内雷暴，云层 + 分叉闪电 + 雨/雪，冷调压暗整屏
 *   - 发射火焰：粒子火舌喷流，白热内核 → 橙红 → 绯红 → 暗烟
 *
 * 以太联动通过回调注入（构造后调用 setAether），避免硬依赖。
 */

/** 径向辉光贴图 */
function glowTex(inner = 'rgba(255,255,255,1)') {
  const size = 128;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const ctx = canvas.getContext('2d');
  const g = ctx.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  g.addColorStop(0, inner);
  g.addColorStop(0.3, 'rgba(255,255,255,0.5)');
  g.addColorStop(0.7, 'rgba(255,255,255,0.08)');
  g.addColorStop(1, 'rgba(255,255,255,0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, size, size);
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

/* ================================================================== */
/* 基类                                                                */
/* ================================================================== */
export class ConfirmedSpell {
  constructor(id, duration) {
    this.id = id;
    this.duration = duration;
    this.t = 0;
    this.active = false;
    this.group = new THREE.Group();
    this.group.visible = false;
    this.aether = null;   // 注入的以太粒子场
  }

  trigger(origin, dir) {
    this.active = true;
    this.t = 0;
    this.origin = origin.clone();
    this.group.visible = true;
  }

  update() {}

  finish() {
    this.active = false;
    this.group.visible = false;
  }

  /** 生命周期包络：淡入 → 保持 → 淡出 */
  env(life) {
    if (life < 0.1) return life / 0.1;
    if (life > 0.7) return Math.max(0, (1 - life) / 0.3);
    return 1;
  }

  dispose() {
    this.group.traverse((o) => {
      if (o.geometry) o.geometry.dispose();
      if (o.material) {
        for (const m of Array.isArray(o.material) ? o.material : [o.material]) {
          if (m.map) m.map.dispose();
          m.dispose();
        }
      }
    });
  }
}

/* ================================================================== */
/* 1. 呼唤神卫：银白丝缕守护神                                            */
/* ================================================================== */
export class PatronusSummon extends ConfirmedSpell {
  constructor() {
    super('summon', 5.5);

    /* —— 鹿形守护神：用点阵勾出轮廓（银白丝缕感）—— */
    // 鹿的轮廓关键点（相对单位，将按 scale 映射）：头颈 + 身体 + 四腿 + 鹿角
    const STAG = [
      // 头
      [0.00, 0.72], [0.10, 0.74], [0.18, 0.70], [0.24, 0.64],
      // 颈
      [0.16, 0.62], [0.10, 0.55], [0.05, 0.47],
      // 背线
      [-0.02, 0.44], [-0.14, 0.42], [-0.26, 0.40], [-0.36, 0.37],
      // 腹线
      [-0.34, 0.26], [-0.20, 0.25], [-0.05, 0.26], [0.06, 0.27],
      // 前腿
      [0.04, 0.18], [0.02, 0.10], [0.00, 0.02], [-0.06, 0.10], [-0.08, 0.18],
      // 后腿
      [-0.26, 0.20], [-0.30, 0.10], [-0.34, 0.02], [-0.40, 0.10], [-0.42, 0.20],
      // 尾
      [-0.40, 0.34], [-0.44, 0.38],
      // 鹿角（主干 + 分叉）
      [0.20, 0.78], [0.26, 0.86], [0.32, 0.94], [0.30, 0.86], [0.38, 0.92],
    ];
    this.stagPts = STAG;
    this.stagScale = 0.62;

    // 每个轮廓点撒一簇丝缕粒子
    const perPoint = 130;
    this.count = STAG.length * perPoint;
    const pos = new Float32Array(this.count * 3);
    const seed = new Float32Array(this.count);
    for (let i = 0; i < this.count; i++) {
      const p = STAG[Math.floor(i / perPoint)];
      const j = i % perPoint;
      const jr = (j / perPoint) ** 0.6;   // 内密外疏
      pos[i * 3] = (p[0] + (Math.random() - 0.5) * 0.16 * jr) * this.stagScale;
      pos[i * 3 + 1] = (p[1] + (Math.random() - 0.5) * 0.16 * jr) * this.stagScale;
      pos[i * 3 + 2] = (Math.random() - 0.5) * 0.10 * jr;
      seed[i] = Math.random();
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('aSeed', new THREE.BufferAttribute(seed, 1));
    this.stagMat = new THREE.ShaderMaterial({
      uniforms: {
        uTime: { value: 0 },
        uForm: { value: 0 },      // 0 = 散雾, 1 = 凝形
        uSize: { value: 10 },
        uPixelRatio: { value: Math.min(window.devicePixelRatio || 1, 2) },
        uDeep: { value: new THREE.Color(0x9db8d8) },
        uBright: { value: new THREE.Color(0xf4faff) },
      },
      vertexShader: /* glsl */`
        attribute float aSeed;
        uniform float uTime, uForm, uSize, uPixelRatio;
        uniform vec3 uDeep, uBright;
        varying float vHeat;
        void main() {
          vec3 p = position;
          // 散雾态：绕中心大范围漫游；凝形后：回到轮廓
          vec3 wander = p + vec3(
            sin(uTime * 0.7 + aSeed * 40.0) * 0.9,
            cos(uTime * 0.5 + aSeed * 30.0) * 0.7,
            sin(uTime * 0.6 + aSeed * 20.0) * 0.4
          );
          p = mix(wander, p, uForm);
          // 丝缕抖动：凝形后仍有轻微呼吸
          p += vec3(
            sin(uTime * 2.2 + aSeed * 80.0),
            cos(uTime * 1.8 + aSeed * 60.0),
            0.0
          ) * 0.012 * uForm;
          vHeat = uForm;
          vec4 mv = modelViewMatrix * vec4(p, 1.0);
          gl_Position = projectionMatrix * mv;
          gl_PointSize = uSize * uPixelRatio * (0.5 + 0.5 * aSeed) * clamp(2.2 / -mv.z, 0.3, 1.2);
        }
      `,
      fragmentShader: /* glsl */`
        precision highp float;
        uniform vec3 uDeep, uBright;
        varying float vHeat;
        void main() {
          vec2 uv = gl_PointCoord - 0.5;
          float d = length(uv);
          if (d > 0.5) discard;
          float a = smoothstep(0.5, 0.1, d) * (0.25 + 0.6 * vHeat);
          vec3 c = mix(uDeep, uBright, vHeat * 0.7 + smoothstep(0.25, 0.0, d) * 0.3);
          gl_FragColor = vec4(c, a);
        }
      `,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
    this.stag = new THREE.Points(geo, this.stagMat);
    this.group.add(this.stag);

    // 体积辉光底
    this.aura = new THREE.Sprite(new THREE.SpriteMaterial({
      map: glowTex('rgba(210,235,255,1)'),
      color: 0xcfe8ff,
      transparent: true,
      opacity: 0.4,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    }));
    this.aura.scale.set(1.4, 1.6, 1);
    this.aura.position.y = 0.35;
    this.group.add(this.aura);

    this.light = new THREE.PointLight(0xcfe8ff, 0, 4.5, 1.8);
    this.light.position.y = 0.4;
    this.group.add(this.light);
  }

  trigger(origin, dir) {
    super.trigger(origin, dir);
    this.group.position.copy(origin);
    this.group.position.y = Math.max(0.1, origin.y - 0.1);
    // 以太联动：银白法术短暂压制红色
    this.aether?.setTint(0x9fc8e8, 0.65, 2.2);
  }

  update(dt) {
    if (!this.active) return;
    this.t += dt;
    const life = this.t / this.duration;
    const u = this.stagMat.uniforms;
    u.uTime.value = this.t;
    // 0~1.4s 从雾聚形，4s 后开始散
    if (this.t < 1.4) u.uForm.value = this.t / 1.4;
    else if (this.t > 4.2) u.uForm.value = Math.max(0, 1 - (this.t - 4.2) / 1.3);
    else u.uForm.value = 1;

    this.aura.material.opacity = 0.30 * u.uForm.value * this.env(life);
    this.light.intensity = 3.0 * u.uForm.value * this.env(life);
    this.group.position.y += dt * 0.05;   // 缓慢升腾
    if (life >= 1) this.finish();
  }
}

/* ================================================================== */
/* 2. 发射爆破：绯红爆裂                                                 */
/* ================================================================== */
export class BlastDetonation extends ConfirmedSpell {
  constructor() {
    super('blast', 2.2);

    // 冲击波环（双层）
    this.rings = [];
    for (let k = 0; k < 2; k++) {
      const mat = new THREE.MeshBasicMaterial({
        color: k === 0 ? 0xffd9a0 : 0xff5522,
        transparent: true, opacity: 0,
        blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide,
      });
      const ring = new THREE.Mesh(new THREE.TorusGeometry(0.34 + k * 0.1, 0.035 - k * 0.008, 10, 64), mat);
      this.group.add(ring);
      this.rings.push(ring);
    }

    // 白热火球
    this.coreMat = new THREE.MeshBasicMaterial({
      color: 0xfff3d8, transparent: true, opacity: 0,
      blending: THREE.AdditiveBlending, depthWrite: false,
    });
    this.core = new THREE.Mesh(new THREE.IcosahedronGeometry(0.30, 2), this.coreMat);
    this.group.add(this.core);

    // 碎片火星
    this.nShards = 220;
    const sGeo = new THREE.BufferGeometry();
    this.shardPos = new Float32Array(this.nShards * 3);
    this.shardVel = Array.from({ length: this.nShards }, () => new THREE.Vector3());
    sGeo.setAttribute('position', new THREE.BufferAttribute(this.shardPos, 3));
    this.shardMat = new THREE.PointsMaterial({
      size: 0.09, map: glowTex('rgba(255,190,120,1)'), color: 0xffa050,
      transparent: true, opacity: 0, blending: THREE.AdditiveBlending,
      depthWrite: false, sizeAttenuation: true,
    });
    this.shards = new THREE.Points(sGeo, this.shardMat);
    this.group.add(this.shards);

    this.light = new THREE.PointLight(0xff8040, 0, 6.5, 1.6);
    this.group.add(this.light);
  }

  trigger(origin, dir) {
    super.trigger(origin, dir);
    this.group.position.copy(origin);
    const d = dir?.clone().normalize() ?? new THREE.Vector3(0, 0.1, 1);
    for (let i = 0; i < this.nShards; i++) {
      const v = new THREE.Vector3(
        Math.random() - 0.5, Math.random() - 0.5, Math.random() - 0.5
      ).normalize().multiplyScalar(2.2 + Math.random() * 3.8);
      v.addScaledVector(d, 2.2);
      this.shardVel[i].copy(v);
    }
    // 以太联动：向外爆发
    this.aether?.triggerBurst(1.4);
    this.aether?.setTint(0xff5533, 0.5, 1.2);
  }

  update(dt) {
    if (!this.active) return;
    this.t += dt;
    const life = this.t / this.duration;

    const expand = Math.min(1, this.t / 0.5);
    this.rings[0].scale.setScalar(0.3 + expand * 4.6);
    this.rings[1].scale.setScalar(0.3 + expand * 3.2);
    this.rings[0].material.opacity = Math.max(0, 0.95 * (1 - expand));
    this.rings[1].material.opacity = Math.max(0, 0.7 * (1 - expand * 0.9));

    const cLife = Math.min(1, this.t / 0.35);
    this.core.scale.setScalar(0.4 + cLife * 2.1);
    this.coreMat.opacity = Math.max(0, 0.95 * (1 - cLife));

    const p = this.shards.geometry.attributes.position;
    for (let i = 0; i < this.nShards; i++) {
      const v = this.shardVel[i];
      v.y -= 4.2 * dt;
      v.multiplyScalar(1 - 1.3 * dt);
      p.setXYZ(i, p.getX(i) + v.x * dt, p.getY(i) + v.y * dt, p.getZ(i) + v.z * dt);
    }
    p.needsUpdate = true;
    this.shardMat.opacity = Math.max(0, 0.9 * (1 - life * 1.1));

    this.light.intensity = Math.max(0, 7 * (1 - cLife));

    if (life >= 1) this.finish();
  }
}

/* ================================================================== */
/* 3. 屏幕内变天：室内雷暴                                                */
/* ================================================================== */
export class WeatherStorm extends ConfirmedSpell {
  constructor() {
    super('weather', 7.0);
    this.mode = 'rain';

    /* —— 云层：多层噪声面片 —— */
    this.clouds = [];
    for (let k = 0; k < 3; k++) {
      const geo = new THREE.PlaneGeometry(9, 4.5, 24, 12);
      const mat = new THREE.MeshBasicMaterial({
        color: 0x2a3140, transparent: true, opacity: 0.5 - k * 0.12,
        depthWrite: false, side: THREE.DoubleSide,
      });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.set(0, 2.6 - k * 0.35, -1.2 + k * 0.5);
      mesh.rotation.x = -0.25;
      this.group.add(mesh);
      this.clouds.push(mesh);
    }

    /* —— 雨 —— */
    this.nRain = 1100;
    const rGeo = new THREE.BufferGeometry();
    this.rainPos = new Float32Array(this.nRain * 6);
    this.rainData = Array.from({ length: this.nRain }, () => ({
      x: (Math.random() - 0.5) * 12, y: Math.random() * 7, z: (Math.random() - 0.5) * 8 - 1,
      v: 8 + Math.random() * 6, len: 0.3 + Math.random() * 0.5,
    }));
    rGeo.setAttribute('position', new THREE.BufferAttribute(this.rainPos, 3));
    this.rainMat = new THREE.LineBasicMaterial({
      color: 0xa9cfff, transparent: true, opacity: 0,
      blending: THREE.AdditiveBlending, depthWrite: false,
    });
    this.rain = new THREE.LineSegments(rGeo, this.rainMat);
    this.group.add(this.rain);

    /* —— 雪 —— */
    this.nSnow = 800;
    const sGeo = new THREE.BufferGeometry();
    this.snowPos = new Float32Array(this.nSnow * 3);
    this.snowData = Array.from({ length: this.nSnow }, () => ({
      x: (Math.random() - 0.5) * 12, y: Math.random() * 7, z: (Math.random() - 0.5) * 8 - 1,
      v: 0.8 + Math.random() * 1.2, ph: Math.random() * 6.28, sw: 0.3 + Math.random() * 0.7,
    }));
    sGeo.setAttribute('position', new THREE.BufferAttribute(this.snowPos, 3));
    this.snowMat = new THREE.PointsMaterial({
      size: 0.075, map: glowTex('rgba(240,248,255,1)'), color: 0xe8f2ff,
      transparent: true, opacity: 0, blending: THREE.AdditiveBlending,
      depthWrite: false, sizeAttenuation: true,
    });
    this.snow = new THREE.Points(sGeo, this.snowMat);
    this.group.add(this.snow);

    /* —— 闪电：分叉折线 —— */
    this.boltMat = new THREE.LineBasicMaterial({
      color: 0xeaf4ff, transparent: true, opacity: 0,
      blending: THREE.AdditiveBlending, depthWrite: false,
    });
    this.bolt = new THREE.Line(new THREE.BufferGeometry(), this.boltMat);
    this.group.add(this.bolt);

    // 全屏冷调闪光
    this.flashMat = new THREE.MeshBasicMaterial({
      color: 0xbcd4f0, transparent: true, opacity: 0,
      blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide,
    });
    this.flash = new THREE.Mesh(new THREE.PlaneGeometry(30, 16), this.flashMat);
    this.flash.position.set(0, 2.5, -2.5);
    this.group.add(this.flash);

    this.strikeTimer = 0.8;
    this._time = 0;
  }

  trigger(origin, dir) {
    super.trigger(origin, dir);
    this.mode = ['rain', 'snow', 'lightning'][Math.floor(Math.random() * 3)];
    this.rain.visible = this.mode === 'rain';
    this.snow.visible = this.mode === 'snow';
    this.rainMat.opacity = 0;
    this.snowMat.opacity = 0;
    // 以太联动：冷调
    this.aether?.setTint(0x6a8fbf, 0.9, 3.5);
  }

  update(dt) {
    if (!this.active) return;
    this.t += dt;
    this._time += dt;
    const life = this.t / this.duration;
    const env = this.env(life);

    // 云层翻涌
    for (let k = 0; k < this.clouds.length; k++) {
      const c = this.clouds[k];
      const p = c.geometry.attributes.position;
      for (let i = 0; i < p.count; i++) {
        const x = p.getX(i), y = p.getY(i);
        const w = Math.sin(x * 0.8 + this._time * (0.6 + k * 0.25)) *
                  Math.cos(y * 1.1 + this._time * 0.4) * 0.18;
        p.setZ(i, w);
      }
      p.needsUpdate = true;
      c.material.opacity = (0.5 - k * 0.12) * env;
    }

    if (this.mode === 'rain') {
      const p = this.rain.geometry.attributes.position;
      for (let i = 0; i < this.nRain; i++) {
        const d = this.rainData[i];
        d.y -= d.v * dt;
        if (d.y < -1.5) { d.y = 7; d.x = (Math.random() - 0.5) * 12; }
        p.setXYZ(i * 2, d.x, d.y, d.z);
        p.setXYZ(i * 2 + 1, d.x, d.y + d.len, d.z);
      }
      p.needsUpdate = true;
      this.rainMat.opacity = 0.5 * env;
    } else if (this.mode === 'snow') {
      const p = this.snow.geometry.attributes.position;
      for (let i = 0; i < this.nSnow; i++) {
        const d = this.snowData[i];
        d.y -= d.v * dt;
        d.ph += dt * 1.5;
        if (d.y < -1.5) { d.y = 7; d.x = (Math.random() - 0.5) * 12; }
        p.setXYZ(i, d.x + Math.sin(d.ph) * d.sw, d.y, d.z);
      }
      p.needsUpdate = true;
      this.snowMat.opacity = 0.85 * env;
    } else {
      this.strikeTimer -= dt;
      if (this.strikeTimer <= 0) {
        this.strikeTimer = 0.6 + Math.random() * 1.4;
        this._makeBolt();
        this.flashMat.opacity = 0.6;
      }
      this.flashMat.opacity = Math.max(0, this.flashMat.opacity - dt * 3.0);
      this.boltMat.opacity = Math.max(0, this.boltMat.opacity - dt * 4.2);
    }

    if (life >= 1) this.finish();
  }

  /** 分叉闪电折线 */
  _makeBolt() {
    const main = [];
    let x = (Math.random() - 0.5) * 5;
    let y = 6.5;
    const segs = 18;
    for (let i = 0; i <= segs; i++) {
      main.push(new THREE.Vector3(x, y, -2));
      x += (Math.random() - 0.5) * 1.1;
      y -= 6.5 / segs;
    }
    const branches = [];
    for (let b = 0; b < 3; b++) {
      const idx = Math.floor(4 + Math.random() * (segs - 8));
      const p = main[idx];
      let bx = p.x, by = p.y;
      const dir = Math.random() < 0.5 ? -1 : 1;
      for (let i = 0; i < 5; i++) {
        const nx = bx + dir * (0.3 + Math.random() * 0.4);
        const ny = by - (0.35 + Math.random() * 0.3);
        branches.push(new THREE.Vector3(bx, by, -2), new THREE.Vector3(nx, ny, -2));
        bx = nx; by = ny;
      }
    }
    const pts = [...main, ...branches];
    this.bolt.geometry.dispose();
    this.bolt.geometry = new THREE.BufferGeometry().setFromPoints(pts);
    this.boltMat.opacity = 1;
  }
}

/* ================================================================== */
/* 4. 发射火焰：粒子火舌喷流                                              */
/* ================================================================== */
export class FireJet extends ConfirmedSpell {
  constructor() {
    super('fire', 3.6);

    this.n = 900;
    const geo = new THREE.BufferGeometry();
    this.pos = new Float32Array(this.n * 3);
    this.lifeArr = new Float32Array(this.n);
    this.vel = Array.from({ length: this.n }, () => new THREE.Vector3());
    for (let i = 0; i < this.n; i++) this.lifeArr[i] = Math.random();
    geo.setAttribute('position', new THREE.BufferAttribute(this.pos, 3));
    this.mat = new THREE.PointsMaterial({
      size: 0.14, map: glowTex('rgba(255,170,70,1)'), color: 0xff8a3c,
      transparent: true, opacity: 0.95, blending: THREE.AdditiveBlending,
      depthWrite: false, sizeAttenuation: true,
    });
    this.points = new THREE.Points(geo, this.mat);
    this.group.add(this.points);

    // 内焰锥
    this.coneMat = new THREE.MeshBasicMaterial({
      color: 0xffb055, transparent: true, opacity: 0,
      blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide,
    });
    this.cone = new THREE.Mesh(new THREE.ConeGeometry(0.22, 1.6, 20, 1, true), this.coneMat);
    this.group.add(this.cone);

    this.light = new THREE.PointLight(0xff7a30, 0, 6, 1.6);
    this.group.add(this.light);
  }

  trigger(origin, dir) {
    super.trigger(origin, dir);
    this.group.position.copy(origin);
    this.dir = dir?.clone().normalize() ?? new THREE.Vector3(0, 0.15, 1);
    // 火舌沿施法方向
    this.quat = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), this.dir);
    this.cone.quaternion.copy(this.quat);
    this.cone.position.copy(this.dir.clone().multiplyScalar(0.8));
    // 以太联动：燃成火色
    this.aether?.setTint(0xff6a30, 0.55, 1.6);
  }

  update(dt) {
    if (!this.active) return;
    this.t += dt;
    const life = this.t / this.duration;
    const env = this.env(life);

    const p = this.points.geometry.attributes.position;
    for (let i = 0; i < this.n; i++) {
      let l = this.lifeArr[i] - dt * 0.6;
      if (l <= 0) {
        l += 1;
        // 重生在喷口
        this.pos[i * 3] = (Math.random() - 0.5) * 0.18;
        this.pos[i * 3 + 1] = (Math.random() - 0.5) * 0.18;
        this.pos[i * 3 + 2] = (Math.random() - 0.5) * 0.18;
        this.vel[i].set(
          (Math.random() - 0.5) * 0.8,
          1.6 + Math.random() * 2.4,
          (Math.random() - 0.5) * 0.8
        );
      }
      this.lifeArr[i] = l;
      const v = this.vel[i];
      // 湍流扰动
      v.x += (Math.random() - 0.5) * 2.0 * dt;
      v.z += (Math.random() - 0.5) * 2.0 * dt;
      v.y += 0.9 * dt;
      v.multiplyScalar(1 - 0.5 * dt);
      p.setXYZ(i,
        p.getX(i) + v.x * dt,
        p.getY(i) + v.y * dt,
        p.getZ(i) + v.z * dt);
    }
    p.needsUpdate = true;

    this.mat.opacity = 0.95 * env;
    this.coneMat.opacity = 0.30 * env;
    this.cone.scale.set(1 + Math.sin(this.t * 10) * 0.08, 1 + Math.sin(this.t * 7) * 0.1, 1 + Math.cos(this.t * 8) * 0.08);
    this.light.intensity = 4.2 * env * (0.7 + Math.random() * 0.5);

    if (life >= 1) this.finish();
  }
}

/* ================================================================== */
/* 管理器                                                               */
/* ================================================================== */
export class ConfirmedSpellStage {
  constructor(scene) {
    this.effects = {
      summon: new PatronusSummon(),
      blast: new BlastDetonation(),
      weather: new WeatherStorm(),
      fire: new FireJet(),
    };
    this.root = new THREE.Group();
    this.root.name = 'confirmed-spell-stage';
    scene.add(this.root);
    for (const e of Object.values(this.effects)) this.root.add(e.group);
    this.current = null;
  }

  /** 注入以太粒子场（联动用） */
  setAether(aether) {
    for (const e of Object.values(this.effects)) e.aether = aether;
  }

  cast(id, origin, dir) {
    const e = this.effects[id];
    if (!e) return false;
    if (this.current && this.current !== e) this.current.finish();
    e.trigger(origin, dir);
    e.active = true;
    e.t = 0;
    this.current = e;
    return true;
  }

  update(dt) {
    for (const e of Object.values(this.effects)) {
      if (e.active) e.update(dt);
    }
  }

  dispose() {
    for (const e of Object.values(this.effects)) e.dispose();
  }
}
