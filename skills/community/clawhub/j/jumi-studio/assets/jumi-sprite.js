/* 焗米動態 Sprite 系統 v1 — 遊戲體驗優先
   真焗米全身去背圖 + 骨骼式變形（切片果凍/squash&stretch彈簧/傾斜/彈跳/爪擊弧/爪印）
   + 打擊感三件套（hitstop凍幀/震屏trauma/粒子/音效同步）。零外部依賴，canvas畫夠好就贏。
   用法：
     <script src="../../assets/jumi-sprite.js"></script>
     var cat = JumiSprite.create({pose:'stand'}); // stand|sit|dance
     cat.draw(ctx, x, yFeet, height, {dt:dt, state:'idle|walk|attack|hurt|celebrate|eat|crouch', flip:dir<0});
     cat.attack(1, 1.6); cat.hurt(); cat.land(1); cat.celebrate(); cat.eat();
     JumiSprite.impact(x, y, 1.6);        // 粒子+震屏+hitstop+音效（canvas座標）
     JumiSprite.drawFX(ctx, dt);          // 每幀畫粒子（在遊戲畫面之上）
     if (JumiSprite.frozen()) skipUpdate; // hitstop 期間凍結邏輯、只畫面
     var off = JumiSprite.shakeOffset();  // ctx.translate(off.x, off.y)
   鐵律：真焗米全身、不穿衣服、兩眼都霧程度不同(一隻整片深藍灰霧、另一隻深色帶小塊灰霧)不修；prefers-reduced-motion 自動降級。 */
(function (global) {
  'use strict';
  if (global.JumiSprite) return;
  var reduced = global.matchMedia && global.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---- 素材：依 script 自身位置推 assets 目錄，任何深度頁面都能用 ---- */
  var base = '../../assets/';
  try {
    var cur = document.currentScript && document.currentScript.src;
    if (cur) base = cur.replace(/jumi-sprite\.js.*$/, '');
  } catch (e) {}
  var POSES = {
    stand: { src: 'jumi-stand-trim.webp' },
    sit:   { src: 'jumi-sit-trim.webp' },
    dance: { src: 'jumi-dance.webp' }
  };
  var imgs = {};
  function img(pose) {
    if (!imgs[pose]) { var i = new Image(); i.src = base + (POSES[pose] || POSES.stand).src; imgs[pose] = i; }
    return imgs[pose];
  }
  Object.keys(POSES).forEach(img);

  /* ---- 音效同步：優先 JumiSFX，否則自帶合成（thump/揮爪/喵 chirp） ---- */
  var AC = null;
  function synth(kind, power) {
    try {
      if (!AC) AC = new (global.AudioContext || global.webkitAudioContext)();
      if (AC.state === 'suspended') AC.resume();
      var t = AC.currentTime, o = AC.createOscillator(), g = AC.createGain();
      o.connect(g); g.connect(AC.destination);
      if (kind === 'swipe') { o.type = 'sawtooth'; o.frequency.setValueAtTime(900, t); o.frequency.exponentialRampToValueAtTime(180, t + .12); g.gain.setValueAtTime(.05, t); }
      else if (kind === 'meow') { if (global.JumiMeow) global.JumiMeow.play('happy'); else { var ms=document.createElement('script'); ms.src=base+'meow.js'; ms.onload=function(){ if(global.JumiMeow) global.JumiMeow.play('happy'); }; document.head.appendChild(ms); } return; }
      else { o.type = 'sine'; o.frequency.setValueAtTime(160 + 60 * power, t); o.frequency.exponentialRampToValueAtTime(45, t + .16); g.gain.setValueAtTime(.22 * Math.min(1.6, power), t); }
      g.gain.exponentialRampToValueAtTime(.001, t + .24);
      o.start(t); o.stop(t + .26);
    } catch (e) {}
  }
  function sfx(kind, power) {
    power = power || 1;
    try {
      if (global.JumiSFX && global.JumiSFX.play) {
        global.JumiSFX.play(kind === 'meow' ? 'meow-happy' : power >= 1.8 ? 'heavy' : 'score');
        return;
      }
    } catch (e) {}
    synth(kind, power);
  }

  /* ---- 全域 FX：hitstop / 震屏 trauma / 粒子（canvas 座標） ---- */
  var freezeUntil = 0, trauma = 0, parts = [], stamps = [];
  var COLORS = ['#ffc93c', '#ff8c1a', '#fff6e9', '#ff8fa3', '#9be7ff'];
  function hitstop(ms) { if (!reduced && ms) freezeUntil = Math.max(freezeUntil, performance.now() + ms); }
  function frozen() { return performance.now() < freezeUntil; }
  function shake(power) { if (!reduced) trauma = Math.min(1, trauma + .28 * (power || 1)); }
  function shakeOffset() {
    if (reduced || trauma <= .01) return { x: 0, y: 0 };
    var s = trauma * trauma * 16;
    return { x: (Math.random() - .5) * 2 * s, y: (Math.random() - .5) * 2 * s };
  }
  function pawStamp(x, y, rot, scale, color) {
    stamps.push({ x: x, y: y, rot: rot || 0, s: scale || 1, t: .55, c: color || '#ffe066' });
  }
  function burst(x, y, power, n) {
    if (reduced) return;
    n = n || Math.round(10 + power * 10);
    for (var i = 0; i < n; i++) {
      var a = Math.random() * Math.PI * 2, sp = (60 + Math.random() * 260) * Math.min(2, power);
      parts.push({ x: x, y: y, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp - 90,
        t: .35 + Math.random() * .4, r: 2.5 + Math.random() * 4.5,
        c: COLORS[i % COLORS.length], star: i % 4 === 0, rot: Math.random() * 6.28 });
    }
    /* 衝擊環 */
    parts.push({ ring: true, x: x, y: y, vx: 0, vy: 0, t: .28, r: 6, vr: 340 * Math.min(2, power), c: '#fff6e9' });
  }
  /* 打擊三件套：粒子+爪印+震屏+hitstop+音效+震動，同一幀觸發才有手感 */
  function impact(x, y, power, opts) {
    opts = opts || {}; power = power || 1;
    burst(x, y, power, opts.n);
    pawStamp(x, y, (Math.random() - .5) * .8, .7 + power * .45);
    shake(power);
    hitstop(opts.hitstop != null ? opts.hitstop : power >= 2 ? 85 : power >= 1.4 ? 55 : 32);
    if (opts.sfx !== null) sfx(opts.sfx || 'hit', power);
    if (opts.vibrate !== false && navigator.vibrate) { try { navigator.vibrate(power >= 2 ? 45 : 18); } catch (e) {} }
  }
  function drawPaw(ctx, s) {
    ctx.save(); ctx.translate(s.x, s.y); ctx.rotate(s.rot); ctx.scale(s.s, s.s);
    ctx.globalAlpha = Math.max(0, Math.min(.9, s.t * 1.8));
    ctx.fillStyle = s.c;
    ctx.beginPath(); ctx.ellipse(0, 6, 13, 10, 0, 0, 6.283); ctx.fill();
    [[-15, -6], [-5, -13], [6, -13], [15, -6]].forEach(function (p) {
      ctx.beginPath(); ctx.ellipse(p[0], p[1], 5, 7, p[0] * .02, 0, 6.283); ctx.fill();
    });
    ctx.restore();
  }
  function drawFX(ctx, dt) {
    dt = Math.min(.05, dt || .016);
    trauma = Math.max(0, trauma - dt * 2.6);
    parts = parts.filter(function (p) { return p.t > 0; });
    parts.forEach(function (p) {
      p.t -= dt;
      if (p.ring) {
        p.r += p.vr * dt;
        ctx.save(); ctx.globalAlpha = Math.max(0, p.t / .28) * .8;
        ctx.strokeStyle = p.c; ctx.lineWidth = 4;
        ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, 6.283); ctx.stroke(); ctx.restore();
        return;
      }
      p.x += p.vx * dt; p.y += p.vy * dt; p.vy += 620 * dt; p.vx *= .96; p.rot += dt * 9;
      ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(p.rot);
      ctx.globalAlpha = Math.max(0, Math.min(1, p.t * 2.6));
      ctx.fillStyle = p.c;
      if (p.star) { ctx.fillRect(-p.r * 1.6, -p.r * .45, p.r * 3.2, p.r * .9); ctx.fillRect(-p.r * .45, -p.r * 1.6, p.r * .9, p.r * 3.2); }
      else { ctx.beginPath(); ctx.arc(0, 0, p.r, 0, 6.283); ctx.fill(); }
      ctx.restore();
    });
    stamps = stamps.filter(function (s) { s.t -= dt; return s.t > 0; });
    stamps.forEach(function (s) { drawPaw(ctx, s); });
    ctx.globalAlpha = 1;
  }

  /* ---- 動態 Sprite 本體：彈簧骨骼式變形 ---- */
  function create(opts) {
    opts = opts || {};
    var pose = opts.pose || 'stand';
    var self = {
      pose: pose, t: Math.random() * 10,
      squash: 0, squashV: 0,        // 壓扁彈簧（正=壓扁）
      lean: 0, leanV: 0,            // 傾斜彈簧（弧度）
      hop: 0, hopV: 0,              // 彈跳位移
      swipeT: 0, swipeDir: 1, swipePow: 1,
      hurtT: 0, celebT: 0, eatT: 0, crouchAmt: 0,
      ready: function () { var i = img(pose); return !!(i.complete && i.naturalWidth); },
      setPose: function (p) { pose = p; self.pose = p; img(p); },
      poke: function (power) { self.squashV += 3.2 * (power || 1); },
      land: function (power) { self.squashV += 4.2 * (power || 1); self.hop = 0; self.hopV = 0; },
      jump: function (power) { self.hopV = -340 * (power || 1); self.squashV -= 2.4; },
      hurt: function () { self.hurtT = .32; self.squashV += 3.6; self.leanV -= 3.2; },
      celebrate: function () { self.celebT = 1.1; self.jump(1); sfx('meow', 1); },
      eat: function () { self.eatT = .55; self.squashV += 2.2; },
      attack: function (dir, power) {
        self.swipeT = .22; self.swipeDir = dir || 1; self.swipePow = power || 1;
        self.leanV += 4.4 * self.swipeDir * Math.min(1.8, self.swipePow);
        self.squashV -= 1.8;
        sfx('swipe', self.swipePow);
      },
      /* x,y = 腳底中心（anchor:'center' 時為中心）；h = 身高 px */
      draw: function (ctx, x, y, h, o) {
        o = o || {};
        var dt = Math.min(.05, o.dt == null ? .016 : o.dt);
        var state = o.state || 'idle';
        self.t += dt;
        var t = self.t;
        /* 彈簧積分（半隱式歐拉，dt 子步防爆） */
        var steps = 2, sdt = dt / steps;
        for (var k = 0; k < steps; k++) {
          self.squashV += (-190 * self.squash - 13 * self.squashV) * sdt;
          self.squash += self.squashV * sdt;
          self.leanV += (-150 * self.lean - 11 * self.leanV) * sdt;
          self.lean += self.leanV * sdt;
          if (self.hop !== 0 || self.hopV !== 0) {
            self.hopV += 1500 * sdt; self.hop += self.hopV * sdt;
            if (self.hop >= 0 && self.hopV > 0) { self.hop = 0; self.hopV = 0; self.squashV += 3.4; }
          }
        }
        self.swipeT = Math.max(0, self.swipeT - dt);
        self.hurtT = Math.max(0, self.hurtT - dt);
        self.celebT = Math.max(0, self.celebT - dt);
        self.eatT = Math.max(0, self.eatT - dt);
        var crouchTarget = state === 'crouch' ? 1 : 0;
        self.crouchAmt += (crouchTarget - self.crouchAmt) * Math.min(1, dt * 14);

        /* 狀態程序動畫參數 */
        var breathe = Math.sin(t * 2.6) * .012;
        var bob = 0, sway = Math.sin(t * 1.7) * .02, jelly = .6;
        if (state === 'walk') { bob = Math.abs(Math.sin(t * 11)) * h * .045; sway = Math.sin(t * 11) * .07; jelly = 1.5; }
        else if (state === 'celebrate' || self.celebT > 0) { bob = Math.abs(Math.sin(t * 9)) * h * .09; sway = Math.sin(t * 9) * .16; jelly = 2.2; }
        else if (state === 'eat' || self.eatT > 0) { bob = Math.abs(Math.sin(t * 13)) * h * .03; sway = Math.sin(t * 13) * .05; jelly = 1.8; }
        else if (state === 'hurt' || self.hurtT > 0) { sway = -.14; jelly = 2.6; }
        else if (state === 'attack') { sway = .12; jelly = 1.6; }
        if (reduced) { bob = 0; sway = 0; jelly = 0; breathe = 0; }

        var sq = Math.max(-.34, Math.min(.42, self.squash * .16)) + self.crouchAmt * .2;
        var scaleY = (1 - sq + breathe) * (state === 'attack' ? 1.04 : 1);
        var scaleX = 1 + sq * .85 - breathe * .6;
        var im = img(pose);
        var ready = im.complete && im.naturalWidth;
        var crop = o.crop; // [sx,sy,sw,sh] 可選
        var iw = crop ? crop[2] : (ready ? im.naturalWidth : 334);
        var ih = crop ? crop[3] : (ready ? im.naturalHeight : 462);
        var w = h * iw / ih;
        var flip = o.flip ? -1 : 1;
        var anchorY = o.anchor === 'center' ? 0 : -h; // 腳底錨點：往上畫
        var yy = y + self.hop * (h / 220) - bob;
        if (o.anchor === 'center') yy = y + self.hop * (h / 220) - bob;

        /* 接觸陰影（跳起變小變淡） */
        if (o.shadow !== false && o.anchor !== 'center') {
          var shScale = Math.max(.45, 1 + self.hop / 260 - bob / (h * 2));
          ctx.save();
          ctx.fillStyle = 'rgba(0,0,0,.32)';
          ctx.beginPath(); ctx.ellipse(x, y + 4, w * .42 * shScale, h * .045 * shScale, 0, 0, 6.283); ctx.fill();
          ctx.restore();
        }

        ctx.save();
        ctx.translate(x, yy);
        ctx.rotate((sway + self.lean * .35) * flip);
        ctx.scale(flip * scaleX, scaleY);
        if (o.alpha != null) ctx.globalAlpha = o.alpha;
        if (self.hurtT > 0 && Math.floor(t * 24) % 2 === 0) ctx.globalAlpha = (o.alpha == null ? 1 : o.alpha) * .55;
        if (ready) {
          /* 切片果凍變形：頭部擺幅大、腳底固定，像骨骼蒙皮的便宜版 */
          var slices = reduced ? 1 : 10;
          var srcY = crop ? crop[1] : 0, srcH = ih, srcX = crop ? crop[0] : 0;
          for (var i = 0; i < slices; i++) {
            var r0 = i / slices, r1 = (i + 1) / slices;      // 0=頂 1=底
            var headness = 1 - r0;                            // 越靠頭越大
            var off = Math.sin(t * 7 + r0 * 4.2) * jelly * headness * headness * (h / 220) * 2.2;
            var leanOff = self.lean * headness * h * .22;
            var dy = anchorY + r0 * h, dh = h / slices + 1.2; // +1.2 防切片縫
            ctx.drawImage(im, srcX, srcY + r0 * srcH, iw, srcH / slices + 2,
              -w / 2 + off + leanOff, dy, w, dh);
          }
        } else {
          /* 素材未載入：高品質 canvas 佔位（圓潤橘白貓剪影，不閃爍） */
          ctx.fillStyle = '#f39c3c';
          ctx.beginPath(); ctx.ellipse(0, anchorY + h * .62, w * .42, h * .38, 0, 0, 6.283); ctx.fill();
          ctx.beginPath(); ctx.arc(0, anchorY + h * .24, w * .4, 0, 6.283); ctx.fill();
          ctx.fillStyle = '#fff6e9';
          ctx.beginPath(); ctx.ellipse(0, anchorY + h * .7, w * .26, h * .26, 0, 0, 6.283); ctx.fill();
        }
        ctx.restore();

        /* 爪擊弧 + 爪印（在身體前方，跟著 flip） */
        if (self.swipeT > 0) {
          var p = 1 - self.swipeT / .22; // 0→1
          var cx = x + flip * w * .52, cy = yy + anchorY + h * .38;
          ctx.save();
          ctx.translate(cx, cy); ctx.scale(flip, 1);
          ctx.globalAlpha = Math.sin(p * Math.PI) * .95;
          ctx.strokeStyle = '#ffe066'; ctx.lineCap = 'round';
          for (var j = -1; j <= 1; j++) {
            ctx.lineWidth = 5.5 - Math.abs(j) * 1.4;
            ctx.beginPath();
            ctx.arc(0, j * h * .07, h * (.2 + p * .17), -1.15 + p * 1.5, -.35 + p * 1.5);
            ctx.stroke();
          }
          ctx.restore();
          if (p > .45 && p < .62) pawStamp(cx + flip * h * .3, cy, flip * .4, .55 + self.swipePow * .3);
        }
        return { w: w, h: h, x: x, y: yy };
      }
    };
    return self;
  }

  global.JumiSprite = {
    create: create, impact: impact, burst: burst, pawStamp: pawStamp,
    hitstop: hitstop, frozen: frozen, shake: shake, shakeOffset: shakeOffset,
    drawFX: drawFX, sfx: sfx, reduced: reduced,
    stats: function () { return { particles: parts.length, stamps: stamps.length, trauma: +trauma.toFixed(3), frozen: frozen() }; }
  };
})(window);
