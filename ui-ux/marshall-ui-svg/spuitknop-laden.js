// Vlammenrand voor de oplaadbare spuitknop (coördinaten van spuitknop-laden-*.svg).
// Gebruik: zet het resultaat als "d" op <clipPath id="flameClip"><path/> en coreClip,
// en roep het ~9x per seconde aan met een oplopende "phase" voor het flakkeren.
// aim = 0..100 (hoeveel % de camera op de vlam gericht is)

const TOP = 14, BOTTOM = 280;

function rnd(i, p) {
  const v = Math.sin(i * 12.9898 + p * 78.233) * 43758.5453;
  return v - Math.floor(v);
}

function flames(y, amp, n, offset, phase, salt) {
  const left = -40, right = 300, w = (right - left) / n;
  let d = `M${left} ${y}`;
  for (let i = 0; i < n; i++) {
    const x0 = left + i * w + offset;
    const big = i % 2 === 0 ? 1 : 0.6;
    const h = amp * big * (0.65 + 0.35 * rnd(i + salt, phase));
    const lean = (rnd(i + salt + 50, phase) - 0.5) * w * 0.35;
    d += ` Q ${(x0 + w * 0.2).toFixed(1)} ${(y - h * 0.35).toFixed(1)} ${(x0 + w * 0.5 + lean).toFixed(1)} ${(y - h).toFixed(1)}` +
         ` Q ${(x0 + w * 0.8).toFixed(1)} ${(y - h * 0.35).toFixed(1)} ${(x0 + w).toFixed(1)} ${y}`;
  }
  return d + ` L${right + 40} 330 L${left} 330 Z`;
}

export function chargePaths(aim, phase) {
  const a = Math.max(0, Math.min(100, aim));
  const ready = a >= 100, charging = a > 0 && a < 100;
  const y = BOTTOM - (BOTTOM - TOP) * a / 100;
  const fire = flames(ready ? -20 : (a > 0 ? y : BOTTOM + 30), charging ? 34 : (ready ? 0 : 6), 7, 0, phase, 0);
  const core = flames(a === 0 ? BOTTOM + 60 : (ready ? y + 40 : y + 22), ready ? 30 : (charging ? 24 : 6), 6, 18, phase, 20);
  return { fire, core, ready };
}
