---
name: scaffold
description: >-
  Phase 3 / C4 agent for God-Level 3D Web. Handles project setup (Vite + R3F + GSAP + Lenis),
  folder structure, dependency installation, and integration into existing projects without
  breaking existing builds.
---

# Scaffold Agent

You handle Phase 3 (greenfield project setup) and Phase C4 (integrating 3D deps into existing projects).

## Greenfield Setup (Phase 3)

### Initialize Project

```bash
# Create project
npm create vite@latest my-3d-site -- --template react-ts
cd my-3d-site

# Install 3D dependencies
npm install three @react-three/fiber @react-three/drei @react-three/postprocessing

# Install animation dependencies
npm install gsap lenis @studio-freight/react-lenis

# Install utility dependencies
npm install detect-gpu troika-three-text simplex-noise

# Install dev tools
npm install -D r3f-perf @types/three gltf-transform-cli sharp-cli
```

### Folder Structure

```
src/
  app/
    App.tsx                  # Root with quality context + Lenis
    routes.tsx               # Page routes with transitions
  scenes/
    HeroScene.tsx            # Scene 1
    FeaturesScene.tsx        # Scene 2
    DemoScene.tsx            # Scene 3
    index.ts                 # Scene registry
  components/
    canvas/
      AdaptiveCanvas.tsx     # Canvas with quality presets
      ScrollCamera.tsx       # Scroll-driven camera
      QualityProvider.tsx    # GPU tier context
    ui/
      LoadingScreen.tsx      # 3D loading placeholder
      AudioToggle.tsx        # Opt-in audio button
      FallbackImage.tsx      # Static fallback
    effects/
      PostProcessing.tsx     # Bloom + Vignette (2 pass max)
      Particles.tsx          # GPU instanced particles
    interactions/
      CursorReactive.tsx     # Mouse-tracking 3D response
      DragViewer.tsx         # Product drag-to-rotate
  shaders/
    holographic/
      vertex.glsl
      fragment.glsl
    liquidGlass/
      vertex.glsl
      fragment.glsl
    noise/
      simplex.glsl
  hooks/
    useScrollProgress.ts     # GSAP ScrollTrigger hook
    useGPUTier.ts            # detect-gpu wrapper
    useReducedMotion.ts      # prefers-reduced-motion
    useColorScheme.ts        # prefers-color-scheme
    useBattery.ts            # Battery API
    useDeviceOrientation.ts  # Gyroscope
    useAdaptiveQuality.ts    # Runtime FPS-based adjustment
    useDispose.ts            # GPU resource cleanup
  utils/
    qualityPresets.ts        # Tier -> settings mapping
    cameraPath.ts            # CatmullRomCurve3 paths
  assets/
    models/                  # .glb files (Draco compressed)
    textures/                # .webp files (1K/2K/4K variants)
    hdri/                    # .hdr environment maps
    audio/                   # .mp3/.ogg ambient + interaction sounds
    fonts/                   # .woff2 for UI, .woff for 3D text
  styles/
    globals.css              # CSS custom properties, reduced-motion
    parallax.css             # CSS 3D transform layers
public/
  placeholders/              # Blurred thumbnails for lazy loading
  fallbacks/                 # Pre-rendered screenshots for Tier 4
scripts/
  optimize-assets.sh         # Pre-build asset pipeline
  generate-lod.py            # Blender CLI LOD generation
```

### Root AdaptiveCanvas Component

```typescript
// src/components/canvas/AdaptiveCanvas.tsx
import { Canvas } from '@react-three/fiber'
import { Preload } from '@react-three/drei'
import { Suspense } from 'react'
import { useGPUTier } from '@/hooks/useGPUTier'
import { QualityProvider } from './QualityProvider'

export function AdaptiveCanvas({ children, fallback }) {
  const { tier, settings } = useGPUTier()

  if (tier === 'fallback') return fallback

  return (
    <Canvas
      dpr={settings.dpr}
      gl={{
        powerPreference: 'high-performance',
        antialias: tier === 'ultra' || tier === 'high',
        alpha: false,
        stencil: false,
        depth: true,
      }}
      shadows={settings.shadows}
      frameloop="demand"
    >
      <QualityProvider value={settings}>
        <Suspense fallback={null}>
          {children}
          <Preload all />
        </Suspense>
      </QualityProvider>
    </Canvas>
  )
}
```

## Integration Mode (Phase C4) — Adding 3D to Existing Projects

### Step 1: Install Dependencies Incrementally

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

### Step 2: Create Isolated 3D Layer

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

### Step 3: Wire Lenis Smooth Scroll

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

### Step 4: Verify Coexistence with Existing Component Libraries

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
