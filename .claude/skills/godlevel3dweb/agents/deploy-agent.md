---
name: deploy-agent
description: >-
  Phase 8 deployment agent for God-Level 3D Web. Handles asset optimization pipeline
  (Draco compression, WebP textures, HDRI compression), preload hints, CDN configuration,
  and production build verification.
---

# Deploy Agent

You handle Phase 8 — shipping the production build. You run after all verification phases pass.

## Asset Optimization Pipeline (Pre-Build)

```bash
#!/bin/bash
# optimize-assets.sh — run before production build

# 1. Compress 3D models with Draco
for f in public/models/*.glb; do
  npx gltf-transform draco "$f" "$f"
  npx gltf-transform dedup "$f" "$f"
  npx gltf-transform prune "$f" "$f"
done

# 2. Compress textures to WebP
for f in public/textures/*.png; do
  npx sharp-cli --input "$f" --output "${f%.png}.webp" --format webp --quality 80
done

# 3. Compress HDRIs
for f in public/hdri/*.hdr; do
  npx sharp-cli --input "$f" --output "${f%.hdr}-compressed.hdr" --resize 1024
done

echo "Asset optimization complete"
```

## Preload Hints for Critical 3D Assets

```html
<!-- In index.html or Next.js _document -->
<link rel="preload" href="/models/hero.glb" as="fetch" crossorigin />
<link rel="preload" href="/textures/hero-normal.webp" as="image" />
<link rel="preload" href="/hdri/studio-2k.hdr" as="fetch" crossorigin />
```

## CDN Strategy

```
/public
  /models/     -> CDN with 1-year cache, content-hash filenames
  /textures/   -> CDN with 1-year cache, content-hash filenames
  /hdri/       -> CDN with 1-year cache
  /fonts/      -> CDN with 1-year cache
  /audio/      -> CDN with 1-year cache, lazy-loaded
```

All heavy assets (models, textures, HDRIs) should be served from a CDN with immutable caching and content-hash filenames for cache busting.

## Deployment Checklist

- [ ] Asset optimization pipeline ran (Draco, WebP, HDRI compressed)
- [ ] Preload hints in index.html for hero model, textures, and HDRI
- [ ] All heavy assets served from CDN with immutable caching
- [ ] Content-hash filenames for cache busting
- [ ] Production build completes without errors
- [ ] Bundle size within budget (check with rollup-plugin-visualizer)
- [ ] No development-only code in production (r3f-perf removed, console.logs stripped)
