// Run inside the local Bittle Studio workbench, which owns the Web Serial / Bluetooth link.
(() => {
  "use strict";

  const relayUrl = "ws://127.0.0.1:8000/ws/studio-serial";
  const motion = /^k(?:wk[FLR]|tr[FLR]|bk[LR]?|balance|sit|up|pee|hi)$/;
  const tempCompact = /TEMP:obj=(-?\d+(?:\.\d+)?),amb=(-?\d+(?:\.\d+)?)/i;
  const tempVerbose = /Ambient:\s*(-?\d+(?:\.\d+)?)\s*C\s+Object:\s*(-?\d+(?:\.\d+)?)\s*C/i;

  let relay = null;
  let retry = null;
  let queue = Promise.resolve();
  let motionMayBeActive = false;
  let pumpMayBeActive = false;
  let attachedLink = null;
  let lineBuffer = "";

  function hardwareLink() {
    const hardware = window.bittleHardware;
    const state = hardware?.status();
    const okTransport = state?.transport === "serial" || state?.transport === "bluetooth" || state?.transport === "ble";
    return state?.connected && okTransport ? hardware.link : null;
  }

  function forwardTempLine(line) {
    if (!relay || relay.readyState !== WebSocket.OPEN) return;
    let obj = null;
    let amb = null;
    const compact = tempCompact.exec(line);
    if (compact) {
      obj = parseFloat(compact[1]);
      amb = parseFloat(compact[2]);
    } else {
      const verbose = tempVerbose.exec(line);
      if (verbose) {
        amb = parseFloat(verbose[1]);
        obj = parseFloat(verbose[2]);
      }
    }
    if (obj === null || amb === null || !Number.isFinite(obj) || !Number.isFinite(amb)) return;
    relay.send(JSON.stringify({ type: "sensor", temperature: obj, ambient: amb }));
  }

  function handleIncomingText(chunk) {
    if (typeof chunk !== "string" || !chunk) return;
    lineBuffer += chunk;
    const lines = lineBuffer.split(/\r?\n/);
    lineBuffer = lines.pop() || "";
    for (const line of lines) {
      forwardTempLine(line);
    }
  }

  function attachRxListeners(link) {
    if (!link || attachedLink === link) return;
    attachedLink = link;
    if (typeof link.addEventListener === "function") {
      for (const evt of ["data", "line", "rx"]) {
        link.addEventListener(evt, (event) => {
          const text = typeof event === "string" ? event : (event?.detail?.text ?? event?.detail ?? event?.data ?? "");
          handleIncomingText(String(text));
        });
      }
    }
  }

  for (const evt of ["bittle-hardware-rx", "bittle-serial-line", "bittle-bt-rx"]) {
    window.addEventListener(evt, (event) => {
      const text = typeof event?.detail === "string" ? event.detail : (event?.detail?.line ?? event?.detail?.text ?? "");
      handleIncomingText(String(text));
    });
  }

  function syncConnection() {
    const link = hardwareLink();
    if (!link) {
      clearTimeout(retry);
      retry = null;
      attachedLink = null;
      lineBuffer = "";
      relay?.close();
      return;
    }
    attachRxListeners(link);
    if (relay || retry) return;

    const socket = new WebSocket(relayUrl);
    relay = socket;
    socket.addEventListener("message", ({ data }) => {
      const message = JSON.parse(data);
      if (message.type === "pump") {
        const pin = Number(message.pin) || 25;
        const on = Boolean(message.on);
        queue = queue.then(async () => {
          if (relay !== socket || socket.readyState !== WebSocket.OPEN || hardwareLink() !== link) return;
          pumpMayBeActive = on;
          await link.press(`W${pin} ${on ? 1 : 0}`, "Marshall Pump");
        }).catch((error) => {
          console.warn("Marshall pump write failed", error);
          socket.close();
        });
        return;
      }
      const [command] = Array.isArray(message.commands) ? message.commands : [];
      if (message.type !== "command" || !motion.test(command)) return;
      queue = queue.then(async () => {
        if (relay !== socket || socket.readyState !== WebSocket.OPEN || hardwareLink() !== link) return;
        if (command === "kbalance") {
          await link.stop();
          motionMayBeActive = false;
        } else {
          motionMayBeActive = true;
          await link.press(command, "Marshall VR");
        }
      }).catch((error) => {
        console.warn("Marshall VR link write failed", error);
        socket.close();
      });
    });
    socket.addEventListener("close", () => {
      relay = null;
      queue = queue.then(async () => {
        if (pumpMayBeActive && hardwareLink() === link) await link.press("W25 0", "Marshall Pump");
        pumpMayBeActive = false;
        if (motionMayBeActive && hardwareLink() === link) await link.stop();
        motionMayBeActive = false;
      }).catch((error) => console.warn("Marshall VR could not stop the robot", error));
      if (hardwareLink()) {
        retry = setTimeout(() => {
          retry = null;
          syncConnection();
        }, 1000);
      }
    });
  }

  window.addEventListener("bittle-hardware-state", syncConnection);
  syncConnection();
})();
