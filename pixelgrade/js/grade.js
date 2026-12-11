/* 网页里的示意调色：宣传页首屏演示和朋友圈配图共用。
   每种风格是一组简单参数：通道增益（白平衡 / 曝光）、抬黑、伽马、对比 S 曲线、饱和度、
   阴影和高光分离色调。这不是 App 的渲染管线。 */
(function () {
  const PG = (window.PG = window.PG || {});
  const LOOKS = [
    { id: 'clear', name: '通透', p: { gain: [1.05, 1.05, 1.07], gamma: 0.93, contrast: 0.16, sat: 1.12, hi: [0, 0.01, 0.02] } },
    { id: 'warm', name: '暖调', p: { gain: [1.08, 1.0, 0.86], gamma: 0.97, contrast: 0.22, sat: 1.08, sh: [0.03, 0.0, -0.02], hi: [0.05, 0.025, -0.03] } },
    { id: 'cool', name: '冷调', p: { gain: [0.93, 1.0, 1.07], contrast: 0.18, sat: 0.86, sh: [-0.03, 0.025, 0.06], hi: [0.0, 0.01, 0.025] } },
    { id: 'rich', name: '浓郁', p: { gain: [1.02, 1.0, 0.99], gamma: 1.08, contrast: 0.38, sat: 1.38 } },
    { id: 'soft', name: '柔光', p: { gain: [1.03, 1.02, 1.0], lift: 0.07, gamma: 0.9, contrast: -0.12, sat: 0.8, sh: [0, 0.015, 0.03], hi: [0.035, 0.02, 0] } },
    { id: 'mono', name: '黑白', p: { gain: [1.02, 1.0, 0.98], contrast: 0.34, mono: true } },
  ];
  // 原片：模拟相机直出的 RAW 预览，反差低、颜色淡
  const FLAT = { gain: [0.97, 1.0, 0.97], lift: 0.05, gamma: 1.05, contrast: -0.25, sat: 0.74 };

  function toneCurve(p) {
    const lift = p.lift || 0, gamma = p.gamma || 1, k = p.contrast || 0;
    const e = Math.max(0.45, 1 + k * 1.6);
    return (x) => {
      x = x <= 0 ? 0 : x >= 1 ? 1 : x;
      x = Math.pow(x, gamma);
      x = x < 0.5 ? 0.5 * Math.pow(2 * x, e) : 1 - 0.5 * Math.pow(2 * (1 - x), e);
      return lift + (1 - lift) * x;
    };
  }

  function grade(src, p) {
    const out = new ImageData(src.width, src.height);
    const s = src.data, d = out.data;
    const f = toneCurve(p), g = p.gain || [1, 1, 1];
    const lr = new Float32Array(256), lg = new Float32Array(256), lb = new Float32Array(256);
    for (let i = 0; i < 256; i++) {
      lr[i] = f((i / 255) * g[0]);
      lg[i] = f((i / 255) * g[1]);
      lb[i] = f((i / 255) * g[2]);
    }
    const sat = p.sat == null ? 1 : p.sat, sh = p.sh || [0, 0, 0], hi = p.hi || [0, 0, 0], mono = !!p.mono;
    const tint = sh[0] || sh[1] || sh[2] || hi[0] || hi[1] || hi[2];
    for (let i = 0; i < s.length; i += 4) {
      let r = lr[s[i]], gg = lg[s[i + 1]], b = lb[s[i + 2]];
      const l = 0.2126 * r + 0.7152 * gg + 0.0722 * b;
      if (mono) {
        r = gg = b = l;
      } else {
        r = l + (r - l) * sat;
        gg = l + (gg - l) * sat;
        b = l + (b - l) * sat;
        if (tint) {
          const ws = (1 - l) * (1 - l), wh = l * l;
          r += sh[0] * ws + hi[0] * wh;
          gg += sh[1] * ws + hi[1] * wh;
          b += sh[2] * ws + hi[2] * wh;
        }
      }
      d[i] = r * 255;
      d[i + 1] = gg * 255;
      d[i + 2] = b * 255;
      d[i + 3] = 255;
    }
    return out;
  }

  PG.LOOKS = LOOKS;
  PG.FLAT = FLAT;
  PG.grade = grade;
  PG.look = (id) => LOOKS.find((l) => l.id === id);
})();
