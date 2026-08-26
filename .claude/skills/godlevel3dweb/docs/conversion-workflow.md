# Conversion Workflow — Full Reference (C0-C7)
> Complete reference for converting existing websites to 3D. All 8 conversion phases (C0-C7) and migration table.

## Conversion Workflow — Transforming Existing Sites to 3D

When working with an existing website, follow this conversion pipeline instead of (or alongside) the greenfield workflow above.

### Conversion Phase Table

| Phase | Name | Exit Gate |
|-------|------|-----------|
| C0 | **Parse Site** | PARSED-SITE.md with content sections, assets, and story seed |
| C1 | **Audit** | Site inventory with 3D candidate map and CWV baseline |
| C2 | **Reimagine** | STORY.md with creative vision — new 3D elements designed for sections that have nothing to convert |
| C3 | **Classify** | Each section tagged: real 3D / CSS 3D / parallax / leave alone |
| C4 | **Integrate** | R3F + GSAP + Lenis installed without breaking existing build |
| C5 | **Convert Incrementally** | One section at a time converted, each verified before next |
| C6 | **Regression Test** | CWV within 10% of baseline, no broken functionality |
| C7 | **Ship** | Production deploy with fallbacks for all converted sections |

<details>
<summary><strong>Phase C0 — Parse Site (extract content from a URL)</strong></summary>

**When to use:** When the user provides a URL instead of (or in addition to) local source code.

**Skip this phase** if the user already has local source code and doesn't need URL-based extraction.

The site-parser agent runs a cheerio-based helper script to extract structured content from the URL. If the site is a JavaScript-rendered SPA (thin content from static HTML), the agent falls back to WebFetch and then browser automation.

**What gets extracted:**
- Site metadata (title, description, OG tags, favicon)
- Navigation structure (menu items and links)
- Content sections (headings, text, images, links, CTAs per section)
- Asset inventory (all images and videos with URLs)
- Tone/vibe keywords (auto-inferred from copy style)
- Story seed (draft emotional arc based on content flow)

**Output:** `PARSED-SITE.md` in the project root — consumed by conversion-auditor (C1) or discover-architect (Phase 1 greenfield).

**Exit gate:** `PARSED-SITE.md` exists with at least 3 content sections identified and a story seed drafted.

</details>

<details>
<summary><strong>Phase C1 — Audit (understand what exists)</strong></summary>

Before touching code, build a full picture of the existing site:

1. **Inventory all sections** — List every page section (hero, features, testimonials, pricing, footer, etc.)
2. **Record current stack** — Framework (React/Next/Vue/vanilla), CSS approach (Tailwind/CSS Modules/styled-components), component library (shadcn/MUI/Chakra/Radix/custom), animation library (AOS/Animate.css/Framer Motion/none)
3. **Baseline Core Web Vitals** — Run Lighthouse and record LCP, CLS, INP, FCP, TTFB. These are your regression targets.
4. **Identify existing animations** — Map all current CSS transitions, keyframe animations, scroll listeners, IntersectionObserver usage
5. **Assess bundle size** — Current JS bundle size determines how much 3D budget you have (aim to keep total under 500KB gzipped)

Output: `AUDIT.md` with section inventory, stack summary, CWV baseline, and bundle budget.

```typescript
// Quick CWV baseline capture script
import { onLCP, onCLS, onINP } from 'web-vitals'

const baseline = {}
onLCP((metric) => baseline.lcp = metric.value)
onCLS((metric) => baseline.cls = metric.value)
onINP((metric) => baseline.inp = metric.value)

// Log after 10s
setTimeout(() => console.table(baseline), 10000)
```

</details>

<details>
<summary><strong>Phase C2 — Reimagine (write the story, invent new 3D elements)</strong></summary>

**This phase is ESSENTIAL.** Most existing websites have nothing that's obviously "3D-ready" — no product models, no interactive demos, just flat text, images, and cards. That's fine. The job is to look at what the site *communicates* and reimagine *how* it communicates it through immersive 3D.

**Do NOT skip this phase.** If the audit found zero 3D candidates, that doesn't mean "nothing to do" — it means "everything needs to be invented."

**Step 1: Extract the site's story from its content**

Read through every page. Understand what the site is about, who it's for, and what emotions it should evoke. Write a `STORY.md` just like the greenfield Discover phase:

```markdown
# STORY.md — Conversion Vision

## What This Site Is About
[Extract from existing copy, About page, product descriptions]

## Who It's For
[Infer from tone, language, pricing, industry]

## Emotional Arc (scroll journey)
- Scene 1 (Hero): [First impression — what should the user FEEL?]
- Scene 2 (Problem/Features): [Build tension or curiosity]
- Scene 3 (Solution/Product): [The payoff — reveal, demo, proof]
- Scene 4 (Social Proof): [Trust and validation]
- Scene 5 (CTA): [Urgency and action]

## Tone Keywords
[e.g., futuristic, warm, premium, playful, clinical, bold]
```

**Step 2: Invent 3D elements that don't exist yet**

For each section, imagine what 3D element would amplify its message. The site doesn't need to *have* 3D assets — you *create* them.

| Existing Section | Current State | 3D Reimagination |
|-----------------|---------------|-------------------|
| Hero with headline + stock photo | Static image, big text | Camera dolly through particle fog, headline floats in 3D space, photo replaced with animated abstract geometry or product model |
| Features grid (3 cards with icons) | Flat cards with SVG icons | Cards have CSS 3D tilt on hover, icons replaced with mini rotating 3D objects or animated Lottie/Rive, scroll-triggered entrance |
| "How it works" steps | Numbered list or timeline | Scroll-driven camera moves through a 3D pipeline/flowchart, each step reveals as user scrolls to it |
| Testimonials carousel | Text cards with avatars | Parallax depth layers, cards float at different Z-depths, subtle ambient float animation |
| Pricing table | Static table/cards | Cards emerge from below with spring physics, hover lifts card in 3D with shadow depth |
| Stats/numbers section | Static "100K+ users" text | 3D counter animation with scroll-triggered number ticker, particles burst on count completion |
| Product screenshot | Flat image | Image placed on a 3D device mockup (laptop/phone) that rotates slightly on scroll, or parallax layers split the UI into depth layers |
| CTA section | Button + background | Particle dissolve transition into the CTA, background becomes a subtle 3D environment |
| About/team section | Photos + bios | Photos have parallax depth, hover reveals 3D card flip with more info |
| Blog/content grid | Thumbnail cards | Masonry grid with scroll-triggered stagger entrance, CSS 3D perspective tilt |

**Step 3: Decide what needs to be BUILT from scratch**

For each invented 3D element, specify what needs to be created:

```markdown
## New Assets to Create

### 3D Models Needed
- [ ] Abstract hero geometry (low-poly crystal/organic blob) — create in code with R3F primitives or noise-deformed icosahedron
- [ ] Product device mockup (laptop frame) — use existing GLB from market or create with CSS 3D transforms
- [ ] Mini feature icons as 3D objects — create programmatically (gear, chart, shield = basic Three.js geometry)

### Shaders Needed
- [ ] Hero background gradient shader (animated noise-based color flow)
- [ ] Glass/frosted card material for floating UI elements

### Particle Systems Needed
- [ ] Hero entrance particles (GPU instanced, fade on scroll)
- [ ] CTA transition dissolve particles

### Animations to Design
- [ ] Camera path for hero → features scroll journey
- [ ] Card entrance choreography (staggered spring physics)
- [ ] Number counter with particle burst
- [ ] Device mockup gentle float + scroll rotation

### Audio (optional)
- [ ] Ambient tone for hero section
- [ ] Subtle whoosh on section transitions
```

**Step 4: Validate the vision is achievable**

Check against performance budgets:
- How many Tier A (real 3D) sections? Must be ≤ 30% of total sections
- Can the invented 3D elements be built with code (R3F primitives, shaders, particles) rather than requiring external 3D models?
- Does the device/audience support this level of 3D? (Check audit results)

**The best 3D conversions don't need external 3D model files at all.** Most wow-factor comes from:
- Programmatic geometry (noise blobs, particle fields, geometric primitives)
- Custom shaders (gradients, holographic, glass)
- CSS 3D transforms (card tilts, parallax layers, perspective)
- Scroll-driven camera choreography through simple scenes
- Spring physics on interactions (hover, click)

Output: Updated `STORY.md` with creative vision + `NEW_ASSETS.md` listing everything that needs to be built.

</details>

<details>
<summary><strong>Phase C3 — Classify (what gets 3D, what doesn't)</strong></summary>

Now that you have both the audit AND the reimagined story, assign a conversion tier to each section. Sections that had nothing to convert now have invented 3D elements from the Reimagine phase.

For each section from the audit, assign a conversion tier:

| Tier | Treatment | When to Use |
|------|-----------|-------------|
| **A: Real 3D** | Full Three.js/R3F canvas | Product viewers, hero with camera movement, interactive demos |
| **B: CSS 3D + Parallax** | CSS transforms + Framer Motion | Feature cards, testimonials, backgrounds, decorative sections |
| **C: Scroll Animation** | GSAP ScrollTrigger only | Text reveals, fade-ins, slide-ins, counter animations |
| **D: Leave Alone** | No changes | Forms, footers, legal pages, dense content sections |

**Decision criteria:**
- Does the user need to rotate/interact with a 3D object? → Tier A
- Would depth/parallax layers make this more engaging? → Tier B
- Would scroll-triggered entrance animations add polish? → Tier C
- Is it functional/content-heavy with no visual storytelling value? → Tier D

**Rule: Never convert more than 30% of sections to Tier A.** Most of the "3D feel" comes from Tier B + C, which are cheaper and more performant.

```
Section Map Example:
  Hero            → A (camera dolly through scene, product float)
  Features Grid   → B (CSS 3D card tilt on hover, parallax layers)
  How It Works    → C (GSAP scroll-triggered step reveals)
  Testimonials    → B (parallax depth layers, subtle float)
  Pricing         → C (counter animation, card entrance)
  CTA             → B (particle background via CSS, parallax)
  Footer          → D (leave alone)
```

</details>

<details>
<summary><strong>Phase C4 — Integrate (add 3D deps without breaking the build)</strong></summary>

**Step 1: Install dependencies incrementally**

```bash
# Start with core — smallest footprint first
npm install three @react-three/fiber

# Verify build still works
npm run build && npm run test

# Add utilities one at a time
npm install @react-three/drei
npm install gsap lenis
npm install detect-gpu

# Only if needed for specific sections
npm install @react-three/postprocessing  # only if Tier A sections need bloom/DOF
npm install simplex-noise               # only if organic motion needed
npm install troika-three-text           # only if 3D text needed
```

**Step 2: Create an isolated 3D layer that coexists with existing components**

```typescript
// src/components/3d/ThreeDOverlay.tsx
// This wraps any existing section with an optional 3D canvas overlay

import { Canvas } from '@react-three/fiber'
import { Suspense } from 'react'
import { useGPUTier } from '@/hooks/useGPUTier'

interface ThreeDOverlayProps {
  children: React.ReactNode          // existing content (passes through)
  scene: React.ReactNode             // 3D scene to overlay
  fallback?: React.ReactNode         // shown while loading or on low GPU
  className?: string
}

export function ThreeDOverlay({ children, scene, fallback, className }: ThreeDOverlayProps) {
  const { tier } = useGPUTier()

  return (
    <div className={`relative ${className}`}>
      {/* Original content stays in the DOM for SEO + accessibility */}
      <div className="relative z-10">{children}</div>

      {/* 3D canvas overlays on top/behind depending on use case */}
      {tier !== 'fallback' ? (
        <div className="absolute inset-0 z-0">
          <Suspense fallback={fallback || null}>
            <Canvas
              dpr={tier === 'ultra' ? 2 : 1}
              gl={{ powerPreference: 'high-performance', alpha: true }}
              style={{ pointerEvents: 'none' }}
            >
              {scene}
            </Canvas>
          </Suspense>
        </div>
      ) : (
        fallback
      )}
    </div>
  )
}
```

**Step 3: Wire Lenis smooth scroll without breaking existing scroll behavior**

```typescript
// src/providers/SmoothScrollProvider.tsx
// Wraps the entire app — existing scroll listeners continue to work

import Lenis from 'lenis'
import { gsap } from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import { useEffect, createContext, useContext } from 'react'

gsap.registerPlugin(ScrollTrigger)

const LenisContext = createContext<Lenis | null>(null)
export const useLenis = () => useContext(LenisContext)

export function SmoothScrollProvider({ children }) {
  const [lenis, setLenis] = useState<Lenis | null>(null)

  useEffect(() => {
    const instance = new Lenis({
      duration: 1.2,
      easing: (t) => Math.min(1, 1.001 - Math.pow(2, -10 * t)),
      smoothWheel: true,
      // CRITICAL: don't break existing anchor links
      syncTouch: false,
    })

    instance.on('scroll', ScrollTrigger.update)
    gsap.ticker.add((time) => instance.raf(time * 1000))
    gsap.ticker.lagSmoothing(0)

    setLenis(instance)
    return () => {
      instance.destroy()
      gsap.ticker.remove(instance.raf)
    }
  }, [])

  return (
    <LenisContext.Provider value={lenis}>
      {children}
    </LenisContext.Provider>
  )
}
```

**Step 4: Verify coexistence with existing component libraries**

```typescript
// shadcn/Radix components work fine alongside R3F canvases
// Key rules:
// 1. Canvas elements use pointerEvents: 'none' for overlays
// 2. Interactive 3D sections use pointerEvents: 'auto' only on the canvas wrapper
// 3. z-index: UI components > 3D canvas (z-10 vs z-0)
// 4. CSS variables from existing design system carry through to 3D wrapper styles

// Example: shadcn Button on top of 3D canvas
function HeroWithButton() {
  return (
    <ThreeDOverlay scene={<HeroParticles />}>
      <div className="flex flex-col items-center justify-center min-h-screen">
        <h1 className="text-6xl font-bold text-white">Your Product</h1>
        <Button size="lg" className="mt-8 z-20 relative">Get Started</Button>
      </div>
    </ThreeDOverlay>
  )
}
```

</details>

<details>
<summary><strong>Phase C5 — Convert Incrementally (one section at a time)</strong></summary>

**Golden rule: convert one section, verify it works on desktop + mobile, then move to the next.**

**Conversion order (safest to riskiest):**
1. Background decorative elements (Tier B/C) — lowest risk, biggest visual impact
2. Hero section (Tier A or B) — high impact, contained scope
3. Feature/product sections (Tier A or B) — moderate risk
4. Page transitions (Tier B) — requires router integration, higher risk

**Replacing existing animations:**

```typescript
// BEFORE: AOS (Animate On Scroll)
// <div data-aos="fade-up" data-aos-duration="1000">

// AFTER: GSAP ScrollTrigger (more control, better performance)
import { gsap } from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import { useEffect, useRef } from 'react'

function useScrollReveal(options = {}) {
  const ref = useRef(null)

  useEffect(() => {
    if (!ref.current) return

    gsap.fromTo(ref.current,
      { opacity: 0, y: 60 },
      {
        opacity: 1,
        y: 0,
        duration: 0.8,
        ease: 'power2.out',
        scrollTrigger: {
          trigger: ref.current,
          start: 'top 85%',
          toggleActions: 'play none none none',
        },
        ...options,
      }
    )

    return () => ScrollTrigger.getAll().forEach(t => t.kill())
  }, [])

  return ref
}

// Usage — drop-in replacement for data-aos="fade-up"
function FeatureCard({ title, description }) {
  const ref = useScrollReveal()
  return (
    <div ref={ref} className="feature-card">
      <h3>{title}</h3>
      <p>{description}</p>
    </div>
  )
}
```

**Adding CSS 3D card tilt to existing components:**

```typescript
// Wrap any existing card component with 3D tilt
function TiltCard({ children, className }) {
  const cardRef = useRef(null)

  const handleMouseMove = (e) => {
    const card = cardRef.current
    const rect = card.getBoundingClientRect()
    const x = (e.clientX - rect.left) / rect.width - 0.5
    const y = (e.clientY - rect.top) / rect.height - 0.5

    card.style.transform = `
      perspective(1000px)
      rotateY(${x * 15}deg)
      rotateX(${-y * 15}deg)
      scale(1.02)
    `
  }

  const handleMouseLeave = () => {
    cardRef.current.style.transform = 'perspective(1000px) rotateY(0) rotateX(0) scale(1)'
  }

  return (
    <div
      ref={cardRef}
      className={`transition-transform duration-300 ${className}`}
      onMouseMove={handleMouseMove}
      onMouseLeave={handleMouseLeave}
      style={{ transformStyle: 'preserve-3d' }}
    >
      {children}
    </div>
  )
}

// Usage — wrap existing shadcn Card
<TiltCard>
  <Card>
    <CardHeader>...</CardHeader>
    <CardContent>...</CardContent>
  </Card>
</TiltCard>
```

**Adding a 3D product viewer to an existing product page:**

```typescript
// Replace static product image with interactive 3D viewer
// Keep the original <img> as fallback

function ProductSection({ product }) {
  const { tier } = useGPUTier()

  return (
    <section className="product-section">
      {tier === 'fallback' || tier === 'low' ? (
        // Original static image preserved for low-end devices
        <img src={product.image} alt={product.name} />
      ) : (
        // 3D viewer for capable devices
        <div
          role="img"
          aria-label={`Interactive 3D view of ${product.name}`}
          className="aspect-square"
        >
          <Canvas camera={{ position: [0, 0, 5], fov: 45 }}>
            <OrbitControls enablePan={false} enableDamping dampingFactor={0.05} />
            <Environment preset="studio" />
            <Suspense fallback={null}>
              <ProductModel url={product.modelUrl} />
            </Suspense>
          </Canvas>
          <p className="sr-only">{product.description}</p>
        </div>
      )}
    </section>
  )
}
```

</details>

<details>
<summary><strong>Phase C6 — Regression Test (don't break what works)</strong></summary>

After each converted section, run this checklist:

**Core Web Vitals regression check:**
```bash
# Run Lighthouse CI against baseline
npx lhci autorun --config=lighthouserc.json

# Acceptable regression thresholds:
# LCP: within +500ms of baseline (ideally same or better)
# CLS: within +0.05 of baseline
# INP: within +50ms of baseline
# Bundle size: within +100KB gzipped of baseline
```

**Functional regression checklist:**
- [ ] All existing navigation works (links, buttons, routing)
- [ ] Forms still submit correctly
- [ ] Existing animations that weren't replaced still work
- [ ] Mobile touch targets still respond (3D canvas doesn't steal events)
- [ ] Scroll position restoration on back/forward navigation works
- [ ] Dark/light mode toggle still works (if exists)
- [ ] Existing third-party integrations (analytics, chat widgets) unaffected

**3D-specific checks:**
- [ ] GPU fallback renders acceptable static content on low-end
- [ ] prefers-reduced-motion shows non-animated version
- [ ] No memory leaks (check Chrome DevTools Memory tab after 60s of scrolling)
- [ ] Canvas dispose runs on page navigation (no zombie canvases)

**Bundle size monitoring:**

```typescript
// vite.config.ts — add bundle analysis
import { visualizer } from 'rollup-plugin-visualizer'

export default defineConfig({
  plugins: [
    visualizer({
      filename: 'bundle-analysis.html',
      gzipSize: true,
      brotliSize: true,
    }),
  ],
})

// After build, check that three.js chunk is tree-shaken:
// - three.js core: ~150KB gzipped (acceptable)
// - three.js full: ~600KB gzipped (NOT acceptable — you're importing too much)
// Use: import { Scene, Mesh } from 'three' — not: import * as THREE from 'three'
```

</details>

<details>
<summary><strong>Phase C7 — Ship (deploy with safety nets)</strong></summary>

**Feature flag the 3D layer for safe rollout:**

```typescript
// Use a feature flag to enable/disable 3D globally
const ENABLE_3D = process.env.NEXT_PUBLIC_ENABLE_3D !== 'false'

function ConditionalThreeD({ scene, fallback, children }) {
  if (!ENABLE_3D) return <>{children}</>
  return <ThreeDOverlay scene={scene} fallback={fallback}>{children}</ThreeDOverlay>
}
```

**Rollout strategy:**
1. Deploy with `ENABLE_3D=false` — verify no regressions from deps alone
2. Enable for internal team — smoke test on real devices
3. Enable for 10% of traffic — monitor CWV in RUM (Real User Monitoring)
4. If CWV stays green, roll to 100%
5. Keep the feature flag in place for 2 weeks as a kill switch

</details>

### Migration Reference — Common Animation Library Replacements

| Existing | Replacement | Notes |
|----------|-------------|-------|
| AOS (Animate On Scroll) | GSAP ScrollTrigger | More control, better performance, no layout shift |
| Animate.css | GSAP + CSS custom properties | GSAP handles timing, CSS handles the visual |
| Vanilla CSS transitions on scroll | GSAP ScrollTrigger | Replace IntersectionObserver + classList toggle |
| jQuery animations | GSAP | Drop jQuery entirely |
| Framer Motion (keep it) | Framer Motion + GSAP ScrollTrigger | FM for component transitions, GSAP for scroll |
| Lottie animations | Keep Lottie OR replace with R3F | Lottie is fine for 2D illustrations |
| CSS parallax (`background-attachment: fixed`) | Lenis + GSAP + CSS transforms | Much smoother, mobile-compatible |
