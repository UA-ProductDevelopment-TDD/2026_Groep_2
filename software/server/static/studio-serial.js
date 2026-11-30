// Run inside the local Bittle Studio workbench, which owns the Web Serial port.
(() => {
  "use strict";

  const relayUrl = "ws://127.0.0.1:8000/ws/studio-serial";
  const motion = /^k(?:wk[FLR]|tr[FLR]|bk[LR]?|balance|sit|up|pee|hi)$/;
  let relay = null;
  let retry = null;
  let queue = Promise.resolve();
  let motionMayBeActive = false;

  function serialLink() {
    const hardware = window.bittleHardware;
    const state = hardware?.status();
    return state?.connected && state.transport === "serial" ? hardware.link : null;
  }

  function syncConnection() {
    const link = serialLink();
    if (!link) {
      clearTimeout(retry);
      retry = null;
      relay?.close();
      return;
    }
    if (relay || retry) return;

    const socket = new WebSocket(relayUrl);
    relay = socket;
    socket.addEventListener("message", ({ data }) => {
      const message = JSON.parse(data);
      const [command] = Array.isArray(message.commands) ? message.commands : [];
      if (message.type !== "command" || !motion.test(command)) return;
      queue = queue.then(async () => {
        if (relay !== socket || socket.readyState !== WebSocket.OPEN || serialLink() !== link) return;
        if (command === "kbalance") {
          await link.stop();
          motionMayBeActive = false;
        } else {
          motionMayBeActive = true;
          await link.press(command, "Marshall VR");
        }
      }).catch((error) => {
        console.warn("Marshall VR serial write failed", error);
        socket.close();
      });
    });
    socket.addEventListener("close", () => {
      relay = null;
      queue = queue.then(async () => {
        if (motionMayBeActive && serialLink() === link) await link.stop();
        motionMayBeActive = false;
      }).catch((error) => console.warn("Marshall VR could not stop the serial robot", error));
      if (serialLink()) {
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
