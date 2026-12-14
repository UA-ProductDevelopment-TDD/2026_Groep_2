import { chargePaths } from '/assets/ui/spuitknop-laden.js';

const ASSET_BASE = '/assets/ui';

function loadImage(url) {
  return new Promise((resolve) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => resolve(null);
    img.src = url;
  });
}

function svgToImage(svgText) {
  const img = new Image();
  img.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svgText)}`;
  return img;
}

async function fetchSvgText(path) {
  try {
    const res = await fetch(`${ASSET_BASE}/${path}`);
    if (!res.ok) return null;
    return await res.text();
  } catch {
    return null;
  }
}

export async function mountInlineSvg(container, path) {
  if (!container) return null;
  const text = await fetchSvgText(path);
  if (!text) return null;
  const parser = new DOMParser();
  const doc = parser.parseFromString(text, 'image/svg+xml');
  const svg = doc.querySelector('svg');
  if (!svg) return null;
  svg.removeAttribute('width');
  svg.removeAttribute('height');
  container.replaceChildren(svg);
  return svg;
}

/**
 * Smartphone UI SVG controller:
 * - Interactive 360-degree SVG joystick (app/joystick.svg)
 * - Water level arc (app/water-arc.svg)
 * - Chargeable flame spray button (app/spuitknop-laden-000.svg + spuitknop-laden.js)
 */
export async function initPhoneSvgUi({
  joystickEl,
  waterArcEl,
  sprayBtnEl,
  onDrive,
  onRelease,
  onSprayStart,
  onSprayStop,
  isReady,
}) {
  const [joystickSvg, waterSvg, spraySvg] = await Promise.all([
    mountInlineSvg(joystickEl, 'app/joystick.svg'),
    mountInlineSvg(waterArcEl, 'app/water-arc.svg'),
    mountInlineSvg(sprayBtnEl, 'app/spuitknop-laden-000.svg'),
  ]);

  // --- Water arc state ---
  const waterFill = waterSvg?.querySelector('#fill') || null;
  const ARC_LENGTH = 355.2;

  function setWater(percent) {
    if (!waterFill) return;
    const clamped = Math.max(0, Math.min(100, Number(percent) || 0));
    waterFill.setAttribute('stroke-dasharray', `${((ARC_LENGTH * clamped) / 100).toFixed(1)} ${ARC_LENGTH}`);
  }

  // --- Chargeable spray button state ---
  const flamePath = spraySvg?.querySelector('#flameClip path') || null;
  const corePath = spraySvg?.querySelector('#coreClip path') || null;
  const rimEl = spraySvg?.querySelector('#rim') || null;
  const glowEl = spraySvg?.querySelector('#glow') || null;
  let fireLevel = 0;
  let phase = 0;

  function updateSprayVisual() {
    if (!spraySvg) return;
    const { fire, core, ready } = chargePaths(fireLevel, phase);
    if (flamePath) flamePath.setAttribute('d', fire);
    if (corePath) corePath.setAttribute('d', core);
    if (rimEl) rimEl.setAttribute('fill', ready ? 'url(#rimGold)' : '#b8c0c9');
    if (glowEl) glowEl.setAttribute('opacity', ready ? '1' : '0');
    sprayBtnEl?.classList.toggle('is-ready', ready);
  }

  setInterval(() => {
    phase += 1;
    updateSprayVisual();
  }, 110);

  if (sprayBtnEl) {
    let sprayPointer = null;
    const stopSpray = () => {
      if (sprayPointer === null) return;
      const pid = sprayPointer;
      sprayPointer = null;
      if (sprayBtnEl.hasPointerCapture(pid)) sprayBtnEl.releasePointerCapture(pid);
      sprayBtnEl.classList.remove('is-spraying');
      onSprayStop?.();
    };
    sprayBtnEl.addEventListener('pointerdown', (event) => {
      if (sprayPointer !== null || event.button !== 0 || !isReady?.()) return;
      sprayPointer = event.pointerId;
      sprayBtnEl.setPointerCapture(event.pointerId);
      sprayBtnEl.classList.add('is-spraying');
      onSprayStart?.();
    });
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) {
      sprayBtnEl.addEventListener(type, (event) => {
        if (sprayPointer === event.pointerId) stopSpray();
      });
    }
    window.addEventListener('blur', stopSpray);
  }

  // --- Interactive SVG joystick ---
  const knob = joystickSvg?.querySelector('#knob') || null;
  const MAX_KNOB_OFFSET = 58;
  let activePointer = null;
  let driveTimer = null;
  let driveVec = { x: 0, y: 0 };

  function setKnob(dx, dy) {
    if (knob) knob.setAttribute('transform', `translate(${dx.toFixed(1)} ${dy.toFixed(1)})`);
  }

  function releaseJoystick() {
    if (activePointer === null) return;
    const pid = activePointer;
    activePointer = null;
    if (driveTimer) {
      clearInterval(driveTimer);
      driveTimer = null;
    }
    if (joystickEl?.hasPointerCapture(pid)) {
      joystickEl.releasePointerCapture(pid);
    }
    driveVec = { x: 0, y: 0 };
    setKnob(0, 0);
    onRelease?.();
  }

  function updateFromPointer(event) {
    const rect = joystickEl.getBoundingClientRect();
    const cx = rect.left + rect.width / 2;
    const cy = rect.top + rect.height / 2;
    const maxRadius = Math.max(24, Math.min(rect.width, rect.height) * 0.32);
    let dx = event.clientX - cx;
    let dy = event.clientY - cy;
    const dist = Math.hypot(dx, dy);
    if (dist > maxRadius) {
      dx = (dx / dist) * maxRadius;
      dy = (dy / dist) * maxRadius;
    }
    const nx = dx / maxRadius;
    const ny = -dy / maxRadius;
    setKnob((dx / maxRadius) * MAX_KNOB_OFFSET, (dy / maxRadius) * MAX_KNOB_OFFSET);
    if (Math.hypot(nx, ny) < 0.14) {
      driveVec = { x: 0, y: 0 };
    } else {
      driveVec = { x: Number(nx.toFixed(2)), y: Number(ny.toFixed(2)) };
    }
    onDrive?.(driveVec.x, driveVec.y);
  }

  if (joystickEl) {
    joystickEl.addEventListener('pointerdown', (event) => {
      if (activePointer !== null || event.button !== 0 || !isReady?.()) return;
      activePointer = event.pointerId;
      joystickEl.setPointerCapture(event.pointerId);
      updateFromPointer(event);
      driveTimer = setInterval(() => onDrive?.(driveVec.x, driveVec.y), 100);
    });
    joystickEl.addEventListener('pointermove', (event) => {
      if (activePointer !== event.pointerId) return;
      updateFromPointer(event);
    });
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) {
      joystickEl.addEventListener(type, (event) => {
        if (activePointer === event.pointerId) releaseJoystick();
      });
    }
  }

  setWater(100);
  updateSprayVisual();

  return {
    setFireLevel(level) {
      fireLevel = Math.max(0, Math.min(100, Number(level) || 0));
      updateSprayVisual();
    },
    setWater,
    setEnabled(enabled) {
      joystickEl?.classList.toggle('is-disabled', !enabled);
      if (!enabled) releaseJoystick();
    },
    releaseJoystick,
  };
}

/**
 * VR HUD SVG asset manager:
 * Preloads vr/*.svg sprites for WebXR canvas rendering and re-renders
 * dynamic fire/water meter SVGs only when their percentage changes.
 */
export async function initVrSvgAssets() {
  const [
    vizierOpen,
    vizierLocking,
    vizierLocked,
    badgeJoystickL,
    badgeJoystickLActive,
    badgeLT,
    badgeLTActive,
    badgeRT,
    badgeRTActive,
    badgeA,
    badgeAActive,
    badgeB,
    badgeBActive,
    fireMeterTemplate,
    waterMeterTemplate,
  ] = await Promise.all([
    loadImage(`${ASSET_BASE}/vr/vizier-open.svg`),
    loadImage(`${ASSET_BASE}/vr/vizier-vergrendelen-gebruik.svg`),
    loadImage(`${ASSET_BASE}/vr/vizier-vergrendeld.svg`),
    loadImage(`${ASSET_BASE}/vr/badge-joystick-L.svg`),
    loadImage(`${ASSET_BASE}/vr/badge-joystick-L-gebruik.svg`),
    loadImage(`${ASSET_BASE}/vr/badge-LT-vergrendel.svg`),
    loadImage(`${ASSET_BASE}/vr/badge-LT-vergrendel-gebruik.svg`),
    loadImage(`${ASSET_BASE}/vr/badge-RT-spuiten.svg`),
    loadImage(`${ASSET_BASE}/vr/badge-RT-spuiten-gebruik.svg`),
    loadImage(`${ASSET_BASE}/vr/badge-A-zit-sta.svg`),
    loadImage(`${ASSET_BASE}/vr/badge-A-zit-sta-gebruik.svg`),
    loadImage(`${ASSET_BASE}/vr/badge-B-pootje.svg`),
    loadImage(`${ASSET_BASE}/vr/badge-B-pootje-gebruik.svg`),
    fetchSvgText('vr/vuur-meter.svg'),
    fetchSvgText('vr/water-bot-meter.svg'),
  ]);

  let lastFirePct = -1;
  let fireMeterImg = null;
  let lastWaterPct = -1;
  let waterMeterImg = null;

  function getFireMeterImage(percent) {
    const pct = Math.max(0, Math.min(100, Math.round(Number(percent) || 0)));
    if (pct !== lastFirePct && fireMeterTemplate) {
      lastFirePct = pct;
      const width = Math.round((330 * pct) / 100);
      const updated = fireMeterTemplate.replace(
        /(<rect id="fill"[^>]*\bwidth=")[^"]*(")/,
        `$1${width}$2`
      );
      fireMeterImg = svgToImage(updated);
    }
    return fireMeterImg;
  }

  function getWaterMeterImage(percent) {
    const pct = Math.max(0, Math.min(100, Math.round(Number(percent) || 0)));
    if (pct !== lastWaterPct && waterMeterTemplate) {
      lastWaterPct = pct;
      const width = Math.round((348 * pct) / 100);
      const updated = waterMeterTemplate.replace(
        /(<rect id="fill"[^>]*\bwidth=")[^"]*(")/,
        `$1${width}$2`
      );
      waterMeterImg = svgToImage(updated);
    }
    return waterMeterImg;
  }

  // Prime initial images
  getFireMeterImage(0);
  getWaterMeterImage(100);

  return {
    vizierOpen,
    vizierLocking,
    vizierLocked,
    badges: {
      joystickL: badgeJoystickL,
      joystickLActive: badgeJoystickLActive,
      lt: badgeLT,
      ltActive: badgeLTActive,
      rt: badgeRT,
      rtActive: badgeRTActive,
      a: badgeA,
      aActive: badgeAActive,
      b: badgeB,
      bActive: badgeBActive,
    },
    getFireMeterImage,
    getWaterMeterImage,
  };
}
