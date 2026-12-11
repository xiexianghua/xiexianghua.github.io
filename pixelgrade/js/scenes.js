/* 程序生成的占位照片，不使用任何真实照片。
   复制自 docs/design/light-check-prototype/js/scenes.js，末尾多了 PG.paint，
   可以按任意宽高画某个场景（宣传页的演示图都用它）。 */
(function () {
  const PG = (window.PG = window.PG || {});

  function rng(seed) {
    let a = Math.imul(seed + 1, 2654435761) >>> 0;
    return () => {
      a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  const lin = (c, x0, y0, x1, y1, stops) => {
    const g = c.createLinearGradient(x0, y0, x1, y1);
    stops.forEach((s) => g.addColorStop(Math.max(0, Math.min(1, s[0])), s[1]));
    return g;
  };
  const rad = (c, x, y, r, stops) => {
    const g = c.createRadialGradient(x, y, 0, x, y, r);
    stops.forEach((s) => g.addColorStop(s[0], s[1]));
    return g;
  };
  const mix = (a, b, t) => a.map((v, i) => Math.round(v + (b[i] - v) * t));
  const rgb = (a, al = 1) => `rgba(${a[0]},${a[1]},${a[2]},${al})`;

  /* ---------- 场景 ---------- */
  const draw = {
    dusk(c, w, h, R) {
      c.fillStyle = lin(c, 0, 0, 0, h, [[0, '#18204c'], [.36, '#64407a'], [.56, '#de7658'], [.7, '#ffbe76'], [1, '#ffdca8']]);
      c.fillRect(0, 0, w, h);
      const sx = w * (.28 + R() * .44), sy = h * .64;
      c.fillStyle = rad(c, sx, sy, w * .55, [[0, 'rgba(255,240,200,.98)'], [.06, 'rgba(255,205,135,.62)'], [.4, 'rgba(255,150,90,.12)'], [1, 'rgba(255,150,90,0)']]);
      c.fillRect(0, 0, w, h);
      for (let i = 0; i < 6; i++) {
        const t = i / 5, base = h * (.6 + t * .36), amp = h * (.07 + t * .05), ph = R() * 10;
        c.beginPath();
        c.moveTo(0, h);
        for (let x = 0; x <= w; x += 3) {
          const u = x / w;
          c.lineTo(x, base - amp * (Math.sin(u * (3 + i) + ph) * .5 + Math.sin(u * (7 + i * 2) + ph * 2) * .28 + Math.sin(u * 19 + ph * 3) * .1));
        }
        c.lineTo(w, h);
        c.closePath();
        const col = mix([198, 118, 128], [18, 16, 42], t);
        c.fillStyle = lin(c, 0, base - amp, 0, h, [[0, rgb(col)], [1, rgb(mix(col, [8, 8, 24], .55))]]);
        c.fill();
        c.fillStyle = lin(c, 0, base, 0, base + h * .12, [[0, 'rgba(255,190,150,0)'], [1, `rgba(255,190,150,${.18 * (1 - t)})`]]);
        c.fillRect(0, base, w, h * .12);
      }
    },

    coast(c, w, h, R) {
      const s = .56 + R() * .1, shore = h * s;
      c.fillStyle = lin(c, 0, 0, 0, h, [[0, '#04303f'], [.3, '#0a6c7c'], [s - .05, '#3fc2b8'], [s, '#c9efe0'], [s + .03, '#ecd9b0'], [1, '#c79f6c']]);
      c.fillRect(0, 0, w, h);
      c.fillStyle = rad(c, w * (.2 + R() * .6), h * .16, w * .55, [[0, 'rgba(190,255,245,.3)'], [1, 'rgba(190,255,245,0)']]);
      c.fillRect(0, 0, w, h);
      for (let i = 0; i < 7; i++) {
        const y0 = shore - i * h * .05 - R() * h * .02, ph = R() * 9;
        c.beginPath();
        for (let x = -10; x <= w + 10; x += 5) {
          const y = y0 + Math.sin((x / w) * (5 + i) + ph) * h * .018 + Math.sin((x / w) * 17 + ph * 2) * h * .006;
          if (x < 0) c.moveTo(x, y); else c.lineTo(x, y);
        }
        c.strokeStyle = `rgba(255,255,255,${.5 * (1 - i / 7) + .08})`;
        c.lineWidth = h * (.012 - i * .0012);
        c.shadowColor = 'rgba(255,255,255,.8)';
        c.shadowBlur = h * .02;
        c.stroke();
      }
      c.shadowBlur = 0;
      c.fillStyle = lin(c, 0, shore, 0, shore + h * .14, [[0, 'rgba(120,90,60,.35)'], [1, 'rgba(120,90,60,0)']]);
      c.fillRect(0, shore, w, h * .14);
    },

    forest(c, w, h, R) {
      c.fillStyle = lin(c, 0, 0, 0, h, [[0, '#d3dccb'], [.55, '#9fb3a0'], [1, '#4d6455']]);
      c.fillRect(0, 0, w, h);
      c.fillStyle = rad(c, w * (.5 + R() * .25), h * .1, w * .75, [[0, 'rgba(255,246,214,.8)'], [1, 'rgba(255,246,214,0)']]);
      c.fillRect(0, 0, w, h);
      for (let L = 0; L < 4; L++) {
        const t = L / 3, n = 9 - L * 2, col = mix([150, 170, 152], [18, 30, 26], t);
        for (let i = 0; i < n; i++) {
          const x = ((i + R()) / n) * w, tw = w * (.008 + t * .03) * (.7 + R() * .6);
          c.fillStyle = lin(c, x, 0, x + tw, 0, [[0, rgb(col)], [.6, rgb(mix(col, [0, 0, 0], .28))], [1, rgb(col)]]);
          c.fillRect(x, 0, tw, h);
        }
        c.fillStyle = lin(c, 0, h * .3, 0, h, [[0, `rgba(205,220,205,${.36 * (1 - t)})`], [1, 'rgba(205,220,205,.05)']]);
        c.fillRect(0, 0, w, h);
      }
      c.fillStyle = lin(c, 0, h * .8, 0, h, [[0, 'rgba(20,36,28,0)'], [1, 'rgba(14,26,20,.9)']]);
      c.fillRect(0, h * .8, w, h * .2);
    },

    neon(c, w, h, R) {
      c.fillStyle = lin(c, 0, 0, 0, h, [[0, '#080a1c'], [.6, '#161030'], [1, '#05060f']]);
      c.fillRect(0, 0, w, h);
      const pal = [[255, 60, 140], [60, 220, 255], [255, 170, 60], [150, 90, 255], [255, 90, 70]];
      c.globalCompositeOperation = 'screen';
      for (let i = 0; i < 46; i++) {
        const p = pal[(R() * pal.length) | 0], x = R() * w, y = h * (.1 + R() * .55), r = w * (.02 + R() * .06);
        c.fillStyle = rad(c, x, y, r, [[0, rgb(p, .3)], [.78, rgb(p, .36)], [.9, rgb(p, .62)], [1, rgb(p, 0)]]);
        c.beginPath();
        c.arc(x, y, r, 0, 7);
        c.fill();
      }
      for (let i = 0; i < 26; i++) {
        const p = pal[(R() * pal.length) | 0], x = R() * w;
        c.fillStyle = lin(c, 0, h * .7, 0, h, [[0, rgb(p, .5)], [1, rgb(p, 0)]]);
        c.fillRect(x, h * .72, w * (.01 + R() * .03), h * .28);
      }
      c.globalCompositeOperation = 'source-over';
      c.fillStyle = lin(c, 0, h * .65, 0, h * .77, [[0, 'rgba(5,6,15,0)'], [.5, 'rgba(5,6,15,.75)'], [1, 'rgba(5,6,15,0)']]);
      c.fillRect(0, h * .65, w, h * .12);
    },

    dunes(c, w, h, R) {
      c.fillStyle = lin(c, 0, 0, 0, h * .6, [[0, '#7fa6c9'], [1, '#f0d9bd']]);
      c.fillRect(0, 0, w, h);
      for (let i = 0; i < 5; i++) {
        const t = i / 4, base = h * (.42 + t * .4), amp = h * (.1 + t * .06), ph = R() * 10, f = 1.2 + R() * 1.4;
        c.beginPath();
        c.moveTo(0, h);
        for (let x = 0; x <= w; x += 3) c.lineTo(x, base - amp * (Math.sin((x / w) * f * 3 + ph) * .6 + Math.sin((x / w) * f * 7 + ph * 1.7) * .2));
        c.lineTo(w, h);
        c.closePath();
        const lit = mix([246, 196, 132], [214, 132, 70], t), shade = mix([150, 96, 78], [84, 44, 34], t);
        c.fillStyle = lin(c, 0, 0, w, 0, [[0, rgb(lit)], [.45 + R() * .2, rgb(mix(lit, shade, .5))], [1, rgb(shade)]]);
        c.fill();
        c.save();
        c.clip();
        c.fillStyle = lin(c, 0, base - amp, 0, base + amp * 1.6, [[0, 'rgba(255,230,190,.28)'], [.5, 'rgba(0,0,0,0)'], [1, 'rgba(60,20,10,.3)']]);
        c.fillRect(0, 0, w, h);
        c.restore();
      }
    },

    lake(c, w, h, R) {
      const hz = h * .56, ph = R() * 10;
      c.fillStyle = lin(c, 0, 0, 0, hz, [[0, '#0e1f47'], [.55, '#27598c'], [.85, '#8fb7c7'], [1, '#f2cfae']]);
      c.fillRect(0, 0, w, hz);
      [[.34, [74, 100, 146]], [.22, [32, 50, 90]], [.11, [14, 24, 50]]].forEach(([k, col], i) => {
        c.beginPath();
        c.moveTo(0, hz);
        for (let x = 0; x <= w; x += 3) {
          const u = (x + i * w * .23) / w;
          c.lineTo(x, hz - h * k * (.45 + .35 * Math.sin(u * 4 + ph) + .2 * Math.abs(Math.sin(u * 9 + ph * 2))));
        }
        c.lineTo(w, hz);
        c.closePath();
        c.fillStyle = rgb(col);
        c.fill();
      });
      c.save();
      c.translate(0, hz * 2);
      c.scale(1, -1);
      c.globalAlpha = .72;
      c.drawImage(c.canvas, 0, 0, w, hz, 0, 0, w, hz);
      c.restore();
      c.fillStyle = lin(c, 0, hz, 0, h, [[0, 'rgba(10,22,48,.12)'], [1, 'rgba(6,12,30,.72)']]);
      c.fillRect(0, hz, w, h - hz);
      for (let i = 0; i < 44; i++) {
        const y = hz + R() * (h - hz);
        c.fillStyle = `rgba(200,225,240,${R() * .1})`;
        c.fillRect(R() * w, y, w * (.05 + R() * .25), h * .0015 + ((y - hz) / h) * h * .006);
      }
    },

    floral(c, w, h, R) {
      c.fillStyle = lin(c, 0, 0, w, h, [[0, '#f3d9d2'], [.5, '#e7b9bf'], [1, '#8fa58c']]);
      c.fillRect(0, 0, w, h);
      const blobs = [[255, 240, 225], [250, 170, 180], [255, 205, 150], [140, 175, 140], [235, 140, 165]];
      for (let i = 0; i < 26; i++) {
        const p = blobs[(R() * blobs.length) | 0], r = Math.max(w, h) * (.06 + R() * .16);
        c.fillStyle = rad(c, R() * w, R() * h, r, [[0, rgb(p, .5)], [.7, rgb(p, .28)], [1, rgb(p, 0)]]);
        c.fillRect(0, 0, w, h);
      }
      const cx = w * (.4 + R() * .2), cy = h * (.42 + R() * .1), pr = Math.min(w, h) * .22;
      c.save();
      c.translate(cx, cy);
      c.rotate(R() * 6);
      c.shadowColor = 'rgba(120,50,70,.28)';
      c.shadowBlur = pr * .14;
      for (let ring = 0; ring < 2; ring++) {
        for (let i = 0; i < 8; i++) {
          c.save();
          c.rotate((i / 8) * Math.PI * 2 + ring * .4);
          const len = pr * (1.25 - ring * .4);
          c.fillStyle = lin(c, 0, 0, 0, -len, [[0, 'rgba(255,214,190,.96)'], [.6, ring ? 'rgba(255,236,226,.96)' : 'rgba(250,176,190,.94)'], [1, 'rgba(255,246,240,.92)']]);
          c.beginPath();
          c.ellipse(0, -len * .55, len * .3, len * .55, 0, 0, 7);
          c.fill();
          c.restore();
        }
      }
      c.shadowBlur = 0;
      c.fillStyle = rad(c, 0, 0, pr * .3, [[0, '#ffd15e'], [.7, '#f09a3a'], [1, 'rgba(240,154,58,0)']]);
      c.beginPath();
      c.arc(0, 0, pr * .3, 0, 7);
      c.fill();
      c.restore();
    },

    backlit(c, w, h, R) {
      c.fillStyle = lin(c, 0, 0, w, h, [[0, '#f6d6a8'], [.45, '#e79a6a'], [1, '#5b3350']]);
      c.fillRect(0, 0, w, h);
      const lx = w * (.66 + R() * .2);
      c.fillStyle = rad(c, lx, h * .3, w * .85, [[0, 'rgba(255,246,220,.96)'], [.25, 'rgba(255,214,160,.5)'], [1, 'rgba(255,214,160,0)']]);
      c.fillRect(0, 0, w, h);
      c.globalCompositeOperation = 'screen';
      for (let i = 0; i < 14; i++) {
        const r = w * (.04 + R() * .1);
        c.fillStyle = rad(c, R() * w, R() * h, r, [[0, 'rgba(255,220,170,.16)'], [.8, 'rgba(255,200,150,.2)'], [1, 'rgba(255,200,150,0)']]);
        c.fillRect(0, 0, w, h);
      }
      c.globalCompositeOperation = 'source-over';
      // 人物先画在单独的画布上，再整体贴回去，这样轮廓光只出现在外沿
      const main = c, fig = document.createElement('canvas');
      fig.width = w;
      fig.height = h;
      c = fig.getContext('2d');
      const cx = w * .45, hy = h * .42, hr = w * .15;
      c.fillStyle = lin(c, cx - hr * 2.4, 0, cx + hr * 2.6, 0, [[0, '#1a1120'], [.68, '#3c2233'], [1, '#b0664c']]);
      c.beginPath();
      c.ellipse(cx, hy, hr * .84, hr * 1.06, 0, 0, 7);
      c.fill();
      c.beginPath();
      c.ellipse(cx - hr * .1, hy - hr * .2, hr * .93, hr * 1.0, 0, 0, 7);
      c.fill();
      c.beginPath();
      c.ellipse(cx - hr * .34, hy - hr * 1.02, hr * .4, hr * .34, 0, 0, 7);
      c.fill();
      c.beginPath();
      c.moveTo(cx - hr * .38, hy + hr * .8);
      c.quadraticCurveTo(cx - hr * .42, hy + hr * 1.55, cx - hr * 2.3, hy + hr * 2.1);
      c.quadraticCurveTo(cx - hr * 3.2, hy + hr * 2.5, cx - hr * 3.4, h);
      c.lineTo(cx + hr * 3.4, h);
      c.quadraticCurveTo(cx + hr * 3.2, hy + hr * 2.5, cx + hr * 2.3, hy + hr * 2.1);
      c.quadraticCurveTo(cx + hr * .42, hy + hr * 1.55, cx + hr * .38, hy + hr * .8);
      c.closePath();
      c.fill();
      main.save();
      main.shadowColor = 'rgba(255,224,176,.95)';
      main.shadowBlur = w * .035;
      main.drawImage(fig, 0, 0);
      main.restore();
      // 人物剪影和脸的位置留给宣传页的 AI 演示（人物 / 背景蒙版、打光）
      main.canvas.subject = fig;
      main.canvas.face = { x: cx, y: hy, r: hr };
    },
  };

  let tile;
  function noiseTile() {
    if (tile) return tile;
    tile = document.createElement('canvas');
    tile.width = tile.height = 160;
    const x = tile.getContext('2d'), im = x.createImageData(160, 160), R = rng(99);
    for (let i = 0; i < im.data.length; i += 4) {
      const v = (R() * 255) | 0;
      im.data[i] = im.data[i + 1] = im.data[i + 2] = v;
      im.data[i + 3] = 255;
    }
    x.putImageData(im, 0, 0);
    return tile;
  }
  PG.noiseURL = () => noiseTile().toDataURL();

  function finish(c, w, h) {
    c.fillStyle = rad(c, w / 2, h / 2, Math.hypot(w, h) * .62, [[0, 'rgba(0,0,0,0)'], [.55, 'rgba(0,0,0,0)'], [1, 'rgba(0,0,0,.3)']]);
    c.fillRect(0, 0, w, h);
    c.globalCompositeOperation = 'overlay';
    c.globalAlpha = .1;
    c.fillStyle = c.createPattern(noiseTile(), 'repeat');
    c.fillRect(0, 0, w, h);
    c.globalCompositeOperation = 'source-over';
    c.globalAlpha = 1;
  }

  /* ---------- 照片清单 ---------- */
  const order = ['dusk', 'backlit', 'coast', 'neon', 'forest', 'floral', 'dunes', 'lake'];
  const tall = { backlit: 1, floral: 1 };
  const E = rng(7);
  const pick = (a) => a[(E() * a.length) | 0];
  const list = [];
  for (let i = 0; i < 32; i++) {
    const scene = order[i % order.length];
    list.push({
      scene,
      seed: i,
      tall: !!tall[scene],
      name: `PG_${String(412 + i).padStart(4, '0')}.${i % 7 === 5 ? 'DNG' : i % 9 === 8 ? 'JPG' : 'ARW'}`,
      iso: pick([100, 100, 200, 400, 800, 1600]),
      shutter: pick(['1/60', '1/125', '1/250', '1/500', '1/1000']),
      aperture: pick(['1.8', '2.8', '4', '5.6', '8']),
      focal: pick([24, 35, 50, 85]),
      stars: E() < .4 ? 3 + ((E() * 3) | 0) : 0,
      edited: E() < .35,
    });
  }

  const cache = { thumb: {}, full: {}, hist: {} };
  function render(i, long) {
    const p = list[i], w = p.tall ? Math.round((long * 2) / 3) : long, h = p.tall ? long : Math.round((long * 2) / 3);
    const cv = document.createElement('canvas');
    cv.width = w;
    cv.height = h;
    const c = cv.getContext('2d');
    draw[p.scene](c, w, h, rng(p.seed * 13 + 5));
    finish(c, w, h);
    return cv;
  }

  /* 按指定宽高画一个场景，返回画布。同一个场景和种子，画出来的构图相同。 */
  PG.paint = (scene, seed, w, h) => {
    const cv = document.createElement('canvas');
    cv.width = w;
    cv.height = h;
    const c = cv.getContext('2d');
    draw[scene](c, w, h, rng(seed * 13 + 5));
    finish(c, w, h);
    return cv;
  };

  PG.photos = {
    list,
    thumb(i) {
      if (!cache.thumb[i]) {
        const cv = render(i, 360);
        cache.thumb[i] = cv.toDataURL('image/jpeg', .86);
        const d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data;
        const hs = { r: new Float32Array(64), g: new Float32Array(64), b: new Float32Array(64) };
        for (let k = 0; k < d.length; k += 16) {
          hs.r[d[k] >> 2]++;
          hs.g[d[k + 1] >> 2]++;
          hs.b[d[k + 2] >> 2]++;
        }
        cache.hist[i] = hs;
      }
      return cache.thumb[i];
    },
    full(i) {
      return cache.full[i] || (cache.full[i] = render(i, 1440).toDataURL('image/jpeg', .9));
    },
    hist(i) {
      this.thumb(i);
      return cache.hist[i];
    },
  };
})();
