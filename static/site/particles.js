// The same points form a ship and its wake, or a folded sound wave.
// No animation loop runs at rest. The SVG is the fallback without canvas.
(() => {
  const hero = document.querySelector("[data-hero]");
  const art = hero.querySelector(".hero-art");
  const image = art.querySelector("img");
  const canvas = art.querySelector("canvas");
  const context = canvas.getContext("2d");
  if (!context || !window.ResizeObserver) return;

  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const dots = [];
  let seed = 427;
  function random() {
    seed = (seed * 16807) % 2147483647;
    return seed / 2147483647;
  }
  const {sin, cos, PI} = Math;
  const palette = ["#032844", "#064562", "#006577", "#00878c", "#00a6a1", "#43bdb8", "#00869988", "#00869944"];
  const signal = ["#24267e", "#37319c", "#4938bb", "#6749d6", "#7451df", "#8265ed", "#6181e2aa", "#7880db66"];

  function point(x, y, radius, color) {
    dots.push({x, y, radius, color, dx: (random() - .5) * 360, dy: (random() - .5) * 440});
  }

  function sampleShip() {
    const map = document.createElement("canvas");
    map.width = 1000;
    map.height = 680;
    const source = map.getContext("2d");
    source.drawImage(image, 0, 0);
    const pixels = source.getImageData(0, 0, 1000, 680).data;
    for (let y = 2; y < 680; y += 5) {
      for (let x = 2; x < 1000; x += 5) {
        const i = (1000 * y + x) * 4;
        const green = pixels[i+1];
        if (pixels[i+3] < 90 || green > 242) continue;
        const tone = Math.min(5, Math.floor((green - 14) / 36));
        const radius = 2.44 - Math.max(0, green - 50) * .0055;
        const spray = Math.max(0, (x - 780) / 150);
        const drift = random() < spray * spray * .48 ? random() : 0;
        point(x + drift * 157, y - drift * random() * 127, radius - drift * .6, Math.max(0, tone));
      }
    }
  }

  function wake() {
    // Contour lines wrap around the bow, then spread out behind the stern.
    for (let line = 0; line < 34; line++) {
      const t = line / 34;
      for (let x = -155; x < 1190; x += 7 + t * 3) {
        const bow = Math.min(1, Math.max(0, (222 - x) / 305));
        const height = 568 - (x - 233) * .376 - bow * bow * 553;
        const ripple = sin(x * .011 + t * 7) * (12 + 25 * t) + sin(x * .019 - 5 * t) * 11;
        const y = height + ripple + t * (171 + sin(x * .008) * 47) + (random() - .5) * 3;
        const strength = (1 - t) * Math.min(1, (x + 35) / 165, (760-y) / 125);
        if (strength < random() * .66 || (x < 130 && y < 522 - (130-x) * .73)) continue;
        point(x, y, .7 + strength * 1.5, strength > .66 ? 5 : strength > .35 ? 6 : 7);
      }
    }
    for (let i = 0; i < 850; i++) {
      const x = 720 + random() * 440;
      const y = 307 - (x - 720) * .48 - random() ** 2 * 260 + random() * 150;
      point(x, y, .7 + random() * 1.6, 3 + Math.floor(random() * 5));
    }
  }

  function buildSignal() {
    dots.sort((a, b) => a.x - b.x);
    // Connect ordered columns to avoid random jumps during a change of division.
    const rows = 64;
    dots.forEach((dot, index) => {
      const u = Math.floor(index / rows) * rows / dots.length;
      const v = index % rows / rows;
      const twist = u * PI * 3.4 + v * 3.9;
      const envelope = Math.pow(sin(u * PI), .65);
      dot.sx = 35 + 927 * u + 68 * cos(twist) * envelope;
      dot.sy = 338 + (v - .5) * 142 + (sin(twist) * 148 + cos(u * 18 - v * 2) * 70) * envelope;
      dot.sr = .55 + envelope * (1.5 + .46 * cos(twist));
      dot.shade = Math.floor(v * 7);
    });
  }

  let frame, lastTime, progress = 0, goal = 0, arrival = 1;
  const pointer = {x: 0, y: 0, force: 0, target: 0};
  function request() {
    if (!frame) frame = requestAnimationFrame(draw);
  }
  function draw(time) {
    frame = 0;
    const delta = Math.min(50, time - (lastTime || time - 16));
    lastTime = time;
    if (reduced.matches || document.hidden) {
      progress = goal;
      pointer.force = pointer.target = arrival = 0;
    }
    arrival = Math.max(0, arrival - delta / 1100);
    progress += Math.sign(goal - progress) * Math.min(Math.abs(goal - progress), delta / 1020);
    pointer.force += (pointer.target - pointer.force) * Math.min(1, delta / 100);
    if (Math.abs(pointer.target - pointer.force) < .007) pointer.force = pointer.target;
    const blend = progress * progress * (3 - 2 * progress);
    const spread = 4 * blend * (1 - blend);
    const colors = progress < .5 ? palette : signal;
    context.clearRect(-120, -60, 1240, 800);
    const layers = colors.map(() => new Path2D());
    for (const d of dots) {
      const scatter = spread + arrival ** 2 * Math.max(0, d.x - 290) / 650;
      let x = d.x + (d.sx - d.x) * blend + scatter * d.dx;
      let y = d.y + (d.sy - d.y) * blend + scatter * d.dy;
      if (pointer.force) {
        const dx = x - pointer.x, dy = y - pointer.y;
        const effect = Math.max(0, 1 - (dx * dx + dy * dy) / 15500) ** 2 * pointer.force;
        x += (dx + d.dx * .29) * effect;
        y += (dy + d.dy * .29) * effect;
      }
      const r = (d.radius + (d.sr - d.radius) * blend) * (1 - spread * .32);
      const path = layers[progress < .5 ? d.color : d.shade];
      path.moveTo(x + r, y);
      path.arc(x, y, r, 0, 2 * PI);
    }
    layers.forEach((path, index) => {
      context.fillStyle = colors[index];
      context.fill(path);
    });
    if (arrival || progress !== goal || pointer.force !== pointer.target) request();
    else lastTime = 0;
  }
  function resize() {
    const scale = Math.min(2, canvas.clientWidth / 1240 * Math.max(1.6, devicePixelRatio));
    canvas.width = Math.round(1240 * scale);
    canvas.height = Math.round(800 * scale);
    context.setTransform(scale, 0, 0, scale, scale * 120, scale * 60);
    request();
  }
  function start() {
    if (!image.naturalWidth) return;
    sampleShip();
    wake();
    buildSignal();
    goal = Number(hero.classList.contains("show-automation"));
    canvas.hidden = false;
    resize();
    image.hidden = true;
    new ResizeObserver(resize).observe(art);
    reduced.addEventListener("change", request);
    hero.addEventListener("divisionchange", event => {
      goal = event.detail;
      arrival = 0;
      request();
    });
    canvas.addEventListener("pointermove", event => {
      if (event.pointerType === "touch" || reduced.matches) return;
      const box = canvas.getBoundingClientRect();
      pointer.x = (event.clientX - box.left) * 1240 / box.width - 120;
      pointer.y = (event.clientY - box.top) * 800 / box.height - 60;
      pointer.target = 1;
      request();
    });
    canvas.addEventListener("pointerleave", () => {
      pointer.target = 0;
      request();
    });
  }
  if (image.complete) start();
  else image.addEventListener("load", start, {once:true});
})();
