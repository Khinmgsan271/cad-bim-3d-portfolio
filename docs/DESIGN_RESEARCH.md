# Design research

What this portfolio copies from published architecture sites and public
repositories, and what it leaves alone. The reference boards supplied by the
owner are layout targets only. Their photographs and numbers are not used.

## What the awarded sites actually do

[DeGraw & DeHaan Architects](https://www.awwwards.com/sites/degraw-dehaan-architects), an Awwwards Honorable Mention (25 November 2025), keeps a two-colour page: warm paper `#FFFBF5` and a brown-grey `#5F514D`. The noted behaviours are a loader, a page transition, and a gallery that moves only as you scroll. The lesson is restraint: one paper colour, one ink, and scroll that reveals work rather than decorating it.

[Vita Architecture](https://www.awwwards.com/sites/vita-architecture), an Awwwards Site of the Day, is a London studio site built with Three.js. Awwwards lists a text-spin, a video transition, and a vertical scroll gallery, on a palette of `#FF9398`, `#9C9C9C` and `#ECD06F`. Colour is an accent, not a second background. We take the accent idea (a single gold) and not the pink.

[MERSI](https://www.awwwards.com/sites/mersi), a Paris architecture studio and an Awwwards Site of the Day, is `#EDE7DE` on `#1A1A1A` and is built with GSAP. The home is an infinite slider; project pages are layouts, not dashboards. We take the paper/ink pair and GSAP for reveals, and we do not take an infinite slider, which fights a list of 15 studies.

[Bélanger Salach Architecture](https://codewebbarcelona.com/en/architecture-web-design-belanger-salach/), Site of the Day on 29 November 2024 (Studio123), uses red `#CA0000` and black `#0F0F0F`. A year counter stays on screen while a horizontal archive moves, and a project page switches to a light surface for drawings and photographs. We take the counter (our sheet and study counts) and the light project page. We do not take the red, which belongs to that studio’s drawing signature.

A 2025 write-up of an editorial architecture site, [Meridian](https://logiclayersolution.tech/work/meridian-studio-portfolio), names the practical rules we can use without their typefaces: full-bleed project images, motion no shorter than 200 ms, and a display face for titles with a plain text face for body. Their palette is paper `#f5f1ea`, ink `#161616`, and a warm metal `#8a7a62`. That is the same family as our navy, gold and white, with the navy coming from the drawing title blocks already in this repo.

## What the repositories do that is worth copying

[FedeRacun/web-arquitectura](https://github.com/FedeRacun/web-arquitectura) is one Three.js scene and one GSAP ScrollTrigger timeline. It draws a frame only when something changed. On a small screen it drops shadows. When `prefers-reduced-motion` is set, the model is already finished and the scroll is the browser’s own. We copy that preference and the “don’t spin if the person asked you not to”. We do not copy Lenis or a guided scroll: both fight the back button and add a library the pages do not need.

[Object-ions/switch-case-studio](https://github.com/Object-ions/switch-case-studio) gates its Three.js chunk behind an IntersectionObserver so the engine is not on the first paint, and it has a `useReducedMotion` hook. Our viewers already live only on project pages. The home page will not load Three.js.

[MikkoNumminen/mikkonumminen.dev](https://github.com/MikkoNumminen/mikkonumminen.dev) skips its Three.js scenes on small screens and when reduced motion is set, and it disposes the renderer on leaving a page. We copy the reduced-motion skip for auto-rotation. We keep a still viewer on mobile, because the models are the work, not a decoration.

[davidhckh/portfolio-2025](https://github.com/davidhckh/portfolio-2025) (892 stars, Vue, Three.js, GSAP) is a developer showcase. The useful part is the stack note, not the space theme: GSAP for scroll, Three.js only where a model is the subject.

## What we will not copy

- Photographs, renders, or numbers from the owner’s reference boards. Those sheets are marked as illustrative.
- Lenis, a custom cursor, a preloader, or a WebGL hero on the home page. They cost the first paint. The performance target is a Lighthouse score above 85, so the home page stays HTML, CSS, and one deferred motion script.
- A second display face from a font host. Titles use Palatino / Georgia. Body uses the system sans. That is the display-plus-text pairing without a render-blocking font file.
- Infinite marquees and magnetic cursors. They do not help someone open a DWG.

## The rules that follow

1. Navy `#0e1c36`, gold `#c4a15a`, paper `#f7f4ee`. Dark mode inverts paper and ink and keeps the gold.
2. Motion is a reveal, a hover, a count, or a slow orbit. It turns off under `prefers-reduced-motion`.
3. Board thumbnails are lazy-loaded WebP. The PNG stays available for download.
4. A 3D viewer auto-rotates under a warm key light with a soft shadow, and stops when the person drags it or asks for less motion.
5. Project 04 gets a before/after slider of the source PDF plot and the converted DXF plot. Both images already exist.
6. Renders of the models use a low warm sun and the Venice Sunset HDRI already in the repo. A dusk frame for 01 and 02 is the same geometry with the sun lower and the windows emitting. No image is generated outside the model.

Sources:

- [DeGraw & DeHaan Architects](https://www.awwwards.com/sites/degraw-dehaan-architects)
- [Vita Architecture](https://www.awwwards.com/sites/vita-architecture)
- [MERSI](https://www.awwwards.com/sites/mersi)
- [Bélanger Salach, via CODE](https://codewebbarcelona.com/en/architecture-web-design-belanger-salach/)
- [Meridian case study](https://logiclayersolution.tech/work/meridian-studio-portfolio)
- [web-arquitectura](https://github.com/FedeRacun/web-arquitectura)
- [switch-case-studio](https://github.com/Object-ions/switch-case-studio)
- [mikkonumminen.dev](https://github.com/MikkoNumminen/mikkonumminen.dev)
- [portfolio-2025](https://github.com/davidhckh/portfolio-2025)
