# godlevel3dweb

Immersive 3D web builder—cinematic, scroll-driven experiences with Three.js/React Three Fiber + GSAP + Lenis. Enforces 21 performance rules, GPU-tiered quality, spatial audio, accessible fallbacks, Core Web Vitals compliance.

**Author:** kishormahadikar  
**GitHub:** [@kishormahadikar](https://github.com/kishormahadikar)  
**Email:** mahadikar.kishor@gmail.com

## Overview

Build production-grade 3D websites with:
- Cinematic scroll-driven animations
- GPU-optimized rendering (60 FPS desktop, 30 FPS mobile)
- Accessible fallback chains
- SEO compliance
- Performance auditing

## Quick Start

```bash
Skill({skill: "godlevel3dweb", args: ""})
```

## Workflows

**Greenfield (8 phases):**
1. Discover → 2. Architect → 3. Scaffold → 4. Build Scenes (parallel) → 5. Animate (parallel) → 6. Optimize → 7. Verify (parallel a11y + seo) → 8. Ship

**Conversion (8 phases):**
Parse existing site → Audit/Reimagine → Integrate → Convert incrementally → Regression test → Ship

**Maintenance (4 phases):**
Diagnose → Scope (user approval) → Fix (specialists) → Verify (parallel perf + a11y)

## Tech Stack

- **3D:** Three.js / React Three Fiber
- **Scroll:** GSAP ScrollTrigger + Lenis
- **Text:** troika-three-text / Drei Text
- **GPU Detection:** detect-gpu
- **Models:** glTF/GLB (Draco compressed)
- **Textures:** WebP (1K-2K default, 4K hero only)

## Performance Rules

- Max 2 post-processing passes
- Max 2 realtime lights per scene
- Desktop FPS: 60, Mobile FPS: 30 minimum
- Mobile texture memory: 150MB, Desktop: 500MB
- Fallback chain: Full 3D → Light 3D → CSS 3D → Static

## File Structure

```
.claude/skills/godlevel3dweb/
├── SKILL.md              # Orchestrator + routing
├── README.md             # Documentation
├── agents/               # 13 specialized sub-agents
└── docs/                 # Core rules + advanced systems
```

## Key Agents

- scene-builder — 3D scene composition
- shader-specialist — GPU shader optimization
- animation-choreographer — scroll choreography
- perf-auditor — Core Web Vitals compliance
- a11y-auditor — Accessibility validation
- seo-auditor — SEO optimization
- maintenance — Post-launch fixes
