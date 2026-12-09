/* Scroll reveals, counters, lightbox, theme. GSAP loads only if motion is allowed. */
(function () {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const root = document.documentElement;
  const saved = localStorage.getItem("theme");
  if (saved) root.dataset.theme = saved;

  const toggle = document.createElement("button");
  toggle.className = "theme";
  toggle.type = "button";
  toggle.textContent = root.dataset.theme === "dark" ? "Light" : "Dark";
  const nav = document.querySelector("nav");
  if (nav) nav.appendChild(toggle);
  toggle.addEventListener("click", () => {
    const next = root.dataset.theme === "dark" ? "light" : "dark";
    if (next === "light") delete root.dataset.theme;
    else root.dataset.theme = "dark";
    localStorage.setItem("theme", next === "dark" ? "dark" : "light");
    toggle.textContent = next === "dark" ? "Light" : "Dark";
  });

  document.querySelectorAll("[data-count]").forEach((node) => {
    const target = Number(node.dataset.count);
    if (reduce || !Number.isFinite(target)) {
      node.textContent = String(target);
      return;
    }
    const start = performance.now();
    const step = (now) => {
      const t = Math.min(1, (now - start) / 700);
      node.textContent = String(Math.round(target * t));
      if (t < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  });

  document.querySelectorAll("[data-lightbox]").forEach((button) => {
    button.addEventListener("click", () => {
      const box = document.createElement("div");
      box.className = "lightbox";
      box.innerHTML = '<button type="button" class="theme">Close</button>';
      const img = document.createElement("img");
      img.src = button.dataset.lightbox;
      img.alt = button.querySelector("img")?.alt || "Board";
      box.prepend(img);
      box.addEventListener("click", (event) => {
        if (event.target === box || event.target.tagName === "BUTTON") box.remove();
      });
      document.body.appendChild(box);
    });
  });

  document.querySelectorAll(".compare input").forEach((input) => {
    const frame = input.closest(".compare");
    const paint = () => frame.style.setProperty("--pos", input.value + "%");
    input.addEventListener("input", paint);
    paint();
  });

  if (reduce) return;

  const hero = document.querySelector("[data-parallax]");
  if (hero) {
    window.addEventListener("scroll", () => {
      hero.style.transform = "translateY(" + Math.round(window.scrollY * 0.08) + "px)";
    }, { passive: true });
  }

  const script = document.createElement("script");
  script.src = "https://cdn.jsdelivr.net/npm/gsap@3.12.5/dist/gsap.min.js";
  script.onload = () => {
    const st = document.createElement("script");
    st.src = "https://cdn.jsdelivr.net/npm/gsap@3.12.5/dist/ScrollTrigger.min.js";
    st.onload = () => {
      const gsap = window.gsap;
      gsap.registerPlugin(window.ScrollTrigger);
      gsap.utils.toArray(".card, .board, .stats div").forEach((el) => {
        gsap.from(el, {
          y: 24,
          opacity: 0,
          duration: 0.6,
          ease: "power2.out",
          scrollTrigger: { trigger: el, start: "top 90%" },
        });
      });
    };
    document.head.appendChild(st);
  };
  document.head.appendChild(script);
})();
