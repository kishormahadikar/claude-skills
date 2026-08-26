# The 21 Core Rules — Full Reference
> Complete authoritative reference for all 21 rules. Individual agents carry domain-specific rules; this file has everything.

## The 21 Core Rules

These rules are non-negotiable. Every 3D element on every page must comply.

### Rule Category 1: Geometry

<details>
<summary><strong>Rules 1-2 — Low poly + GPU instancing</strong></summary>

**Rule 1: Low-Poly + Normal Maps**
Use low-polygon meshes with normal maps baked from high-poly originals for architectural, hard-surface, and stylized objects. For organic/close-up models, keep the detail — normal maps won't save you there. Target polygon counts:
- Hero objects: 5K-15K triangles max
- Background objects: 500-2K triangles
- Particle instances: 4-50 triangles each

```typescript
// Bake high-poly detail into normal map, use on low-poly mesh
import { useGLTF, useTexture } from '@react-three/drei'

function OptimizedModel() {
  const { nodes } = useGLTF('/models/hero-lowpoly.glb')
  const normalMap = useTexture('/textures/hero-normal.webp')

  return (
    <mesh geometry={nodes.Hero.geometry}>
      <meshStandardMaterial
        map={nodes.Hero.material.map}
        normalMap={normalMap}
        normalScale={[1, 1]}
      />
    </mesh>
  )
}
```

**Rule 2: GPU Instancing**
When rendering 10+ identical or similar objects (particles, trees, UI elements, crowds), use instanced meshes. Massive performance win for free.

```typescript
import { Instances, Instance } from '@react-three/drei'

function Forest({ trees }) {
  return (
    <Instances limit={1000} range={1000}>
      <boxGeometry args={[0.5, 2, 0.5]} />
      <meshStandardMaterial color="green" />
      {trees.map((tree, i) => (
        <Instance
          key={i}
          position={tree.position}
          scale={tree.scale}
          rotation={tree.rotation}
        />
      ))}
    </Instances>
  )
}
```

</details>

### Rule Category 2: Textures

<details>
<summary><strong>Rules 3-4 — WebP compression and sizing</strong></summary>

**Rule 3: WebP Compression**
Compress all textures to `.webp`. No visible difference, half the size. No PNG or JPEG textures in production.

```bash
# Convert textures to WebP during build
npx sharp-cli --input textures/*.png --output textures/ --format webp --quality 80
```

**Rule 4: Appropriate Sizing**
Size textures to what's actually needed:
- Default textures: 1024x1024 or 2048x2048
- Hero element textures only: up to 4096x4096
- Background/ambient textures: 512x512
- Mobile override: halve all sizes (detect via GPU tier)

```typescript
// Load texture size based on GPU tier
function useAdaptiveTexture(basePath: string, tier: 'ultra' | 'high' | 'medium' | 'low') {
  const suffix = tier === 'ultra' || tier === 'high' ? '2k' : '1k'
  return useTexture(`${basePath}-${suffix}.webp`)
}
```

</details>

### Rule Category 3: Loading

<details>
<summary><strong>Rules 5-6 — Lazy loading and LOD</strong></summary>

**Rule 5: Lazy Load 3D Scenes with Placeholders**
Never block initial page render with 3D assets. Show a lightweight placeholder (blurred screenshot, CSS shimmer, or low-res preview) until the user scrolls to it or interacts.

```tsx
import { Suspense, lazy } from 'react'

const HeroScene = lazy(() => import('./scenes/HeroScene'))

function Hero() {
  return (
    <div className="hero-container" style={{ minHeight: '100vh' }}>
      <Suspense fallback={<HeroPlaceholder />}>
        <HeroScene />
      </Suspense>
    </div>
  )
}

function HeroPlaceholder() {
  return (
    <div className="hero-placeholder">
      <img src="/placeholders/hero-blur.webp" alt="Loading 3D scene" />
      <div className="loading-spinner" aria-label="Loading 3D content" />
    </div>
  )
}
```

**Rule 6: Level of Detail (LOD)**
Use LOD — high detail when close to camera, simplified meshes when far. By definition invisible to the user. Implement at least 3 LOD levels for complex models.

```typescript
import { Detailed } from '@react-three/drei'

function ProductModel() {
  return (
    <Detailed distances={[0, 25, 50]}>
      <HighDetailProduct />   {/* < 25 units away */}
      <MediumDetailProduct /> {/* 25-50 units */}
      <LowDetailProduct />   {/* > 50 units */}
    </Detailed>
  )
}
```

</details>

### Rule Category 4: Lighting

<details>
<summary><strong>Rules 7-8 — Baked static lighting, realtime for dynamic only</strong></summary>

**Rule 7: Bake Static Lighting**
Bake lighting wherever the scene is static. Baked lighting actually looks better than cheap realtime lighting — you get global illumination, soft shadows, and bounce light for free at runtime. Use tools like Blender Cycles or Lightmap HDR Light Studio.

```typescript
function BakedScene() {
  const lightmap = useTexture('/lightmaps/scene-lightmap.webp')
  const { nodes } = useGLTF('/models/scene-baked.glb')

  return (
    <mesh geometry={nodes.Room.geometry}>
      <meshBasicMaterial
        map={nodes.Room.material.map}
        lightMap={lightmap}
        lightMapIntensity={1.5}
      />
    </mesh>
  )
}
```

**Rule 8: Realtime Lighting — Dynamic Elements Only**
Reserve realtime lighting only for dynamic/interactive elements that need it. Limit to max 2 realtime lights per scene. Use `meshBasicMaterial` or `meshStandardMaterial` with `envMap` for everything else.

```typescript
// Only the interactive product gets a realtime light
<spotLight
  position={[5, 5, 5]}
  angle={0.3}
  penumbra={0.5}
  intensity={1}
  castShadow
  shadow-mapSize={[512, 512]}
  target={productRef.current}
/>
```

</details>

### Rule Category 5: Reflections & Effects

<details>
<summary><strong>Rules 9-10 — Intentional reflections, capped post-processing</strong></summary>

**Rule 9: Intentional Reflections — Hero Elements Only**
Use reflections and transparency intentionally — don't blanket remove them, they're often the wow factor. Rule: if it's a hero element or a key material (glass, water, metal), keep it. If it's background filler, skip it.

```typescript
import { MeshReflectorMaterial } from '@react-three/drei'

function HeroFloor() {
  return (
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.5, 0]}>
      <planeGeometry args={[50, 50]} />
      <MeshReflectorMaterial
        blur={[300, 100]}
        resolution={1024}
        mixBlur={1}
        mixStrength={40}
        roughness={1}
        depthScale={1.2}
        color="#101010"
        metalness={0.5}
      />
    </mesh>
  )
}
```

**Rule 10: Cap Post-Processing at 2 Passes**
Each extra pass stacks up fast. Pick the two that give the most visual impact (e.g., bloom + vignette, or tone mapping + chromatic aberration).

```typescript
import { EffectComposer, Bloom, Vignette } from '@react-three/postprocessing'

function PostEffects() {
  return (
    <EffectComposer>
      <Bloom luminanceThreshold={0.9} luminanceSmoothing={0.025} intensity={0.5} />
      <Vignette offset={0.5} darkness={0.5} />
      {/* NO MORE EFFECTS — 2 pass limit */}
    </EffectComposer>
  )
}
```

</details>

### Rule Category 6: Animation

<details>
<summary><strong>Rules 11-13 — Ambient loops, trigger-based, background FPS</strong></summary>

**Rule 11: 1-2 Ambient Animation Loops**
Allow 1-2 ambient loops per scene (floating particles, slow rotation, subtle breathing motion) — this is what makes 3D sites feel alive.

```typescript
function AmbientFloat({ children }) {
  const ref = useRef()
  useFrame((state) => {
    ref.current.position.y = Math.sin(state.clock.elapsedTime * 0.5) * 0.1
    ref.current.rotation.y = state.clock.elapsedTime * 0.05
  })
  return <group ref={ref}>{children}</group>
}
```

**Rule 12: Trigger-Based Motion**
Use trigger-based motion (hover, scroll, click) for everything else. No significant auto-playing animations.

**Rule 13: Lower FPS for Background Animations**
Lower frame rate for background/non-focal animations. Hero element stays at 60fps.

```typescript
function BackgroundParticles() {
  const lastUpdate = useRef(0)
  useFrame((state) => {
    // Update at ~20fps instead of 60fps
    if (state.clock.elapsedTime - lastUpdate.current < 0.05) return
    lastUpdate.current = state.clock.elapsedTime
    // ... particle update logic
  })
}
```

</details>

### Rule Category 7: 3D File Optimization

<details>
<summary><strong>Rules 14-15 — glTF/GLB format, Draco compression</strong></summary>

**Rule 14: glTF/GLB Format Only**
Use glTF / GLB format — industry standard, smallest footprint, widest support. No OBJ, FBX, or other formats in production.

**Rule 15: Draco Compression**
Apply Draco compression to all mesh data. Cuts file size dramatically with zero visual loss.

```bash
# Optimize with gltf-transform
npx gltf-transform draco input.glb output.glb
npx gltf-transform resize output.glb output.glb --width 2048 --height 2048
npx gltf-transform dedup output.glb output.glb
```

```typescript
// Load Draco-compressed models — Drei auto-configures DRACOLoader
import { useGLTF } from '@react-three/drei'
useGLTF.preload('/models/hero.glb')

function HeroModel() {
  const { scene } = useGLTF('/models/hero.glb')
  return <primitive object={scene} />
}
```

</details>

### Rule Category 8: Fake 3D

<details>
<summary><strong>Rules 16-17 — CSS 3D + parallax, real 3D only where needed</strong></summary>

**Rule 16: CSS 3D Transforms + Parallax Where Interaction Isn't Needed**
Use CSS 3D transforms, parallax, and sprite sheets for hero sections, backgrounds, and decorative elements where the user won't rotate or interact.

```css
.parallax-container {
  perspective: 1000px;
  overflow: hidden;
}

.parallax-layer-back {
  transform: translateZ(-200px) scale(1.2);
}

.parallax-layer-mid {
  transform: translateZ(-100px) scale(1.1);
}

.parallax-layer-front {
  transform: translateZ(0);
}
```

```typescript
// Framer Motion parallax on scroll
import { motion, useScroll, useTransform } from 'framer-motion'

function ParallaxSection() {
  const { scrollYProgress } = useScroll()
  const y1 = useTransform(scrollYProgress, [0, 1], [0, -200])
  const y2 = useTransform(scrollYProgress, [0, 1], [0, -100])

  return (
    <section className="parallax-container">
      <motion.div style={{ y: y1 }} className="layer-back" />
      <motion.div style={{ y: y2 }} className="layer-front" />
    </section>
  )
}
```

**Rule 17: Real 3D Only Where Interaction Is Required**
Use real 3D only where interaction is required — product viewers, configurators, explorable scenes. All other "3D-looking" sections must use CSS.

</details>

### Rule Category 9: Memory & Performance

<details>
<summary><strong>Rules 18-19 — Dispose resources, OffscreenCanvas/Workers</strong></summary>

**Rule 18: Dispose All Unused Geometries, Materials, and Textures**
Three.js leaks memory aggressively if you don't — this is the #1 cause of 3D web pages crashing on mobile. Explicitly dispose GPU resources when scenes unmount or objects leave the viewport.

```typescript
import { useEffect } from 'react'

function useDispose(ref) {
  useEffect(() => {
    return () => {
      if (!ref.current) return
      ref.current.traverse((child) => {
        if (child.isMesh) {
          child.geometry.dispose()
          if (Array.isArray(child.material)) {
            child.material.forEach(m => {
              Object.values(m).forEach(v => {
                if (v?.dispose) v.dispose()
              })
              m.dispose()
            })
          } else {
            Object.values(child.material).forEach(v => {
              if (v?.dispose) v.dispose()
            })
            child.material.dispose()
          }
        }
      })
    }
  }, [])
}
```

**Rule 19: OffscreenCanvas / Web Workers**
Use OffscreenCanvas / Web Workers to keep 3D rendering off the main thread so UI stays responsive (scrolling, clicks, inputs never lag).

```typescript
// R3F supports OffscreenCanvas natively via frameloop
<Canvas
  frameloop="demand"
  gl={{ powerPreference: 'high-performance', antialias: false }}
  dpr={[1, 2]}
>
```

</details>

### Rule Category 10: Libraries

<details>
<summary><strong>Rule 20 — Three.js or React Three Fiber preferred</strong></summary>

**Rule 20: Prefer Three.js or React Three Fiber**
Don't stack multiple 3D libraries or unnecessary plugins.
- **React projects**: React Three Fiber + Drei + react-three/postprocessing
- **Vanilla JS**: Three.js directly
- Never use Babylon.js, PlayCanvas, or A-Frame unless the project explicitly requires them
- Supplement with: GSAP (animation), Lenis (smooth scroll), detect-gpu (GPU tier), troika-three-text (3D text)

Core dependency stack:
```json
{
  "@react-three/fiber": "^8.x",
  "@react-three/drei": "^9.x",
  "@react-three/postprocessing": "^2.x",
  "three": "^0.170.x",
  "gsap": "^3.12.x",
  "lenis": "^1.x",
  "@studio-freight/react-lenis": "^0.x",
  "detect-gpu": "^5.x",
  "troika-three-text": "^0.x"
}
```

</details>

### Rule Category 11: Fallback Strategy

<details>
<summary><strong>Rule 21 — Graceful degradation chain</strong></summary>

**Rule 21: Graceful Degradation**
Define a graceful degradation path based on device capability. Never show a broken or frozen scene on low-end devices.

```
Tier 1 (Ultra/High GPU): Full 3D — all shaders, reflections, particles, post-processing
Tier 2 (Medium GPU):     Lightweight 3D — reduced polygons, no reflections, 1 post-pass
Tier 3 (Low GPU):        CSS 3D — parallax transforms, animated SVGs, no WebGL
Tier 4 (No GPU / SSR):   Static images — pre-rendered screenshots of 3D scenes
```

```typescript
import { getGPUTier } from 'detect-gpu'

async function getQualityPreset(): Promise<'ultra' | 'high' | 'medium' | 'low' | 'fallback'> {
  const gpuTier = await getGPUTier()

  // Also check battery
  let lowBattery = false
  if ('getBattery' in navigator) {
    const battery = await (navigator as any).getBattery()
    lowBattery = battery.level < 0.2 && !battery.charging
  }

  if (lowBattery) return 'low'

  switch (gpuTier.tier) {
    case 3: return 'ultra'
    case 2: return 'high'
    case 1: return 'medium'
    default: return 'low'
  }
}

// Usage in app root
function App() {
  const [quality, setQuality] = useState<QualityPreset>('medium')

  useEffect(() => {
    getQualityPreset().then(setQuality)
  }, [])

  if (quality === 'fallback') return <StaticFallback />
  if (quality === 'low') return <CSS3DVersion />

  return (
    <Canvas>
      <QualityContext.Provider value={quality}>
        <Scene />
      </QualityContext.Provider>
    </Canvas>
  )
}
```

</details>

### Rule Category 12: Asset Quality

<details>
<summary><strong>Rules 22-23 — Never literal primitives, GLTF first</strong></summary>

**Rule 22: Never Literal Primitives**
NEVER build real-world objects from raw Three.js geometry. No cones as trees, no boxes as buildings, no spheres as heads, no cylinders as people. Procedural primitives pretending to be real objects always look childish and amateurish.

Every visible hero 3D object must be either:
- A GLTF model sourced from curated CDNs (pmndrs market, Sketchfab, Poly Haven)
- An intentionally elegant abstract shape (glass panel, metallic torus, gradient icosahedron) that looks premium BECAUSE it's minimal

Acceptable procedural geometry:
- Particles (small spheres, points)
- UI elements (rounded rectangles, rings, planes)
- Abstract decorative shapes (torus, icosahedron, custom geometry with noise displacement)
- Ground planes, fog volumes, environment spheres

NOT acceptable:
- Cones as trees
- Boxes as buildings
- Spheres as heads/characters
- Cylinders as trunks/poles
- Stacked primitives pretending to be real objects

**Rule 23: GLTF First**
Always attempt to source a professional GLTF model before falling back to procedural geometry. Sourcing priority:

1. **pmndrs market** (market.pmnd.rs) — R3F-optimized, most reliable
2. **Sketchfab** (sketchfab.com) — massive library, CC license filter
3. **Poly Haven** (polyhaven.com) — CC0 licensed
4. **Three.js example models** — guaranteed available
5. **Fallback**: Premium abstract geometry with glass/metal materials — NOT flat-colored primitives

All GLTF models must be:
- Draco compressed (`npx gltf-transform draco`)
- Deduplicated (`npx gltf-transform dedup`)
- Pruned (`npx gltf-transform prune`)
- Loaded with `useGLTF` from `@react-three/drei`
- Preloaded for hero objects (`useGLTF.preload()`)

</details>
