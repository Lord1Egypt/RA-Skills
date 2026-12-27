var cv = document.getElementById('gl');
  var renderer = null, scenes = {}, active = null, glOK = false;
  var RATIO = (window.deck && window.deck.ratio) || 16/9;
  function glStage(){ var w = Math.min(innerWidth, innerHeight * RATIO); return { w:w, h:w/RATIO }; }
  var mx = 0, my = 0, smx = 0, smy = 0;

  document.addEventListener('mousemove', function(e){
    var st = (window.deck && window.deck.stage) || {x:0,y:0,w:innerWidth,h:innerHeight};
    mx = Math.max(-1, Math.min(1, (e.clientX - (st.x + st.w/2)) / (st.w/2)));
    my = Math.max(-1, Math.min(1, (e.clientY - (st.y + st.h/2)) / (st.h/2)));
  });

  function makeDot(){
    var c = document.createElement('canvas');
    c.width = c.height = 64;
    var g = c.getContext('2d');
    var grd = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    grd.addColorStop(0, 'rgba(255,255,255,1)');
    grd.addColorStop(.42, 'rgba(255,255,255,.96)');
    grd.addColorStop(.72, 'rgba(255,255,255,.30)');
    grd.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = grd;
    g.fillRect(0, 0, 64, 64);
    var t = new THREE.CanvasTexture(c);
    t.needsUpdate = true;
    return t;
  }

  /* ---- 场景 A：封面 星云 ---- */
  function makeCover(){
    var scene = new THREE.Scene();
    var cam = new THREE.PerspectiveCamera(50, RATIO, 0.1, 600);
    cam.position.set(0, 0, 46);

    var dot = makeDot();
    var N = 1500;
    var pos = new Float32Array(N * 3);
    var col = new Float32Array(N * 3);
    var pal = ['#2F6BF6', '#0EA0DA', '#6A4DF0', '#0E9E77'].map(function(h){ return new THREE.Color(h); });

    for (var i = 0; i < N; i++){
      var r = 9 + Math.pow(Math.random(), .62) * 25;
      var th = Math.random() * Math.PI * 2;
      var ph = Math.acos(2 * Math.random() - 1);
      pos[i*3]     = r * Math.sin(ph) * Math.cos(th) * 1.35;
      pos[i*3 + 1] = r * Math.cos(ph) * 0.62;
      pos[i*3 + 2] = r * Math.sin(ph) * Math.sin(th) * 1.05;
      var c = pal[(Math.random() * pal.length) | 0];
      col[i*3] = c.r; col[i*3+1] = c.g; col[i*3+2] = c.b;
    }

    var geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
    var mat = new THREE.PointsMaterial({
      size: .33, map: dot, vertexColors: true, transparent: true,
      opacity: .54, depthWrite: false, sizeAttenuation: true
    });
    var pts = new THREE.Points(geo, mat);

    var grp = new THREE.Group();
    grp.add(pts);

    // 连线
    var lp = [];
    var idx = [];
    for (var a = 0; a < N; a += Math.floor(N / 86)) idx.push(a);
    for (var p = 0; p < idx.length; p++){
      for (var q = p + 1; q < idx.length; q++){
        var ii = idx[p], jj = idx[q];
        var dx = pos[ii*3] - pos[jj*3];
        var dy = pos[ii*3+1] - pos[jj*3+1];
        var dz = pos[ii*3+2] - pos[jj*3+2];
        if (dx*dx + dy*dy + dz*dz < 150){
          lp.push(pos[ii*3], pos[ii*3+1], pos[ii*3+2], pos[jj*3], pos[jj*3+1], pos[jj*3+2]);
        }
      }
    }
    if (lp.length){
      var lg = new THREE.BufferGeometry();
      lg.setAttribute('position', new THREE.Float32BufferAttribute(lp, 3));
      grp.add(new THREE.LineSegments(lg, new THREE.LineBasicMaterial({
        color: 0x7FA8F5, transparent: true, opacity: .38
      })));
    }

    // 大光斑
    var GN = 46;
    var gp = new Float32Array(GN * 3);
    for (var k = 0; k < GN; k++){
      var rr = 14 + Math.random() * 22;
      var a1 = Math.random() * Math.PI * 2;
      var a2 = Math.acos(2 * Math.random() - 1);
      gp[k*3]     = rr * Math.sin(a2) * Math.cos(a1) * 1.3;
      gp[k*3 + 1] = rr * Math.cos(a2) * .6;
      gp[k*3 + 2] = rr * Math.sin(a2) * Math.sin(a1);
    }
    var gg = new THREE.BufferGeometry();
    gg.setAttribute('position', new THREE.BufferAttribute(gp, 3));
    grp.add(new THREE.Points(gg, new THREE.PointsMaterial({
      size: 3.4, map: dot, color: 0xA9C8FF, transparent: true,
      opacity: .17, depthWrite: false, sizeAttenuation: true
    })));

    scene.add(grp);

    var acc = 0;
    return {
      scene: scene, camera: cam,
      update: function(dt){
        acc += dt;
        grp.position.x=19;grp.scale.setScalar(.64);grp.rotation.y = acc * 0.045;
        grp.rotation.x = Math.sin(acc * 0.18) * 0.06;
        cam.position.x = smx * 3.6;
        cam.position.y = -smy * 2.2;
        cam.position.z = 46;
        cam.lookAt(0, 0, 0);
      }
    };
  }

  /* ---- 场景 C：未来页 点阵波浪 ---- */
  function makeWave(){
    var scene = new THREE.Scene();
    scene.fog = new THREE.Fog(0xF4F8FE, 46, 112);

    var cam = new THREE.PerspectiveCamera(46, RATIO, 0.1, 320);
    cam.position.set(0, 15, 27);
    cam.lookAt(0, 0, -3);

    var cols = 70, rows = 42, gap = 1.16;
    var N = cols * rows;
    var pos = new Float32Array(N * 3);
    var col = new Float32Array(N * 3);
    var cA = new THREE.Color('#2E6BF6');
    var cB = new THREE.Color('#22B8D8');
    var cC = new THREE.Color('#0EA57F');
    var tmp = new THREE.Color();

    for (var r = 0; r < rows; r++){
      for (var c = 0; c < cols; c++){
        var i = r * cols + c;
        var x = (c - cols / 2) * gap;
        var z = (r - rows / 2) * gap;
        pos[i*3] = x;
        pos[i*3 + 1] = 0;
        pos[i*3 + 2] = z;
        var f = (x + 40) / 80;
        tmp.copy(cA).lerp(f < .5 ? cB : cC, Math.abs(f - .25) + 0.15);
        col[i*3] = tmp.r; col[i*3+1] = tmp.g; col[i*3+2] = tmp.b;
      }
    }

    var geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('color', new THREE.BufferAttribute(col, 3));

    var pts = new THREE.Points(geo, new THREE.PointsMaterial({
      size: .52, map: makeDot(), vertexColors: true, transparent: true,
      opacity: .92, depthWrite: false, sizeAttenuation: true
    }));

    var grp = new THREE.Group();
    grp.add(pts);
    scene.add(grp);

    var acc = 0;
    return {
      scene: scene, camera: cam,
      update: function(dt){
        acc += dt;
        var arr = geo.attributes.position.array;
        for (var r = 0; r < rows; r++){
          for (var c = 0; c < cols; c++){
            var i = r * cols + c;
            var x = arr[i*3], z = arr[i*3+2];
            arr[i*3 + 1] = Math.sin(x * 0.22 + acc * 0.9) * 1.5 + Math.cos(z * 0.3 + acc * 0.7) * 1.1;
          }
        }
        geo.attributes.position.needsUpdate = true;
        grp.rotation.y = Math.sin(acc * 0.06) * 0.22 + smx * 0.12;
        cam.position.x = smx * 2.4;
        cam.position.y = 15 - smy * 1.2;
        cam.lookAt(0, 0, -3);
      }
    };
  }

  /* ---- 场景 D：感谢页 汇聚光点 ---- */
  function makeTunnel(){
    var scene = new THREE.Scene();
    scene.fog = new THREE.Fog(0xF7FAFE, 62, 190);

    var cam = new THREE.PerspectiveCamera(56, RATIO, 0.1, 460);
    cam.position.set(0, 0, 52);

    var N = 1100;
    var Z_FAR = -210, Z_NEAR = 58, SPAN = Z_NEAR - Z_FAR;
    var pos = new Float32Array(N * 3);
    var col = new Float32Array(N * 3);
    var vel = new Float32Array(N);
    var pal = ['#3E7BF6', '#26A8DC', '#7D6BF0', '#22B08E'].map(function(h){ return new THREE.Color(h); });

    for (var i = 0; i < N; i++){
      var r = 6 + Math.random() * 30;
      var a = Math.random() * Math.PI * 2;
      pos[i*3]     = Math.cos(a) * r;
      pos[i*3 + 1] = Math.sin(a) * r * .72;
      pos[i*3 + 2] = Z_FAR + Math.random() * SPAN;
      var c = pal[(Math.random() * pal.length) | 0];
      col[i*3] = c.r; col[i*3+1] = c.g; col[i*3+2] = c.b;
      vel[i] = 8 + Math.random() * 22;
    }

    var geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('color', new THREE.BufferAttribute(col, 3));

    var pts = new THREE.Points(geo, new THREE.PointsMaterial({
      size: .62, map: makeDot(), vertexColors: true, transparent: true,
      opacity: .8, depthWrite: false, sizeAttenuation: true
    }));

    var grp = new THREE.Group();
    grp.add(pts);
    scene.add(grp);

    var acc = 0;
    return {
      scene: scene, camera: cam,
      update: function(dt){
        acc += dt;
        var arr = geo.attributes.position.array;
        for (var i = 0; i < N; i++){
          var zi = i * 3 + 2;
          var z = arr[zi] + vel[i] * dt;
          if (z > Z_NEAR) z -= SPAN;
          arr[zi] = z;
        }
        geo.attributes.position.needsUpdate = true;
        grp.rotation.z = acc * 0.03;
        cam.position.x = smx * 1.6;
        cam.position.y = -smy * 1.2;
        cam.lookAt(0, 0, 0);
      }
    };
  }

  function applyScene(i){
    if (!glOK) return;
    var key = slides[i].dataset.scene;
    active = key ? scenes[key] : null;
    cv.style.opacity = active ? (active.opacity ?? (['pulse','helix'].includes(key)?'.96':key==='cover'?'.82':'.55')) : '0'; if(active)active.painted=false;
  }

  function resize(){
    if (!glOK) return;
    var st = glStage();
    /* WebGL drawing buffer and camera must match the letterboxed stage, never the full viewport. */
    renderer.setSize(st.w, st.h, false);
    Object.keys(scenes).forEach(function(k){
      var s = scenes[k];
      s.painted=false; s.camera.aspect = RATIO;
      s.camera.updateProjectionMatrix();
    });
  }

  const still=matchMedia('(prefers-reduced-motion: reduce)').matches;
  var lastT = 0;
  function loop(now){
    requestAnimationFrame(loop);
    var dt = Math.min(0.05, Math.max(0, (now - lastT) / 1000));
    lastT = now;
    smx += (mx - smx) * Math.min(1, dt * 4);
    smy += (my - smy) * Math.min(1, dt * 4);
    if (document.hidden || !active || !renderer || (still && active.painted)) return; active.painted=true;
    active.update(dt);
    renderer.render(active.scene, active.camera);
  }

  function initGL(){
    if (typeof THREE === 'undefined') return;
    try {
      renderer = new THREE.WebGLRenderer({ canvas: cv, alpha: true, antialias: true, powerPreference: 'high-performance' });
    } catch (err){ renderer = null; return; }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
    var st0 = glStage();
    renderer.setSize(st0.w, st0.h, false);
    try {
      const defaults={cover:makeCover,wave:makeWave,tunnel:makeTunnel,pulse:()=>makeField('pulse'),helix:()=>makeField('helix')};
      for(const name of new Set([...slides].map(el=>el.dataset.scene).filter(Boolean))){
        const item=Object.hasOwn(customScenes,name)?customScenes[name](THREE,RATIO):defaults[name]();
        if(!item?.camera?.isPerspectiveCamera||!item.scene?.isScene||typeof item.update!=='function')throw Error('无效场景 '+name);
        scenes[name]=item;
      }
    } catch (err){ renderer = null; return; }
    glOK = true;
    if (window.deck) window.deck.gl = true;
    document.body.classList.add('gl-on');
    window.addEventListener('resize', resize);
    document.addEventListener('fullscreenchange', function(){ setTimeout(resize, 80); });
    lastT = performance.now();
    requestAnimationFrame(loop);
    applyScene(cur);
  }


initGL();