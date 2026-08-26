---
name: godlevel3dweb
description: >-
  Build, convert, or maintain cinematic 3D immersive experiences with Three.js,
  React Three Fiber, GSAP, and Lenis. Enforces 21 performance rules, GPU-tiered
  quality, scroll-driven camera choreography, custom shaders, spatial audio,
  accessible fallbacks, and Core Web Vitals compliance. Supports greenfield builds,
  incremental conversion of existing sites to 3D, and post-build maintenance
  (debugging, asset swaps, scroll fixes, shader updates). Uses parallel sub-agents
  for scene building, shader work, performance/accessibility/SEO audits, deployment,
  and maintenance.
---

# God-Level 3D Web — Immersive Website Builder

Build cinematic, performance-obsessed 3D websites that tell stories through scroll-driven camera choreography, custom shaders, spatial audio, and physics-based interactions — while shipping accessible, SEO-friendly, Core Web Vitals-compliant pages that degrade gracefully to CSS 3D or static images on low-end devices.

Not a boring minimal clean website — a fully immersive 3D experience with cinematic scroll animation and interactive elements that move as the user scrolls.

Works for both **greenfield builds** (new 3D sites from scratch) and **conversions** (transforming existing traditional websites into immersive 3D experiences).

Inspired by: Framer Motion, 21st.dev, Rive.app, shadcn, Barba.js, reactbits.dev.

## When to Activate

**Greenfield (new site):**
- Building a marketing site, product showcase, or portfolio with 3D elements
- Setting up a new React + Vite + R3F + GSAP + Lenis project from scratch
- Adding scroll-driven 3D storytelling or cinematic camera paths to a page
- Creating interactive 3D product viewers with drag-to-rotate or explode views
- Implementing custom GLSL shaders (holographic, liquid glass, iridescent)

**Conversion (existing site):**
- Converting a traditional 2D website into an immersive 3D experience
- Adding 3D scenes incrementally to an existing React/Next.js/Vue/vanilla codebase
- Replacing flat hero sections with scroll-driven 3D camera experiences
- Migrating from basic CSS animations (AOS, Animate.css) to GSAP + R3F
- Layering 3D canvas overlays onto existing component libraries (shadcn, MUI, Chakra, Radix)
- Upgrading a static product page to an interactive 3D product viewer

**Maintenance (existing 3D site):**
- Debugging a built 3D site (black screen, scroll jank, shader artifacts, memory leaks)
- Swapping 3D models, textures, or HDRI environments on an existing site
- Adjusting scroll timing, pin points, or animation easing
- Fixing performance regressions after content changes
- Adding, removing, or reordering scroll sections
- Updating text, materials, lighting, or post-processing on a live site

**Both:**
- Designing page transitions with 3D dissolve, particle, or camera-fly effects
- Optimizing an existing 3D site for mobile, accessibility, or Core Web Vitals
- Adding spatial audio tied to 3D object positions
- Implementing GPU-tiered quality presets with automatic fallback

---

## Architecture — Orchestrator + Sub-Agents

This skill uses **parallel sub-agents** for faster execution and focused expertise. The orchestrator (this file) routes work to specialized agents. Each agent carries only the rules and code patterns relevant to its domain.

### Agent Roster

| Agent | File | Domain |
|-------|------|--------|
| **site-parser** | [agents/site-parser.md](agents/site-parser.md) | Phase C0: URL content extraction, story seed generation |
| **discover-architect** | [agents/discover-architect.md](agents/discover-architect.md) | Phase 1-2: Story Director — OPF story arc, feature-to-object mapping, transitions, VFX choice |
| **scaffold** | [agents/scaffold.md](agents/scaffold.md) | Phase 3 / C4: Project setup, deps, folder structure, integration |
| **scene-builder** | [agents/scene-builder.md](agents/scene-builder.md) | Phase 4: Premium Asset Scene Builder — GLTF models, PBR materials, HDRI lighting |
| **shader-specialist** | [agents/shader-specialist.md](agents/shader-specialist.md) | Custom GLSL, lighting, reflections, post-processing, particles, environment |
| **animation-choreographer** | [agents/animation-choreographer.md](agents/animation-choreographer.md) | Phase 5: OPF Scroll Choreographer — section-pinned scroll, object transitions, text choreography |
| **interaction-builder** | [agents/interaction-builder.md](agents/interaction-builder.md) | Cursor-reactive, drag, hover, transitions, typography, audio |
| **conversion-auditor** | [agents/conversion-auditor.md](agents/conversion-auditor.md) | Phases C1-C3: Site audit, reimagine, classify |
| **conversion-executor** | [agents/conversion-executor.md](agents/conversion-executor.md) | Phases C5-C7: Incremental conversion, regression test, ship |
| **perf-auditor** | [agents/perf-auditor.md](agents/perf-auditor.md) | Phase 6: Performance budgets, auto-quality, GPU tiers, battery |
| **a11y-auditor** | [agents/a11y-auditor.md](agents/a11y-auditor.md) | Phase 7: Reduced motion, aria, keyboard nav, focus indicators |
| **seo-auditor** | [agents/seo-auditor.md](agents/seo-auditor.md) | Phase 7: LCP/CLS/INP, structured data, SSR fallback |
| **deploy-agent** | [agents/deploy-agent.md](agents/deploy-agent.md) | Phase 8: Asset pipeline, CDN, preload hints |
| **maintenance** | [agents/maintenance.md](agents/maintenance.md) | Post-build: Debug, fix, update, swap assets, adjust scroll/shaders on existing sites |

### Reference Documentation (On-Demand)

| Doc | File | Content |
|-----|------|---------|
| **Core Rules** | [docs/core-rules.md](docs/core-rules.md) | All 21 rules — authoritative reference |
| **Advanced Systems** | [docs/advanced-systems.md](docs/advanced-systems.md) | All 14 feature systems — full reference |
| **Conversion Workflow** | [docs/conversion-workflow.md](docs/conversion-workflow.md) | Complete C0-C7 pipeline |

---

## Greenfield Workflow — 8 Phases

Every greenfield project follows this sequence. Each phase has a clear exit gate.

| Phase | Name | Exit Gate | Agent(s) |
|-------|------|-----------|----------|
| 1 | **Discover** | Story doc with audience, key moments, emotional arc | discover-architect |
| 2 | **Architect** | Scene map, camera paths, interaction inventory, quality tiers | discover-architect |
| 3 | **Scaffold** | Running dev server, folder structure, all deps installed | scaffold |
| 4 | **Build Scenes** | Each scene renders at 60fps desktop with placeholder assets | scene-builder[N] + shader-specialist |
| 5 | **Animate** | Scroll triggers, interactions, transitions all wired | animation-choreographer + interaction-builder |
| 6 | **Optimize** | Performance audit passes all budgets | perf-auditor |
| 7 | **Verify** | Accessibility audit clean, CWV green, cross-device tested | a11y-auditor + seo-auditor |
| 8 | **Ship** | Production build deployed, CDN configured, monitoring live | deploy-agent |

### Orchestration — Greenfield

```
Phase 1-2:
  spawn discover-architect
  → outputs: STORY.md, scene map, quality tiers

Phase 3:
  spawn scaffold
  → outputs: running dev server, folder structure

Phase 4 (PARALLEL):
  FOR EACH scene IN scene_map:
    spawn scene-builder (with scene assignment from architect output)
  IF any scene needs custom GLSL/shaders:
    spawn shader-specialist IN PARALLEL
  → wait for ALL scene-builders + shader-specialist to complete

Phase 5 (PARALLEL):
  spawn animation-choreographer (needs scene-builder outputs)
  spawn interaction-builder IN PARALLEL (independent of animation)
  → wait for BOTH to complete

Phase 6:
  spawn perf-auditor
  → must pass all performance budgets before proceeding

Phase 7 (PARALLEL):
  spawn a11y-auditor
  spawn seo-auditor IN PARALLEL
  → wait for BOTH to pass

Phase 8:
  spawn deploy-agent
  → production build deployed
```

---

## Conversion Workflow — 8 Phases

When working with an existing website, follow this conversion pipeline.

| Phase | Name | Exit Gate | Agent(s) |
|-------|------|-----------|----------|
| C0 | **Parse Site** | PARSED-SITE.md with content sections, assets, and story seed | site-parser |
| C1 | **Audit** | Site inventory with 3D candidate map and CWV baseline | conversion-auditor |
| C2 | **Reimagine** | STORY.md with creative vision — new 3D elements designed | conversion-auditor |
| C3 | **Classify** | Each section tagged: real 3D / CSS 3D / parallax / leave alone | conversion-auditor |
| C4 | **Integrate** | R3F + GSAP + Lenis installed without breaking existing build | scaffold (integration mode) |
| C5 | **Convert Incrementally** | One section at a time converted, each verified before next | conversion-executor |
| C6 | **Regression Test** | CWV within 10% of baseline, no broken functionality | conversion-executor + perf-auditor |
| C7 | **Ship** | Production deploy with fallbacks for all converted sections | conversion-executor + deploy-agent |

### Orchestration — Conversion

```
Phase C0 (NEW — only when user provides a URL):
  spawn site-parser (with URL)
  → outputs: PARSED-SITE.md

Phase C1-C3:
  spawn conversion-auditor (single agent — needs creative coherence)
    → IF PARSED-SITE.md exists: use it as starting input (no local source needed)
    → IF no PARSED-SITE.md: read local files as before
  → outputs: AUDIT.md, STORY.md, NEW_ASSETS.md, section classification map

Phase C4:
  spawn scaffold (integration mode — adds deps to existing project)
  → outputs: 3D deps installed, ThreeDOverlay + SmoothScrollProvider wired

Phase C5-C7 (PARALLEL audits):
  spawn conversion-executor (converts sections one at a time)
  spawn perf-auditor IN PARALLEL (regression checks after each section)
  spawn a11y-auditor IN PARALLEL (accessibility verification)
  → when all sections converted and audits pass:
    spawn deploy-agent for production deploy
```

---

## Maintenance Workflow — Diagnose, Fix, Verify

When the project already has a built 3D site and the user wants to debug, fix, or update it. Does NOT run the full build pipeline — uses a targeted loop instead.

### Routing Decision

```
User request arrives
├── Project has NO 3D site yet → Greenfield Workflow (phases 1-8)
├── Project has a traditional site to convert → Conversion Workflow (C0-C7)
└── Project has a BUILT 3D site and user wants to debug/fix/update → Maintenance Workflow
```

### Maintenance Phases

| Phase | Name | Exit Gate | Agent(s) |
|-------|------|-----------|----------|
| M1 | **Diagnose** | Root cause identified with evidence (console logs, screenshots, metrics) | maintenance |
| M2 | **Scope** | Written scope declaration approved by user | maintenance |
| M3 | **Fix** | Code changes applied following build agent rules | maintenance + specialist(s) |
| M4 | **Verify** | No regressions, fix confirmed visually or via metrics | maintenance + perf-auditor |

### Orchestration — Maintenance

```
Phase M1 (Diagnose):
  spawn maintenance
  → outputs: root cause analysis, evidence (screenshots, console logs, metrics)

Phase M2 (Scope):
  maintenance presents scope declaration to user
  → user approves before any code changes

Phase M3 (Fix — delegates to specialists as needed):
  IF shader/GLSL issue:
    spawn shader-specialist IN PARALLEL with maintenance
  IF scroll/animation issue:
    spawn animation-choreographer IN PARALLEL with maintenance
  IF new section needed:
    spawn scene-builder IN PARALLEL with maintenance
  IF interaction/hover/drag issue:
    spawn interaction-builder IN PARALLEL with maintenance
  ELSE:
    maintenance handles directly (model swap, material change, lighting, text)
  → wait for ALL spawned agents to complete

Phase M4 (Verify — PARALLEL):
  spawn perf-auditor (performance regression check)
  spawn a11y-auditor IN PARALLEL (if change affects accessibility)
  maintenance runs visual verification IN PARALLEL
  → ALL must pass
  → IF regression found: loop back to M1 with new evidence
```

---

## Quick Reference Cheat Sheet

| Decision | Answer |
|----------|--------|
| Model format | glTF/GLB only, Draco compressed |
| Texture format | WebP, 1K-2K default, 4K hero only |
| Max post-processing passes | 2 |
| Max realtime lights | 2 per scene |
| Max ambient animations | 1-2 per scene |
| 3D library | Three.js / React Three Fiber |
| Scroll library | GSAP ScrollTrigger + Lenis |
| Text in 3D | troika-three-text / Drei Text |
| GPU detection | detect-gpu |
| Audio policy | User opt-in only |
| Fallback chain | Full 3D -> Light 3D -> CSS 3D -> Static |
| Desktop FPS target | 60 |
| Mobile FPS minimum | 30 |
| Mobile texture memory cap | 150MB |
| Desktop texture memory cap | 500MB |
| Accessibility | prefers-reduced-motion, aria-labels, keyboard nav, focus rings |
| SEO | SSR fallback, structured data, reserved canvas space |

---

## Anti-Patterns — Never Do These

- Ship a 3D site without a fallback path for low-end devices
- Load all 3D assets upfront before showing anything
- Use more than 2 post-processing passes
- Put real Three.js canvases where CSS 3D would suffice
- Forget to dispose geometries/materials/textures on unmount
- Auto-play audio without user consent
- Skip aria-labels on 3D canvas sections
- Use PNG/JPEG textures in production (use WebP)
- Ignore prefers-reduced-motion
- Stack multiple 3D libraries (Three + Babylon + A-Frame)
- Leave performance monitoring out of dev mode
- Hard-code quality settings instead of detecting GPU tier
- Render 3D on the main thread without OffscreenCanvas consideration
- Skip keyboard navigation for interactive 3D elements
- Build literal 3D worlds with procedural primitives (forests, cartoon characters, miniature cities)
- Use cones as trees, boxes as buildings, or spheres as characters
- Use MeshBasicMaterial with flat colors for hero objects (use PBR materials)
- Skip HDRI environment maps (every scene needs ambient lighting from environment)
- Use plain black or flat solid color backgrounds (use gradients)
- Build a continuous camera-path walkthrough instead of section-pinned scroll reveals
- Animate text independently from 3D (text choreography must be synced to scroll progress)

---

## Using Without Sub-Agents (Simple Mode)

For small projects (1-2 scenes, no conversion), you can skip the agent orchestration and work directly. Read the relevant agent files for the rules and patterns you need:

1. Read [agents/discover-architect.md](agents/discover-architect.md) — plan your story and scenes
2. Read [agents/scaffold.md](agents/scaffold.md) — set up the project
3. Read [agents/scene-builder.md](agents/scene-builder.md) — build your scenes following the rules
4. Read [agents/animation-choreographer.md](agents/animation-choreographer.md) — wire scroll and camera
5. Read [agents/perf-auditor.md](agents/perf-auditor.md) + [agents/a11y-auditor.md](agents/a11y-auditor.md) + [agents/seo-auditor.md](agents/seo-auditor.md) — verify
6. Read [agents/deploy-agent.md](agents/deploy-agent.md) — ship

7. Read [agents/maintenance.md](agents/maintenance.md) — debug, fix, and update after build

For the complete rule set, see [docs/core-rules.md](docs/core-rules.md). For all advanced systems, see [docs/advanced-systems.md](docs/advanced-systems.md).
