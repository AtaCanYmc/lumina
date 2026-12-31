(function () {
  "use strict";

  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const systemDark = window.matchMedia("(prefers-color-scheme: dark)");

  // Lamp dimmer. CSS defaults to fully lit, so the page works without JS.
  const hero = document.querySelector(".hero");
  const lampRange = document.getElementById("lamp-range");

  function setLamp(value) {
    hero.style.setProperty("--lamp", value);
    // Swap text color near the room's mid-tone so it stays readable.
    hero.classList.toggle("daylight", value < 0.5);
  }

  function setLampFromRange() {
    setLamp(lampRange.value / 100);
  }

  let warmUp = 0;
  lampRange.addEventListener("input", function () {
    cancelAnimationFrame(warmUp);
    setLampFromRange();
  });

  function playWarmUp() {
    const delay = 700;
    const duration = 1600;
    const start = performance.now();
    function frame(now) {
      const t = Math.min(1, Math.max(0, (now - start - delay) / duration));
      const eased = t * t * (3 - 2 * t);
      lampRange.value = eased * 100;
      setLamp(eased);
      if (t < 1) warmUp = requestAnimationFrame(frame);
    }
    lampRange.value = 0;
    setLamp(0);
    warmUp = requestAnimationFrame(frame);
  }

  if (reducedMotion.matches || document.hidden) {
    lampRange.value = 100;
    setLampFromRange();
  } else {
    playWarmUp();
  }

  // Cross-section. The height maps store thickness as gray: 255 = 5 mm.
  const canvas = document.getElementById("profile");
  const cutRange = document.getElementById("cut-range");
  const cutOutput = document.getElementById("cut-output");
  const cutLine = document.getElementById("cut-line");
  const MM_PER_LEVEL = 5 / 255;
  const PANEL_HEIGHT_MM = 150;
  let heights = null;

  function drawProfile() {
    const mm = Number(cutRange.value);
    cutOutput.textContent = mm + " mm";
    cutLine.style.top = (1 - mm / PANEL_HEIGHT_MM) * 100 + "%";
    if (!heights) return;

    const ratio = window.devicePixelRatio || 1;
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    canvas.width = width * ratio;
    canvas.height = height * ratio;

    const ctx = canvas.getContext("2d");
    const style = getComputedStyle(canvas);
    ctx.scale(ratio, ratio);
    ctx.font = "14px " + style.fontFamily;

    const left = 72;
    const bottom = height - 8;
    const scaleY = (height - 20) / 5;
    const scaleX = (width - left) / (heights.width - 1);
    const row = Math.min(
      heights.height - 1,
      Math.round((1 - mm / PANEL_HEIGHT_MM) * (heights.height - 1))
    );

    ctx.beginPath();
    ctx.moveTo(left, bottom);
    for (let x = 0; x < heights.width; x++) {
      const level = heights.data[(row * heights.width + x) * 4];
      ctx.lineTo(left + x * scaleX, bottom - level * MM_PER_LEVEL * scaleY);
    }
    ctx.lineTo(width, bottom);
    ctx.closePath();
    ctx.fillStyle = style.getPropertyValue("color");
    ctx.globalAlpha = 0.8;
    ctx.fill();

    ctx.globalAlpha = 1;
    ctx.textBaseline = "middle";
    [0.5, 3, 5].forEach(function (level) {
      const y = bottom - level * scaleY;
      ctx.fillText(level + " mm", 0, y);
      ctx.globalAlpha = 0.35;
      ctx.fillRect(left - 14, y, width - left + 14, 1);
      ctx.globalAlpha = 1;
    });
  }

  const heightmap = new Image();
  heightmap.onload = function () {
    const buffer = document.createElement("canvas");
    buffer.width = heightmap.naturalWidth;
    buffer.height = heightmap.naturalHeight;
    const ctx = buffer.getContext("2d");
    ctx.drawImage(heightmap, 0, 0);
    try {
      heights = ctx.getImageData(0, 0, buffer.width, buffer.height);
    } catch (e) {
      return; // Opened from file://, where canvas pixels cannot be read.
    }
    drawProfile();
  };

  // Photo picker: swaps the hero panel and the cross-section together.
  const PHOTOS = {
    cat: "a tabby cat in sunlight",
    owl: "a spotted owl on a branch",
    couple: "a laughing couple",
  };
  const picker = document.getElementById("photo-picker");
  const panelOff = document.getElementById("panel-off");
  const panelOn = document.getElementById("panel-on");
  const cutPhoto = document.getElementById("cut-photo");

  function showPhoto(name) {
    const base = "assets/hero/" + name;
    panelOff.src = base + "-off.webp";
    panelOn.src = base + "-on.webp";
    panelOff.alt =
      "A lithophane of " + PHOTOS[name] + ", computed from a Lumina mesh. " +
      "Unlit it is pale relief; lit from behind it becomes a warm photograph.";
    cutPhoto.src = base + "-off.webp";
    heightmap.src = base + "-height.png";
  }

  picker.hidden = false;
  picker.addEventListener("change", function (e) {
    showPhoto(e.target.value);
  });
  // Browsers restore the chosen radio button on reload.
  showPhoto(picker.querySelector("input:checked").value);
  cutRange.addEventListener("input", drawProfile);
  window.addEventListener("resize", drawProfile);
  drawProfile();

  // Theme
  const meta = document.querySelector('meta[name="color-scheme"]');
  const toggle = document.getElementById("theme-toggle");

  function isDark() {
    const scheme = meta.getAttribute("content");
    return scheme === "dark" || (scheme !== "light" && systemDark.matches);
  }

  function refreshTheme() {
    toggle.textContent = isDark() ? "Light theme" : "Dark theme";
    drawProfile();
  }

  toggle.addEventListener("click", function () {
    const target = isDark() ? "light" : "dark";
    const followsSystem = (target === "dark") === systemDark.matches;
    meta.setAttribute("content", followsSystem ? "light dark" : target);
    try {
      if (followsSystem) localStorage.removeItem("color-scheme");
      else localStorage.setItem("color-scheme", target);
    } catch (e) {}
    refreshTheme();
  });
  systemDark.addEventListener("change", refreshTheme);
  window.addEventListener("storage", function (e) {
    if (e.key !== "color-scheme") return;
    meta.setAttribute("content", e.newValue || "light dark");
    refreshTheme();
  });
  refreshTheme();

  // Copy buttons
  const status = document.getElementById("copy-status");
  document.querySelectorAll(".copy").forEach(function (button) {
    const code = button.parentElement.querySelector("code");
    button.setAttribute("aria-label", "Copy " + code.textContent);
    button.addEventListener("click", async function () {
      let message = "Copied";
      try {
        await navigator.clipboard.writeText(code.textContent);
      } catch (e) {
        // Clipboard blocked: select the command so it can be copied by hand.
        window.getSelection().selectAllChildren(code);
        message = "Selected";
      }
      button.textContent = message;
      status.textContent = message;
      setTimeout(function () {
        button.textContent = "Copy";
        status.textContent = "";
      }, 2000);
    });
  });
})();
