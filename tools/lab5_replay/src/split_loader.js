/* Lab 5 replay, split build loader (Q77). The page holds code only. The owner picks
   episodes_official.json with the file picker (no network: CSP connect-src 'none'); the loader
   checks its SHA-256 against the value built into the page, then starts the approved UI. */
(function () {
  "use strict";
  const R = window.ReplayEngine;
  const box = document.createElement("div");
  box.id = "loader";
  box.style.cssText = "position:fixed;inset:0;z-index:20;background:#131722;color:#d1d4dc;display:flex;flex-direction:column;" +
    "align-items:center;justify-content:center;gap:14px;font:14px -apple-system,BlinkMacSystemFont,sans-serif;text-align:center;padding:20px";
  box.innerHTML = '<div style="font-size:17px;font-weight:600">Lab 5 replay</div>' +
    '<div>Choose the episodes file <b id="ld-name"></b> to start. Nothing is sent anywhere.</div>' +
    '<label class="button primary" id="ld-pick">Choose file<input id="ld-file" type="file" accept=".json,application/json" hidden></label>' +
    '<div id="ld-status" style="color:#787b86;min-height:18px"></div>';
  document.body.appendChild(box);
  box.querySelector("#ld-name").textContent = window.LAB5_EPISODES_FILE;
  const status = (t, err) => { const s = box.querySelector("#ld-status"); s.textContent = t; s.style.color = err ? "#ef5350" : "#787b86"; };
  box.querySelector("#ld-file").addEventListener("change", (e) => {
    const f = e.target.files[0];
    e.target.value = "";
    if (!f) return;
    status("checking the file...");
    const fr = new FileReader();
    fr.onload = () => setTimeout(() => {
      try {
        if (R.sha256(fr.result) !== window.LAB5_EPISODES_SHA256) throw new Error("this is not the episodes file built for this page (SHA-256 differs)");
        const eps = JSON.parse(fr.result);
        if (!Array.isArray(eps) || !eps.length) throw new Error("the file holds no episodes");
        window.LAB5_EPISODES = eps;
        box.remove();
        window.LAB5_START_UI();
      } catch (err) { status("Refused: " + err.message, true); }
    }, 20);
    fr.onerror = () => status("Refused: the file could not be read", true);
    fr.readAsText(f);
  });
})();
