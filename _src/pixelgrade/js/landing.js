/* 宣传页的交互：首屏调色演示（原片 / 调色后对比、风格切换、换照片），AI 一节的蒙版和打光示意，
   各处示意图里的程序生成照片，局部一节的亮度蒙版，以及 FTP 卡片的接收计数。 */
(function () {
  const PG = window.PG;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const DPR = () => Math.min(window.devicePixelRatio || 1, 2);

  /* ---------- 图标 ---------- */
  $$('[data-ic]').forEach((el) => {
    el.innerHTML = PG.icon(el.dataset.ic, +(el.dataset.size || 20));
  });

  /* ---------- 顶栏滚动后显示细边 ---------- */
  const nav = $('#nav');
  const onScroll = () => nav.classList.toggle('scrolled', window.scrollY > 8);
  addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  const { LOOKS, FLAT, grade } = PG;

  function sizeCanvas(cv, w, h) {
    if (cv.width !== w) cv.width = w;
    if (cv.height !== h) cv.height = h;
  }

  /* ---------- 首屏演示 ---------- */
  const PHOTOS = [
    { scene: 'dusk', seed: 0 },
    { scene: 'coast', seed: 2 },
    { scene: 'lake', seed: 7 },
    { scene: 'dunes', seed: 6 },
  ];
  const stage = $('#demoStage');
  const before = $('#before');
  const afters = [$('#afterA'), $('#afterB')];
  const handle = $('#demoHandle');
  const lookTag = $('#lookTag');
  const looksEl = $('#looks');
  const stripEl = $('#strip');
  const state = { photo: 0, look: 'warm', split: 50, src: null, w: 0, h: 0, front: 0 };

  // 风格胶囊
  LOOKS.forEach((lk) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'look';
    b.setAttribute('role', 'radio');
    b.dataset.look = lk.id;
    b.textContent = lk.name;
    looksEl.appendChild(b);
  });
  // 缩略图
  PHOTOS.forEach((ph, i) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'thumb';
    b.setAttribute('role', 'radio');
    b.setAttribute('aria-label', `第 ${i + 1} 张照片`);
    b.dataset.photo = i;
    b.innerHTML = '<canvas aria-hidden="true"></canvas><span class="raw">RAW</span>';
    stripEl.appendChild(b);
  });

  function radioGroup(group, attr, onPick) {
    const items = () => $$('[role="radio"]', group);
    group.addEventListener('click', (e) => {
      const b = e.target.closest('[role="radio"]');
      if (b) onPick(b.dataset[attr]);
    });
    group.addEventListener('keydown', (e) => {
      const list = items(), i = list.indexOf(document.activeElement);
      if (i < 0) return;
      let j = -1;
      if (e.key === 'ArrowRight' || e.key === 'ArrowDown') j = (i + 1) % list.length;
      else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') j = (i - 1 + list.length) % list.length;
      else if (e.key === 'Home') j = 0;
      else if (e.key === 'End') j = list.length - 1;
      if (j < 0) return;
      e.preventDefault();
      list[j].focus();
      onPick(list[j].dataset[attr]);
    });
  }
  function markChecked(group, attr, value) {
    $$('[role="radio"]', group).forEach((b) => {
      const on = b.dataset[attr] === String(value);
      b.setAttribute('aria-checked', on ? 'true' : 'false');
      b.tabIndex = on ? 0 : -1;
    });
  }

  const lookById = (id) => LOOKS.find((l) => l.id === id);

  function renderPhoto() {
    const r = stage.getBoundingClientRect();
    if (r.width < 10) return;
    let w = Math.round(r.width * DPR()), h = Math.round(r.height * DPR());
    const cap = 1800;
    if (w > cap) {
      h = Math.round((h * cap) / w);
      w = cap;
    }
    const ph = PHOTOS[state.photo];
    const cv = PG.paint(ph.scene, ph.seed, w, h);
    state.src = cv.getContext('2d').getImageData(0, 0, w, h);
    state.w = w;
    state.h = h;
    sizeCanvas(before, w, h);
    before.getContext('2d').putImageData(grade(state.src, FLAT), 0, 0);
    showLook(false);
    stage.classList.add('ready');
  }

  let fadeTimer;
  function showLook(animate) {
    if (!state.src) return;
    const img = grade(state.src, lookById(state.look).p);
    if (!animate || reduceMotion) {
      const cv = afters[state.front];
      sizeCanvas(cv, state.w, state.h);
      cv.getContext('2d').putImageData(img, 0, 0);
      cv.classList.add('on');
      afters[1 - state.front].classList.remove('on', 'top');
      return;
    }
    // 新画面放在上层淡入，旧画面留在下面，过渡中不会透出底色
    clearTimeout(fadeTimer);
    const prev = afters[state.front], next = afters[1 - state.front];
    sizeCanvas(next, state.w, state.h);
    next.getContext('2d').putImageData(img, 0, 0);
    prev.classList.remove('top');
    next.classList.remove('on');
    next.classList.add('top');
    void next.offsetWidth;
    next.classList.add('on');
    state.front = 1 - state.front;
    fadeTimer = setTimeout(() => prev.classList.remove('on'), 240);
  }

  function paintThumbs() {
    const look = lookById(state.look).p;
    $$('.thumb', stripEl).forEach((b, i) => {
      const cv = $('canvas', b);
      const r = b.getBoundingClientRect();
      const w = Math.max(32, Math.round(r.width * DPR())), h = Math.max(24, Math.round(r.height * DPR()));
      const ph = PHOTOS[i];
      const src = PG.paint(ph.scene, ph.seed, w, h).getContext('2d').getImageData(0, 0, w, h);
      sizeCanvas(cv, w, h);
      cv.getContext('2d').putImageData(grade(src, look), 0, 0);
    });
  }

  function setLook(id) {
    if (!lookById(id) || (id === state.look && state.src)) return;
    state.look = id;
    markChecked(looksEl, 'look', id);
    lookTag.textContent = lookById(id).name;
    showLook(true);
    paintThumbs();
  }
  function setPhoto(i) {
    i = +i;
    if (i === state.photo) return;
    state.photo = i;
    markChecked(stripEl, 'photo', i);
    renderPhoto();
  }
  radioGroup(looksEl, 'look', setLook);
  radioGroup(stripEl, 'photo', setPhoto);
  markChecked(looksEl, 'look', state.look);
  markChecked(stripEl, 'photo', state.photo);
  lookTag.textContent = lookById(state.look).name;

  // 对比中线：横向拖动才接管，竖向滑动照常滚动页面；轻点直接把中线移到点的位置
  function setSplit(pct) {
    state.split = Math.max(0, Math.min(100, pct));
    stage.style.setProperty('--split', state.split + '%');
    handle.setAttribute('aria-valuenow', Math.round(state.split));
    handle.setAttribute('aria-valuetext', `左边 ${Math.round(state.split)}% 是原片`);
  }
  const pctAt = (x) => {
    const r = stage.getBoundingClientRect();
    return ((x - r.left) / r.width) * 100;
  };
  let drag = null;
  stage.addEventListener('pointerdown', (e) => {
    if (e.button !== 0) return;
    drag = { id: e.pointerId, x: e.clientX, y: e.clientY, active: e.pointerType === 'mouse' || e.target.closest('.demo-handle') };
    if (drag.active) {
      stage.setPointerCapture(e.pointerId);
      stage.classList.add('dragging');
      setSplit(pctAt(e.clientX));
    }
  });
  stage.addEventListener('pointermove', (e) => {
    if (!drag || drag.id !== e.pointerId) return;
    if (!drag.active) {
      const dx = Math.abs(e.clientX - drag.x), dy = Math.abs(e.clientY - drag.y);
      if (dx > 6 && dx > dy) {
        drag.active = true;
        stage.setPointerCapture(e.pointerId);
        stage.classList.add('dragging');
      } else if (dy > 6) {
        drag = null;
        return;
      } else return;
    }
    setSplit(pctAt(e.clientX));
  });
  const endDrag = (e) => {
    if (!drag || drag.id !== e.pointerId) return;
    if (!drag.active && e.type === 'pointerup') setSplit(pctAt(e.clientX));
    drag = null;
    stage.classList.remove('dragging');
  };
  stage.addEventListener('pointerup', endDrag);
  stage.addEventListener('pointercancel', endDrag);
  handle.addEventListener('keydown', (e) => {
    const step = { ArrowLeft: -2, ArrowDown: -2, ArrowRight: 2, ArrowUp: 2, PageDown: -10, PageUp: 10 }[e.key];
    if (step) setSplit(state.split + step);
    else if (e.key === 'Home') setSplit(0);
    else if (e.key === 'End') setSplit(100);
    else return;
    e.preventDefault();
  });
  setSplit(50);

  /* ---------- 示意图里的照片：进入视口才画 ---------- */
  function paintScene(cv) {
    const r = cv.getBoundingClientRect();
    const w = Math.round(r.width * DPR()), h = Math.round(r.height * DPR());
    if (w < 8 || h < 8) return;
    if (Math.abs(cv.width - w) < 4 && Math.abs(cv.height - h) < 4 && cv.dataset.painted) return;
    const src = PG.paint(cv.dataset.scene, +cv.dataset.seed || 0, w, h);
    sizeCanvas(cv, w, h);
    cv.getContext('2d').drawImage(src, 0, 0);
    cv.dataset.painted = '1';
  }

  // 局部：左半是照片，右半是亮度范围蒙版的黑白遮罩
  function paintMask() {
    const photo = $('#maskPhoto'), matte = $('#maskMatte');
    const r = photo.getBoundingClientRect();
    const w = Math.round(r.width * DPR()), h = Math.round(r.height * DPR());
    if (w < 8 || (Math.abs(photo.width - w) < 4 && photo.dataset.painted)) return;
    const src = PG.paint('dusk', 3, w, h);
    sizeCanvas(photo, w, h);
    photo.getContext('2d').drawImage(src, 0, 0);
    // 先缩小再算，避开胶片颗粒带来的噪点，放大回来就是一张柔和的遮罩
    const sw = Math.max(8, Math.round(w / 6)), sh = Math.max(8, Math.round(h / 6));
    const small = document.createElement('canvas');
    small.width = sw;
    small.height = sh;
    const sc = small.getContext('2d');
    sc.imageSmoothingQuality = 'high';
    sc.drawImage(src, 0, 0, sw, sh);
    const data = sc.getImageData(0, 0, sw, sh);
    const d = data.data;
    const lo = 0.42, hi = 0.74;
    for (let i = 0; i < d.length; i += 4) {
      const l = (0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2]) / 255;
      let t = (l - lo) / (hi - lo);
      t = t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t);
      d[i] = d[i + 1] = d[i + 2] = 6 + t * 246;
    }
    sc.putImageData(data, 0, 0);
    sizeCanvas(matte, w, h);
    const mc = matte.getContext('2d');
    mc.imageSmoothingQuality = 'high';
    mc.drawImage(small, 0, 0, w, h);
    photo.dataset.painted = '1';
  }

  /* ---------- AI：逆光人像上的人物 / 背景蒙版和打光示意 ---------- */
  const aiPhoto = $('#aiPhoto'), aiModes = $('#aiModes'), aiTag = $('#aiTag'), aiCap = $('#aiCap');
  const AI_MODES = {
    photo: { tag: '原片', cap: '逆光人像：人物整个陷在暗处。' },
    person: { tag: '人物蒙版', cap: 'AI 人物：一点就选中人物，盖上白色的是选中的部分。' },
    background: { tag: '背景蒙版', cap: 'AI 背景：反过来只选背景，人物不受影响。' },
    relight: { tag: '打光后', cap: 'AI 打光：在人物脸侧加一盏主光，背景保留原来的光。' },
  };
  const ai = { mode: 'photo', src: null, w: 0 };
  function paintAi() {
    const r = aiPhoto.getBoundingClientRect();
    const w = Math.round(r.width * DPR()), h = Math.round(r.height * DPR());
    if (w < 8) return;
    if (!ai.src || Math.abs(ai.w - w) >= 4) {
      ai.src = PG.paint('backlit', 1, w, h);
      ai.w = w;
    }
    const src = ai.src, fig = src.subject, f = src.face;
    sizeCanvas(aiPhoto, src.width, src.height);
    const c = aiPhoto.getContext('2d');
    c.drawImage(src, 0, 0);
    aiPhoto.dataset.painted = '1';
    if (ai.mode === 'photo') return;
    const layer = document.createElement('canvas');
    layer.width = src.width;
    layer.height = src.height;
    const lc = layer.getContext('2d');
    if (ai.mode === 'relight') {
      // 一盏暖白主光从人物左前方打过来，只照在人物上；右半边留在暗处，看得出方向
      const lx = f.x - f.r * 1.05, ly = f.y - f.r * .35;
      const g = lc.createRadialGradient(lx, ly, 0, lx, ly, f.r * 2.3);
      g.addColorStop(0, 'rgba(255,234,210,.9)');
      g.addColorStop(.45, 'rgba(250,208,172,.4)');
      g.addColorStop(1, 'rgba(250,208,172,0)');
      lc.fillStyle = g;
      lc.fillRect(0, 0, layer.width, layer.height);
      lc.globalCompositeOperation = 'destination-in';
      lc.drawImage(fig, 0, 0);
      c.globalCompositeOperation = 'screen';
      c.drawImage(layer, 0, 0);
      c.globalCompositeOperation = 'source-over';
    } else {
      // 选中的部分盖一层底色，一眼看出选了哪里
      lc.fillStyle = 'rgba(252,252,252,.66)';
      lc.fillRect(0, 0, layer.width, layer.height);
      lc.globalCompositeOperation = ai.mode === 'person' ? 'destination-in' : 'destination-out';
      lc.drawImage(fig, 0, 0);
      c.drawImage(layer, 0, 0);
    }
  }
  function setAiMode(mode) {
    if (!AI_MODES[mode]) return;
    ai.mode = mode;
    markChecked(aiModes, 'mode', mode);
    aiTag.textContent = AI_MODES[mode].tag;
    aiCap.textContent = AI_MODES[mode].cap;
    if (aiPhoto.dataset.painted) paintAi();
  }
  radioGroup(aiModes, 'mode', setAiMode);
  markChecked(aiModes, 'mode', ai.mode);

  const lazy = new IntersectionObserver(
    (entries) => {
      entries.forEach((en) => {
        if (!en.isIntersecting) return;
        const el = en.target;
        if (el.id === 'maskPhoto') paintMask();
        else if (el.id === 'aiPhoto') paintAi();
        else paintScene(el);
      });
    },
    { rootMargin: '400px 0px' }
  );
  const sceneCanvases = $$('canvas[data-scene]');
  sceneCanvases.forEach((cv) => lazy.observe(cv));
  lazy.observe($('#maskPhoto'));
  lazy.observe(aiPhoto);

  /* ---------- FTP 卡片：看得见时，每隔几秒“收到”一张 ---------- */
  const ftpCount = $('#ftpCount');
  let ftpTimer = null;
  new IntersectionObserver((entries) => {
    const visible = entries.some((e) => e.isIntersecting);
    if (visible && !ftpTimer && !reduceMotion) {
      ftpTimer = setInterval(() => {
        ftpCount.textContent = String(+ftpCount.textContent + 1);
      }, 3200);
    } else if (!visible && ftpTimer) {
      clearInterval(ftpTimer);
      ftpTimer = null;
    }
  }).observe($('.ftp-card'));

  /* ---------- 首次绘制和尺寸变化 ---------- */
  let lastW = 0, resizeTimer;
  function layout() {
    const w = stage.getBoundingClientRect().width;
    if (Math.abs(w - lastW) > 24 || !state.src) {
      lastW = w;
      renderPhoto();
      paintThumbs();
    }
    sceneCanvases.forEach((cv) => {
      if (cv.dataset.painted) paintScene(cv);
    });
    if ($('#maskPhoto').dataset.painted) paintMask();
    if (aiPhoto.dataset.painted) paintAi();
  }
  new ResizeObserver(() => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(layout, state.src ? 160 : 0);
  }).observe(stage);
})();
