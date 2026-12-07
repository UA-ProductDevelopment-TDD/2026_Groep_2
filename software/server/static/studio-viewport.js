import * as THREE from "three";

const frame = document.createElement("canvas");
frame.width = 640;
frame.height = 480;
const context = frame.getContext("2d", { alpha: false });

const toggle = document.createElement("button");
toggle.id = "marshall-dog-pov";
toggle.type = "button";
toggle.textContent = "Dog POV";
toggle.title = "Switch the portal feed between Perspective and the dog's head camera";
toggle.setAttribute("aria-pressed", "false");
toggle.disabled = true;
document.querySelector(".viewport-bar .toolbar").append(toggle);

let useDogPov = false;
let povRenderer;
let nextFrameAt = 0;
let uploading = false;

const povCamera = new THREE.PerspectiveCamera(70, frame.width / frame.height, 0.005, 30);
// The bundled Bittle head faces local +X; the lens sits just beyond the muzzle.
const lens = new THREE.Vector3(0.06, 0, 0.03);
const ahead = new THREE.Vector3(1.06, 0, 0.03);
const target = new THREE.Vector3();

function setDogPov(enabled) {
  useDogPov = enabled;
  toggle.setAttribute("aria-pressed", String(enabled));
}

toggle.addEventListener("click", () => setDogPov(!useDogPov));

function renderDogPov(scene, renderer, head) {
  if (!povRenderer) {
    povRenderer = new THREE.WebGLRenderer({ antialias: true });
    povRenderer.setSize(frame.width, frame.height, false);
    povRenderer.toneMapping = renderer.toneMapping;
    povRenderer.toneMappingExposure = renderer.toneMappingExposure;
  }
  head.updateWorldMatrix(true, false);
  povCamera.position.copy(lens).applyMatrix4(head.matrixWorld);
  povCamera.up.set(0, 0, 1).transformDirection(head.matrixWorld);
  povCamera.lookAt(target.copy(ahead).applyMatrix4(head.matrixWorld));
  povRenderer.render(scene, povCamera);
  return povRenderer.domElement;
}

async function uploadFrame() {
  uploading = true;
  try {
    const jpeg = await new Promise(resolve => frame.toBlob(resolve, "image/jpeg", 0.8));
    if (!jpeg) return;
    const response = await fetch("http://127.0.0.1:8000/api/camera/frame", {
      method: "POST",
      body: jpeg,
      signal: AbortSignal.timeout(2000),
    });
    if (!response.ok) throw new Error(`Portal returned ${response.status}`);
  } catch (_) {
    // Let the portal restart without queuing stale frames.
    nextFrameAt = performance.now() + 1000;
  } finally {
    uploading = false;
  }
}

export function publishMarshallFrame(scene, renderer, head) {
  toggle.disabled = !head;
  if (!head && useDogPov) setDogPov(false);

  const now = performance.now();
  if (uploading || now < nextFrameAt) return;
  nextFrameAt = now + 50;

  let source = renderer.domElement;
  if (useDogPov) {
    try {
      source = renderDogPov(scene, renderer, head);
    } catch (error) {
      setDogPov(false);
      console.warn("Marshall could not render Dog POV", error);
    }
  }

  if (!source.width || !source.height) return;
  const scale = Math.min(frame.width / source.width, frame.height / source.height);
  const width = Math.round(source.width * scale);
  const height = Math.round(source.height * scale);
  // Copy immediately after rendering, before WebGL clears its drawing buffer.
  context.clearRect(0, 0, frame.width, frame.height);
  context.drawImage(source, (frame.width - width) / 2, (frame.height - height) / 2, width, height);
  uploadFrame();
}
