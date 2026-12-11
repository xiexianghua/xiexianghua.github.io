/* 朋友圈配图：画图标、程序生成的照片和示意调色。
   ?card=N 只显示第 N 张，画完后在 <html> 上标 data-ready，导出脚本靠它判断能不能截图。 */
(function () {
  const PG = window.PG;
  const only = new URLSearchParams(location.search).get('card');
  if (only) {
    document.body.classList.add('single');
    const card = document.querySelector(`.card[data-card="${only}"]`);
    if (card) card.classList.add('show');
  } else {
    document.body.classList.add('gallery');
  }

  document.querySelectorAll('[data-ic]').forEach((el) => {
    el.innerHTML = PG.icon(el.dataset.ic, +(el.dataset.size || 20));
  });

  // 同一场景只画一次原图，再按需要的调色出不同版本
  const cache = new Map();
  function paint(cv) {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.round(cv.clientWidth * dpr), h = Math.round(cv.clientHeight * dpr);
    if (w < 8 || h < 8) return;
    const key = `${cv.dataset.scene}/${cv.dataset.seed}/${w}x${h}`;
    if (!cache.has(key)) cache.set(key, PG.paint(cv.dataset.scene, +cv.dataset.seed || 0, w, h));
    const src = cache.get(key);
    cv.width = w;
    cv.height = h;
    const c = cv.getContext('2d');
    const g = cv.dataset.grade;
    if (!g) {
      c.drawImage(src, 0, 0);
      return;
    }
    const params = g === 'flat' ? PG.FLAT : PG.look(g).p;
    c.putImageData(PG.grade(src.getContext('2d').getImageData(0, 0, w, h), params), 0, 0);
  }

  document.fonts.ready.then(() => {
    requestAnimationFrame(() => {
      document.querySelectorAll('canvas[data-scene]').forEach(paint);
      document.documentElement.dataset.ready = '1';
    });
  });
})();
