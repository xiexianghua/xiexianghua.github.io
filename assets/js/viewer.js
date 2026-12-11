/* 单组照片页的看大图。
   点缩略图打开；方向键或手机上左右滑切换；Esc、关闭按钮或浏览器返回键关闭。
   地址带 #序号（从 1 开始），可以直接分享某一张；打开时只记一条历史，切换照片只替换地址，所以返回一次就关闭。
   数据来自页面里的 <script type="application/json" id="album-data">，由 _src/build.py 生成。 */
(function () {
  const data = JSON.parse(document.getElementById('album-data').textContent);
  const photos = data.photos;
  const n = photos.length;
  const $ = (id) => document.getElementById(id);
  const viewer = $('viewer'), img = $('vImg'), count = $('vCount'), info = $('vInfo');
  const btnPrev = $('vPrev'), btnNext = $('vNext'), btnClose = $('vClose');
  const grid = document.querySelector('.a-grid');
  const root = document.documentElement;

  let cur = -1;
  let pushed = false;     // 打开时是否新记了一条历史
  const loaded = new Map();

  const fromHash = () => {
    const m = /^#(\d+)$/.exec(location.hash);
    const i = m ? +m[1] - 1 : -1;
    return i >= 0 && i < n ? i : -1;
  };

  function preload(i) {
    if (i < 0 || i >= n || loaded.has(i)) return;
    const im = new Image();
    im.decoding = 'async';
    im.src = photos[i].src;
    loaded.set(i, im);
  }

  function show(i) {
    cur = i;
    const p = photos[i];
    count.textContent = `${i + 1} / ${n}`;
    info.replaceChildren(...p.info.map((t) => {
      const s = document.createElement('span');
      s.textContent = t;
      return s;
    }));
    img.classList.add('loading');
    img.width = p.w;
    img.height = p.h;
    img.alt = p.alt;
    img.src = p.src;
    if (img.complete) img.classList.remove('loading');
    btnPrev.disabled = i === 0;
    btnNext.disabled = i === n - 1;
    preload(i + 1);
    preload(i - 1);
  }
  img.addEventListener('load', () => img.classList.remove('loading'));

  // byKeyboard：用键盘打开时才给关闭按钮显示焦点框
  function open(i, push, byKeyboard = false) {
    if (viewer.hidden) {
      viewer.hidden = false;
      root.classList.add('v-open');
    }
    show(i);
    const h = `#${i + 1}`;
    if (push) {
      history.pushState({ viewer: true }, '', h);
      pushed = true;
    } else if (location.hash !== h) {
      history.replaceState(history.state, '', h);
    }
    btnClose.focus({ preventScroll: true, focusVisible: byKeyboard });
  }

  function hide() {
    if (viewer.hidden) return;
    viewer.hidden = true;
    root.classList.remove('v-open');
    pushed = false;
    // 焦点回到刚才看的那张缩略图
    const a = grid && grid.querySelector(`[data-i="${cur + 1}"]`);
    if (a) {
      a.scrollIntoView({ block: 'nearest' });
      a.focus({ preventScroll: true });
    }
  }

  function close() {
    if (pushed) {
      history.back();  // popstate 里收起
    } else {
      history.replaceState(history.state, '', location.pathname + location.search);
      hide();
    }
  }

  function go(d) {
    const i = cur + d;
    if (i < 0 || i >= n) return;
    show(i);
    history.replaceState(history.state, '', `#${i + 1}`);
  }

  if (grid) {
    grid.addEventListener('click', (e) => {
      const a = e.target.closest('a[data-i]');
      if (!a || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) return;
      e.preventDefault();
      open(+a.dataset.i - 1, true, e.detail === 0);  // detail 为 0：回车触发的点击
    });
  }
  btnPrev.addEventListener('click', () => go(-1));
  btnNext.addEventListener('click', () => go(1));
  btnClose.addEventListener('click', close);

  document.addEventListener('keydown', (e) => {
    if (viewer.hidden) return;
    if (e.key === 'ArrowLeft') { e.preventDefault(); go(-1); }
    else if (e.key === 'ArrowRight') { e.preventDefault(); go(1); }
    else if (e.key === 'Escape') { e.preventDefault(); close(); }
    else if (e.key === 'Tab') {
      // 焦点只在看图层里的按钮之间转
      const items = [btnClose, btnPrev, btnNext].filter((b) => !b.disabled && b.offsetParent !== null);
      const k = items.indexOf(document.activeElement);
      e.preventDefault();
      items[(k + (e.shiftKey ? -1 : 1) + items.length) % items.length].focus();
    }
  });

  // 手机上左右滑
  let sx = 0, sy = 0, tracking = false;
  viewer.addEventListener('pointerdown', (e) => {
    if (e.pointerType === 'mouse') return;
    sx = e.clientX;
    sy = e.clientY;
    tracking = true;
  });
  viewer.addEventListener('pointerup', (e) => {
    if (!tracking) return;
    tracking = false;
    const dx = e.clientX - sx, dy = e.clientY - sy;
    if (Math.abs(dx) > 48 && Math.abs(dx) > Math.abs(dy) * 1.4) go(dx < 0 ? 1 : -1);
  });
  viewer.addEventListener('pointercancel', () => { tracking = false; });

  addEventListener('popstate', () => {
    const i = fromHash();
    if (i >= 0) open(i, false);
    else hide();
  });

  // 带着 #序号 打开的地址：直接显示那一张
  const first = fromHash();
  if (first >= 0) open(first, false);
})();
