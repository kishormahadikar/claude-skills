# Advanced Feature Systems — Full Reference
> Complete reference for all 14 advanced systems. Individual agents carry domain-specific systems; this file has everything.

---

## Advanced Feature Systems

### 1. Cinematic Scroll Architecture

<details>
<summary><strong>GSAP ScrollTrigger + Lenis — camera choreography, scroll-linked audio, velocity effects</strong></summary>

**Foundation**: GSAP ScrollTrigger handles scroll-to-animation mapping. Lenis provides butter-smooth scrolling. Together they create a cinematic scroll experience.

**Setup — Lenis + GSAP integration:**

```typescript
import Lenis from 'lenis'
import { gsap } from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import { useEffect } from 'react'

gsap.registerPlugin(ScrollTrigger)

function useLenisScroll() {
  useEffect(() => {
    const lenis = new Lenis({
      duration: 1.2,
      easing: (t) => Math.min(1, 1.001 - Math.pow(2, -10 * t)),
      orientation: 'vertical',
      smoothWheel: true,
    })

    // Sync Lenis with GSAP ScrollTrigger
    lenis.on('scroll', ScrollTrigger.update)
    gsap.ticker.add((time) => lenis.raf(time * 1000))
    gsap.ticker.lagSmoothing(0)

    return () => {
      lenis.destroy()
      gsap.ticker.remove(lenis.raf)
    }
  }, [])
}
```

**Scene-Based Storytelling — each viewport = a scene:**

```typescript
function useSceneTimeline(sceneRef, onProgress) {
  useEffect(() => {
    const tl = gsap.timeline({
      scrollTrigger: {
        trigger: sceneRef.current,
        start: 'top top',
        end: 'bottom bottom',
        scrub: 1,
        pin: true,
        onUpdate: (self) => onProgress(self.progress),
      },
    })
    return () => tl.kill()
  }, [])
}
```

**Camera Path Choreography — camera moves through 3D space as user scrolls:**

```typescript
import { CatmullRomCurve3, Vector3 } from 'three'

const cameraPath = new CatmullRomCurve3([
  new Vector3(0, 5, 20),   // Start: wide establishing shot
  new Vector3(-5, 3, 10),  // Act 1: approach from left
  new Vector3(0, 1, 5),    // Act 2: close-up
  new Vector3(5, 2, 0),    // Act 3: orbit right
  new Vector3(0, 10, -5),  // Finale: pull back and up
])

function ScrollCamera({ progress }) {
  const cameraRef = useRef()

  useFrame(() => {
    if (!cameraRef.current) return
    const point = cameraPath.getPoint(progress)
    const lookAt = cameraPath.getPoint(Math.min(progress + 0.01, 1))
    cameraRef.current.position.copy(point)
    cameraRef.current.lookAt(lookAt)
  })

  return <PerspectiveCamera ref={cameraRef} makeDefault fov={50} />
}
```

**Scroll Velocity Effects — faster scroll = motion blur, particles speed up:**

```typescript
function useScrollVelocity() {
  const velocity = useRef(0)

  useEffect(() => {
    const lenis = /* get lenis instance */
    lenis.on('scroll', ({ velocity: v }) => {
      velocity.current = Math.abs(v)
    })
  }, [])

  return velocity
}

// Use velocity to drive effects
function VelocityParticles() {
  const velocity = useScrollVelocity()

  useFrame(() => {
    // Speed up particles based on scroll velocity
    const speed = THREE.MathUtils.lerp(0.01, 0.1, Math.min(velocity.current / 5, 1))
    // Apply to particle system...
  })
}
```

</details>

### 2. Shader & Visual Effects System

<details>
<summary><strong>Custom GLSL shaders, screen-space effects, particles, noise, color grading</strong></summary>

**Custom GLSL Materials — holographic, liquid glass, iridescent:**

```glsl
// Holographic shader — vertex
varying vec3 vNormal;
varying vec3 vViewPosition;
varying vec2 vUv;

void main() {
  vUv = uv;
  vNormal = normalize(normalMatrix * normal);
  vec4 mvPosition = modelViewMatrix * vec4(position, 1.0);
  vViewPosition = -mvPosition.xyz;
  gl_Position = projectionMatrix * mvPosition;
}
```

```glsl
// Holographic shader — fragment
uniform float uTime;
uniform float uIntensity;
varying vec3 vNormal;
varying vec3 vViewPosition;
varying vec2 vUv;

void main() {
  vec3 viewDir = normalize(vViewPosition);
  float fresnel = pow(1.0 - abs(dot(viewDir, vNormal)), 3.0);

  // Rainbow iridescence based on view angle
  vec3 color = vec3(
    sin(fresnel * 6.28 + uTime) * 0.5 + 0.5,
    sin(fresnel * 6.28 + uTime + 2.094) * 0.5 + 0.5,
    sin(fresnel * 6.28 + uTime + 4.189) * 0.5 + 0.5
  );

  // Scanline effect
  float scanline = sin(vUv.y * 200.0 + uTime * 2.0) * 0.05;

  gl_FragColor = vec4(color * (fresnel * uIntensity + 0.2) + scanline, 0.8);
}
```

```typescript
// Using custom shader in R3F
function HolographicMaterial() {
  const materialRef = useRef()
  useFrame((state) => {
    materialRef.current.uniforms.uTime.value = state.clock.elapsedTime
  })

  return (
    <shaderMaterial
      ref={materialRef}
      vertexShader={holographicVertex}
      fragmentShader={holographicFragment}
      uniforms={{
        uTime: { value: 0 },
        uIntensity: { value: 1.5 },
      }}
      transparent
    />
  )
}
```

**GPU-Accelerated Particles via Instanced Meshes:**

```typescript
function GPUParticles({ count = 5000 }) {
  const meshRef = useRef()
  const dummy = useMemo(() => new THREE.Object3D(), [])
  const particles = useMemo(() => {
    return Array.from({ length: count }, () => ({
      position: [
        (Math.random() - 0.5) * 20,
        (Math.random() - 0.5) * 20,
        (Math.random() - 0.5) * 20,
      ],
      speed: Math.random() * 0.02 + 0.005,
      offset: Math.random() * Math.PI * 2,
    }))
  }, [count])

  useFrame((state) => {
    particles.forEach((p, i) => {
      const t = state.clock.elapsedTime * p.speed + p.offset
      dummy.position.set(
        p.position[0] + Math.sin(t) * 0.5,
        p.position[1] + Math.cos(t * 0.7) * 0.3,
        p.position[2] + Math.sin(t * 0.5) * 0.4
      )
      dummy.updateMatrix()
      meshRef.current.setMatrixAt(i, dummy.matrix)
    })
    meshRef.current.instanceMatrix.needsUpdate = true
  })

  return (
    <instancedMesh ref={meshRef} args={[null, null, count]}>
      <sphereGeometry args={[0.02, 4, 4]} />
      <meshBasicMaterial color="#ffffff" transparent opacity={0.6} />
    </instancedMesh>
  )
}
```

**Noise-Based Organic Motion (Simplex):**

```typescript
import { createNoise3D } from 'simplex-noise'

const noise3D = createNoise3D()

function OrganicBlob() {
  const meshRef = useRef()
  const originalPositions = useRef(null)

  useFrame((state) => {
    const geo = meshRef.current.geometry
    if (!originalPositions.current) {
      originalPositions.current = geo.attributes.position.array.slice()
    }
    const positions = geo.attributes.position.array
    const orig = originalPositions.current
    const t = state.clock.elapsedTime * 0.3

    for (let i = 0; i < positions.length; i += 3) {
      const displacement = noise3D(orig[i] * 1.5 + t, orig[i+1] * 1.5, orig[i+2] * 1.5) * 0.15
      const len = Math.sqrt(orig[i]**2 + orig[i+1]**2 + orig[i+2]**2)
      positions[i] = orig[i] * (1 + displacement / len)
      positions[i+1] = orig[i+1] * (1 + displacement / len)
      positions[i+2] = orig[i+2] * (1 + displacement / len)
    }
    geo.attributes.position.needsUpdate = true
    geo.computeVertexNormals()
  })

  return (
    <mesh ref={meshRef}>
      <icosahedronGeometry args={[1, 64]} />
      <meshStandardMaterial color="#4466ff" roughness={0.2} metalness={0.8} />
    </mesh>
  )
}
```

</details>

### 3. Interactive Elements

<details>
<summary><strong>Cursor-reactive, magnetic effects, physics, drag-to-rotate, hover transitions</strong></summary>

**Cursor-Reactive 3D Objects:**

```typescript
function CursorReactive({ children }) {
  const groupRef = useRef()
  const mouse = useRef({ x: 0, y: 0 })

  useEffect(() => {
    const handler = (e) => {
      mouse.current.x = (e.clientX / window.innerWidth) * 2 - 1
      mouse.current.y = -(e.clientY / window.innerHeight) * 2 + 1
    }
    window.addEventListener('mousemove', handler)
    return () => window.removeEventListener('mousemove', handler)
  }, [])

  useFrame(() => {
    if (!groupRef.current) return
    groupRef.current.rotation.y = THREE.MathUtils.lerp(
      groupRef.current.rotation.y,
      mouse.current.x * 0.3,
      0.05
    )
    groupRef.current.rotation.x = THREE.MathUtils.lerp(
      groupRef.current.rotation.x,
      mouse.current.y * 0.2,
      0.05
    )
  })

  return <group ref={groupRef}>{children}</group>
}
```

**Drag-to-Rotate Product Viewer with Inertia:**

```typescript
import { OrbitControls } from '@react-three/drei'

function ProductViewer({ modelPath }) {
  return (
    <Canvas camera={{ position: [0, 0, 5], fov: 45 }}>
      <OrbitControls
        enableZoom={true}
        enablePan={false}
        minDistance={3}
        maxDistance={10}
        minPolarAngle={Math.PI / 4}
        maxPolarAngle={Math.PI / 1.5}
        autoRotate
        autoRotateSpeed={0.5}
        dampingFactor={0.05}   /* inertia */
        enableDamping={true}
      />
      <Suspense fallback={null}>
        <ProductModel path={modelPath} />
      </Suspense>
      <Environment preset="studio" />
    </Canvas>
  )
}
```

**Hover Explode/Dissolve Transitions:**

```typescript
function ExplodableModel({ exploded }) {
  const { scene } = useGLTF('/models/product.glb')
  const parts = useRef([])

  useEffect(() => {
    scene.traverse((child) => {
      if (child.isMesh) {
        child.userData.originalPosition = child.position.clone()
        parts.current.push(child)
      }
    })
  }, [])

  useFrame(() => {
    parts.current.forEach((part) => {
      const target = exploded
        ? part.userData.originalPosition.clone().multiplyScalar(1.8)
        : part.userData.originalPosition
      part.position.lerp(target, 0.08)
    })
  })

  return <primitive object={scene} />
}
```

</details>

### 4. Page Transitions

<details>
<summary><strong>SPA transitions, 3D dissolve/particle effects, shared element morphing, preloading</strong></summary>

**Custom SPA Transition System (React Router + Framer Motion):**

```typescript
import { AnimatePresence, motion } from 'framer-motion'
import { useLocation, Routes, Route } from 'react-router-dom'

function AnimatedRoutes() {
  const location = useLocation()

  return (
    <AnimatePresence mode="wait">
      <Routes location={location} key={location.pathname}>
        <Route path="/" element={<PageTransition><Home /></PageTransition>} />
        <Route path="/about" element={<PageTransition><About /></PageTransition>} />
      </Routes>
    </AnimatePresence>
  )
}

function PageTransition({ children }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -20 }}
      transition={{ duration: 0.5, ease: [0.25, 0.1, 0.25, 1] }}
    >
      {children}
    </motion.div>
  )
}
```

**Preloading Next Page Assets:**

```typescript
function usePreloadOnIdle(routes: string[]) {
  useEffect(() => {
    if ('requestIdleCallback' in window) {
      const id = requestIdleCallback(() => {
        routes.forEach((route) => {
          const link = document.createElement('link')
          link.rel = 'prefetch'
          link.href = route
          document.head.appendChild(link)
        })
      })
      return () => cancelIdleCallback(id)
    }
  }, [routes])
}
```

</details>

### 5. Typography in 3D Space

<details>
<summary><strong>MSDF text, 3D parallax text, scroll-driven text reveals, Troika</strong></summary>

**Troika-three-text for High-Quality 3D Text:**

```typescript
import { Text } from '@react-three/drei'

function HeroTitle({ scrollProgress }) {
  return (
    <Text
      font="/fonts/Inter-Bold.woff"
      fontSize={2}
      maxWidth={10}
      lineHeight={1.1}
      letterSpacing={-0.05}
      textAlign="center"
      anchorX="center"
      anchorY="middle"
      position={[0, 2, -5 + scrollProgress * 10]}
      fillOpacity={1 - scrollProgress}
    >
      Immersive Experience
      <meshStandardMaterial color="#ffffff" />
    </Text>
  )
}
```

**Character-by-Character Scroll Reveal:**

```typescript
function ScrollRevealText({ text, progress }) {
  const chars = text.split('')

  return (
    <group>
      {chars.map((char, i) => {
        const charProgress = Math.max(0, Math.min(1, (progress * chars.length - i)))
        return (
          <Text
            key={i}
            position={[i * 0.6 - (chars.length * 0.3), Math.sin(charProgress * Math.PI) * 0.5, 0]}
            fontSize={1}
            fillOpacity={charProgress}
            font="/fonts/Inter-Bold.woff"
          >
            {char}
          </Text>
        )
      })}
    </group>
  )
}
```

</details>

### 6. Audio Design

<details>
<summary><strong>Spatial audio, ambient soundscapes, interaction sounds, user opt-in</strong></summary>

**CRITICAL: User must opt-in to audio. Respect autoplay policies.**

```typescript
function AudioManager() {
  const [audioEnabled, setAudioEnabled] = useState(false)

  return (
    <>
      {!audioEnabled && (
        <button
          onClick={() => setAudioEnabled(true)}
          className="audio-toggle"
          aria-label="Enable ambient audio"
        >
          Enable Sound
        </button>
      )}
      {audioEnabled && <SpatialAudioScene />}
    </>
  )
}
```

**Spatial Audio Tied to 3D Objects (Three.js PositionalAudio):**

```typescript
import { PositionalAudio } from '@react-three/drei'

function AudioSource({ url, position, refDistance = 5 }) {
  return (
    <group position={position}>
      <mesh>
        <sphereGeometry args={[0.1]} />
        <meshBasicMaterial color="cyan" />
      </mesh>
      <PositionalAudio
        url={url}
        distance={refDistance}
        loop
        autoplay={false}
      />
    </group>
  )
}
```

**Scroll-Linked Ambient Soundscapes:**

```typescript
function useScrollAudio(audioRef, scrollProgress) {
  useEffect(() => {
    if (!audioRef.current) return
    // Fade volume based on scroll position within this scene
    const volume = Math.sin(scrollProgress * Math.PI) // peaks at 50%
    audioRef.current.setVolume(Math.max(0, volume * 0.3))
  }, [scrollProgress])
}
```

</details>

### 7. Accessibility & Inclusivity

<details>
<summary><strong>CRITICAL — reduced motion, screen readers, keyboard nav, focus indicators, alt content</strong></summary>

**This section is non-negotiable. Every 3D site must implement ALL items.**

**prefers-reduced-motion — disable all animations:**

```typescript
function useReducedMotion() {
  const [reduced, setReduced] = useState(false)
  useEffect(() => {
    const mq = window.matchMedia('(prefers-reduced-motion: reduce)')
    setReduced(mq.matches)
    const handler = (e) => setReduced(e.matches)
    mq.addEventListener('change', handler)
    return () => mq.removeEventListener('change', handler)
  }, [])
  return reduced
}

// Usage — skip all animation, show static version
function Scene() {
  const reducedMotion = useReducedMotion()

  if (reducedMotion) {
    return <StaticSceneVersion />
  }

  return <AnimatedScene />
}
```

**Screen Reader Support — aria-labels for all 3D content:**

```tsx
function ThreeDSection() {
  return (
    <section aria-label="Interactive 3D product viewer showing a laptop from multiple angles">
      <div
        role="img"
        aria-label="3D rendering of the ProBook laptop, silver finish, shown at a 45-degree angle with the screen displaying the home dashboard"
      >
        <Canvas>
          <ProductScene />
        </Canvas>
      </div>
      {/* Accessible text description always present */}
      <div className="sr-only">
        The ProBook laptop features a 14-inch display, aluminum unibody construction,
        and weighs 1.3kg. Rotate the 3D model using mouse drag or arrow keys.
      </div>
    </section>
  )
}
```

**Keyboard Navigation for 3D Interactive Elements:**

```typescript
function KeyboardAccessibleViewer() {
  const [rotation, setRotation] = useState({ x: 0, y: 0 })

  const handleKeyDown = (e) => {
    const step = 0.1
    switch (e.key) {
      case 'ArrowLeft': setRotation(r => ({ ...r, y: r.y - step })); break
      case 'ArrowRight': setRotation(r => ({ ...r, y: r.y + step })); break
      case 'ArrowUp': setRotation(r => ({ ...r, x: r.x - step })); break
      case 'ArrowDown': setRotation(r => ({ ...r, x: r.x + step })); break
    }
  }

  return (
    <div
      tabIndex={0}
      role="application"
      aria-label="3D product viewer. Use arrow keys to rotate."
      onKeyDown={handleKeyDown}
      className="canvas-wrapper focus-visible:ring-2 focus-visible:ring-blue-500"
    >
      <Canvas>
        <RotatableModel rotation={rotation} />
      </Canvas>
    </div>
  )
}
```

**Focus Indicators Over 3D Canvas:**

```css
.canvas-wrapper:focus-visible {
  outline: 3px solid #3b82f6;
  outline-offset: 2px;
  border-radius: 8px;
}

/* Ensure focus ring renders above canvas */
.canvas-wrapper {
  position: relative;
  z-index: 0;
}

.canvas-wrapper::after {
  content: '';
  position: absolute;
  inset: -2px;
  border-radius: 10px;
  pointer-events: none;
  z-index: 10;
}

.canvas-wrapper:focus-visible::after {
  box-shadow: 0 0 0 3px #3b82f6;
}
```

**Dark/Light Mode Support:**

```typescript
function useColorScheme() {
  const [scheme, setScheme] = useState('light')
  useEffect(() => {
    const mq = window.matchMedia('(prefers-color-scheme: dark)')
    setScheme(mq.matches ? 'dark' : 'light')
    const handler = (e) => setScheme(e.matches ? 'dark' : 'light')
    mq.addEventListener('change', handler)
    return () => mq.removeEventListener('change', handler)
  }, [])
  return scheme
}
```

</details>

### 8. Mobile-First 3D

<details>
<summary><strong>Touch gestures, gyroscope parallax, reduced polygons, battery-aware</strong></summary>

**GPU Tier Detection with detect-gpu:**

```typescript
import { getGPUTier } from 'detect-gpu'

const GPU_PRESETS = {
  3: { dpr: 2, shadows: true, postprocessing: true, particles: 5000, textureSize: 2048 },
  2: { dpr: 1.5, shadows: true, postprocessing: false, particles: 2000, textureSize: 1024 },
  1: { dpr: 1, shadows: false, postprocessing: false, particles: 500, textureSize: 512 },
  0: { dpr: 1, shadows: false, postprocessing: false, particles: 0, textureSize: 256 },
}

async function detectQuality() {
  const tier = await getGPUTier()
  return GPU_PRESETS[tier.tier] || GPU_PRESETS[0]
}
```

**Device Orientation Parallax (Gyroscope):**

```typescript
function useDeviceOrientation() {
  const orientation = useRef({ alpha: 0, beta: 0, gamma: 0 })

  useEffect(() => {
    const handler = (e) => {
      orientation.current = {
        alpha: e.alpha || 0,
        beta: e.beta || 0,
        gamma: e.gamma || 0,
      }
    }

    // Must request permission on iOS 13+
    if (typeof DeviceOrientationEvent.requestPermission === 'function') {
      DeviceOrientationEvent.requestPermission().then((permission) => {
        if (permission === 'granted') {
          window.addEventListener('deviceorientation', handler)
        }
      })
    } else {
      window.addEventListener('deviceorientation', handler)
    }

    return () => window.removeEventListener('deviceorientation', handler)
  }, [])

  return orientation
}
```

**Battery-Aware Quality Reduction:**

```typescript
function useBatteryAware(currentQuality, setQuality) {
  useEffect(() => {
    if (!('getBattery' in navigator)) return

    navigator.getBattery().then((battery) => {
      const check = () => {
        if (battery.level < 0.15 && !battery.charging) {
          setQuality('low')
        } else if (battery.level < 0.3 && !battery.charging) {
          setQuality(Math.min(currentQuality, 'medium'))
        }
      }
      check()
      battery.addEventListener('levelchange', check)
      battery.addEventListener('chargingchange', check)
    })
  }, [currentQuality])
}
```

</details>

### 9. SEO & Core Web Vitals

<details>
<summary><strong>LCP, CLS, INP optimization, structured data, SSR fallback</strong></summary>

**LCP Optimization — lightweight first paint, progressive 3D:**

```tsx
// Server-rendered fallback content for crawlers and fast LCP
function HeroSection() {
  return (
    <section>
      {/* This renders immediately for LCP */}
      <div className="hero-static" style={{ minHeight: '100vh' }}>
        <h1>Product Name</h1>
        <p>Your next-generation experience</p>
        <img
          src="/hero-fallback.webp"
          alt="Product hero image"
          width={1200}
          height={800}
          loading="eager"
          fetchpriority="high"
        />
      </div>

      {/* 3D loads progressively on top */}
      <Suspense fallback={null}>
        <LazyCanvas />
      </Suspense>
    </section>
  )
}
```

**CLS Prevention — reserve space before canvas loads:**

```css
.canvas-container {
  width: 100%;
  aspect-ratio: 16 / 9;
  contain: layout size;
  content-visibility: auto;
  contain-intrinsic-size: 0 600px;
}
```

**Structured Data for 3D Product Viewers:**

```json
{
  "@context": "https://schema.org",
  "@type": "Product",
  "name": "ProBook Laptop",
  "image": "/product-screenshot.webp",
  "description": "Interactive 3D view available on product page",
  "hasMap": {
    "@type": "3DModel",
    "contentUrl": "/models/probook.glb",
    "encodingFormat": "model/gltf-binary"
  }
}
```

**SSR Fallback for Crawlers:**

```typescript
// In Next.js or similar SSR framework
function ProductPage() {
  const isBot = /bot|crawler|spider|googlebot/i.test(
    typeof navigator !== 'undefined' ? navigator.userAgent : ''
  )

  return (
    <main>
      <ProductInfo /> {/* Always server-rendered */}

      {isBot ? (
        <StaticProductImages />  {/* Crawlers see static images */}
      ) : (
        <Suspense fallback={<StaticProductImages />}>
          <Interactive3DViewer />  {/* Users get 3D */}
        </Suspense>
      )}
    </main>
  )
}
```

</details>

### 10. Advanced Camera Systems

<details>
<summary><strong>Dolly, crane, orbit, first-person rigs — shake, DOF, smooth transitions</strong></summary>

**Camera Rig Abstraction:**

```typescript
type CameraRig = 'dolly' | 'crane' | 'orbit' | 'firstPerson'

function CinematicCamera({ rig, target, scrollProgress }) {
  const cameraRef = useRef()

  useFrame(() => {
    if (!cameraRef.current) return

    switch (rig) {
      case 'dolly':
        // Move forward/backward along Z
        cameraRef.current.position.z = THREE.MathUtils.lerp(20, -5, scrollProgress)
        cameraRef.current.lookAt(target)
        break

      case 'crane':
        // Vertical movement
        cameraRef.current.position.y = THREE.MathUtils.lerp(0, 15, scrollProgress)
        cameraRef.current.position.z = 10
        cameraRef.current.lookAt(target)
        break

      case 'orbit':
        // Circle around target
        const angle = scrollProgress * Math.PI * 2
        cameraRef.current.position.x = Math.sin(angle) * 10
        cameraRef.current.position.z = Math.cos(angle) * 10
        cameraRef.current.lookAt(target)
        break

      case 'firstPerson':
        // Camera at eye level, look direction from mouse
        cameraRef.current.position.y = 1.6
        break
    }
  })

  return <PerspectiveCamera ref={cameraRef} makeDefault fov={50} />
}
```

**Camera Shake for Impact Moments:**

```typescript
function useCameraShake(intensity = 0.5, decay = 0.95) {
  const offset = useRef(new THREE.Vector3())
  const active = useRef(false)

  const trigger = useCallback(() => {
    active.current = true
    offset.current.set(
      (Math.random() - 0.5) * intensity,
      (Math.random() - 0.5) * intensity,
      (Math.random() - 0.5) * intensity * 0.5
    )
  }, [intensity])

  useFrame(({ camera }) => {
    if (!active.current) return
    camera.position.add(offset.current)
    offset.current.multiplyScalar(decay)
    if (offset.current.length() < 0.001) active.current = false
  })

  return trigger
}
```

**Depth of Field (Bokeh):**

```typescript
import { DepthOfField } from '@react-three/postprocessing'

function DOFEffect({ focusDistance = 5, focalLength = 0.05, bokehScale = 3 }) {
  return (
    <DepthOfField
      focusDistance={focusDistance}
      focalLength={focalLength}
      bokehScale={bokehScale}
    />
  )
}
// Note: This counts as 1 of your 2 allowed post-processing passes (Rule 10)
```

</details>

### 11. Environment & Atmosphere

<details>
<summary><strong>HDR env maps, volumetric fog, procedural sky, weather particles</strong></summary>

**HDR Environment Maps:**

```typescript
import { Environment } from '@react-three/drei'

// Preset environments (bundled, fast)
<Environment preset="sunset" />

// Custom HDR (higher quality, must load)
<Environment files="/hdri/studio-4k.hdr" />

// Performance: use lower-res for environment, higher for reflections
<Environment
  files="/hdri/outdoor-2k.hdr"
  resolution={256}  // Reduce for performance
/>
```

**Volumetric Fog/Mist:**

```typescript
import { Fog } from 'three'

function AtmosphericScene() {
  return (
    <Canvas>
      <fog attach="fog" args={['#0a0a1a', 5, 30]} />
      <ambientLight intensity={0.1} />
      <Scene />
    </Canvas>
  )
}
```

**Procedural Sky:**

```typescript
import { Sky } from '@react-three/drei'

function DaySky({ timeOfDay }) {
  const sunPosition = useMemo(() => {
    const phi = THREE.MathUtils.degToRad(90 - timeOfDay * 180)
    const theta = THREE.MathUtils.degToRad(180)
    return [Math.sin(phi) * Math.cos(theta), Math.cos(phi), Math.sin(phi) * Math.sin(theta)]
  }, [timeOfDay])

  return (
    <Sky
      distance={450000}
      sunPosition={sunPosition}
      inclination={0.5}
      azimuth={0.25}
      turbidity={8}
      rayleigh={2}
    />
  )
}
```

</details>

### 12. Performance Monitoring & Budgets

<details>
<summary><strong>FPS targets, auto-quality adjustment, GPU tier presets, memory budgets</strong></summary>

**Performance Budgets:**

| Metric | Desktop | Mobile |
|--------|---------|--------|
| Target FPS | 60 | 30 minimum |
| Max scene triangles | 500K | 100K |
| Max texture memory | 500MB | 150MB |
| Max draw calls | 200 | 50 |
| Max realtime lights | 4 | 1 |
| Post-processing passes | 2 | 0-1 |
| JS bundle (3D code) | 300KB gzipped | 200KB gzipped |
| Largest model file | 5MB | 2MB |
| LCP | < 2.5s | < 2.5s |
| CLS | < 0.1 | < 0.1 |
| INP | < 200ms | < 200ms |

**Runtime Auto-Quality Adjustment:**

```typescript
function useAdaptiveQuality(setQuality) {
  const fpsHistory = useRef([])

  useFrame(({ clock }) => {
    const fps = 1 / clock.getDelta()
    fpsHistory.current.push(fps)

    // Check every 2 seconds
    if (fpsHistory.current.length >= 120) {
      const avgFps = fpsHistory.current.reduce((a, b) => a + b) / fpsHistory.current.length
      fpsHistory.current = []

      if (avgFps < 24) {
        setQuality((q) => {
          const tiers = ['ultra', 'high', 'medium', 'low', 'fallback']
          const idx = tiers.indexOf(q)
          return tiers[Math.min(idx + 1, tiers.length - 1)]
        })
      }
    }
  })
}
```

**Performance HUD (dev only):**

```typescript
import { Perf } from 'r3f-perf'

function DevScene() {
  return (
    <Canvas>
      {process.env.NODE_ENV === 'development' && (
        <Perf position="top-left" />
      )}
      <Scene />
    </Canvas>
  )
}
```

</details>

### 13. Build & Deployment Pipeline

<details>
<summary><strong>Asset pipeline, bundle analysis, CDN strategy, preload hints</strong></summary>

**Asset Optimization Pipeline (build step):**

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

**Preload Hints for Critical 3D Assets:**

```html
<!-- In index.html or Next.js _document -->
<link rel="preload" href="/models/hero.glb" as="fetch" crossorigin />
<link rel="preload" href="/textures/hero-normal.webp" as="image" />
<link rel="preload" href="/hdri/studio-2k.hdr" as="fetch" crossorigin />
```

**CDN Strategy:**

```
/public
  /models/     -> CDN with 1-year cache, content-hash filenames
  /textures/   -> CDN with 1-year cache, content-hash filenames
  /hdri/       -> CDN with 1-year cache
  /fonts/      -> CDN with 1-year cache
  /audio/      -> CDN with 1-year cache, lazy-loaded
```

All heavy assets (models, textures, HDRIs) should be served from a CDN with immutable caching and content-hash filenames for cache busting.

</details>

### 15. OPF Scroll Storytelling

<details>
<summary><strong>Object-Per-Feature storytelling — section-pinned scroll with hero objects, transitions, and text choreography</strong></summary>

**Core Principle**: Every feature section gets a hero 3D object that metaphorically represents the feature. Scroll drives transitions between objects to tell the product story.

**The OPF Model:**
1. **Story Mapping**: Analyze site content → map each feature to a metaphorical 3D object
2. **Section-Pinned Reveals**: Each section pins the viewport; scroll progress (0→1) drives all animations
3. **Object Transitions**: Scroll connects sections via visual transitions between hero objects
4. **Never Literal Primitives**: Every hero object is either a GLTF model or an intentionally elegant abstract shape

**Creative Vocabulary** (combine techniques based on story needs — NOT a rigid checklist):

- **Object Transitions**: Build-Up, Orbit Reveal, Zoom Through, Object Morph, Parallax Float
- **Object Lifecycle**: Persistent Hero (spans multiple sections), Object Swap (section-scoped)
- **Particle Effects**: Convergence (materialize), Scatter (dissolve), Energy Trails, Ambient Particles, Particle Bridge
- **Text Choreography**: Counter animations, Stagger reveals, Typewriter, Spatial text, Split text (GSAP SplitText)
- **Interactive Breakpoints**: Temporary OrbitControls, Clickable Hotspots, Hover Reveals, Resume Gates
- **Environment Shifts**: Background gradient transitions, HDRI swaps, Fog density, Light color shifts, Particle density changes

**Section-Pin Architecture:**
Each section uses GSAP ScrollTrigger with `pin: true` and `scrub: 1`. Virtual scroll distance (e.g., `+=200%`) determines how much scrolling maps to the 0→1 progress of that section. All animations within a section are keyed to specific progress ranges (e.g., "headline types at 0.1→0.4, stats count at 0.5→0.8").

See animation-choreographer agent for full code patterns and the discover-architect agent for story planning process.

</details>

### 16. Story Director

<details>
<summary><strong>How to plan narrative arcs — feature-to-object mapping, transition planning, few-shot creative thinking</strong></summary>

**The Story Director Process:**

1. **Content Analysis**: Parse site features, categorize (Physical Product / SaaS / Service / Marketplace)
2. **Feature-to-Object Mapping**: For each feature, pick a metaphorical 3D hero object
3. **Story Arc Planning**: Define entry/scroll/exit transitions, text choreography, environment per section
4. **Object Lifecycle**: Mark objects as PERSISTENT (carry across sections) or EPHEMERAL (single section)

**Feature-to-Object Thinking:**
Ask: "What physical thing IS this feature?" Not "what illustration goes with this feature."
- Property management → A building (it IS a property)
- Dashboard → Glass panels with data (it IS a dashboard, in 3D)
- International features → A globe (it IS global)
- Messaging bot → A phone with the app (it IS the interface)

**Few-Shot Story Patterns:**

| Site Type | Object Progression | Emotional Arc |
|---|---|---|
| SaaS Platform | Wireframe object → solid → zoom in → dashboard → specialized objects per feature | Discovery: empty → populated → thriving |
| Physical Product | Product in dark → orbit reveal → exploded view → lifestyle context | Desire: mystery → detail → possession |
| Fintech | Card materializes → flips to show features → enters phone → dashboard expands | Trust: tangible → digital → powerful |
| Agency Portfolio | Abstract sculpture → dissolves to work → grid of projects → case study zoom | Inspiration: abstract → concrete → impressive |

See discover-architect agent for complete few-shot examples with full section-by-section story arcs.

</details>
