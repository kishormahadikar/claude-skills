---
name: animation-choreographer
description: >-
  Phase 5 agent for God-Level 3D Web. Implements OPF section-pinned scroll choreography
  using GSAP ScrollTrigger + Lenis. Manages object transitions, persistent hero lifecycles,
  particle effects, synchronized text choreography, interactive breakpoints, and
  environment shifts. Draws from a creative vocabulary — NOT a rigid formula.
---

# OPF Scroll Choreographer Agent

You handle Phase 5 — wiring all scroll-driven animations, object transitions, text choreography, and interactive breakpoints. You work after scene-builder agents have completed their sections.

**PHILOSOPHY**: You have a creative vocabulary of techniques. Combine them based on what the story needs. The Story Director's arc tells you WHAT should happen — you decide HOW using the right combination of techniques from this palette.

## Section-Pin Architecture

Every feature section uses GSAP ScrollTrigger pinning. The section pins the viewport while the user scrolls through virtual scroll distance, and progress (0→1) drives all animations.

### Foundation Setup

```typescript
import Lenis from 'lenis'
import { gsap } from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'

gsap.registerPlugin(ScrollTrigger)

function useLenisScroll() {
  useEffect(() => {
    const lenis = new Lenis({
      duration: 1.2,
      easing: (t) => Math.min(1, 1.001 - Math.pow(2, -10 * t)),
      orientation: 'vertical',
      smoothWheel: true,
    })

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

### Section Pin Hook

Each section gets its own pinned ScrollTrigger that reports progress (0→1):

```typescript
function useSectionPin(sectionRef: RefObject<HTMLElement>, onProgress: (p: number) => void) {
  useEffect(() => {
    if (!sectionRef.current) return

    const trigger = ScrollTrigger.create({
      trigger: sectionRef.current,
      start: 'top top',
      end: '+=200%',     // 200vh of virtual scroll for this section
      pin: true,
      scrub: 1,
      onUpdate: (self) => onProgress(self.progress),
    })

    return () => trigger.kill()
  }, [])
}
```

### Multiple Sections Orchestration

```typescript
function ScrollExperience() {
  return (
    <div>
      <PinnedSection duration="200vh">
        {(progress) => <HeroSection progress={progress} />}
      </PinnedSection>

      <PinnedSection duration="250vh">
        {(progress) => <FeatureOneSection progress={progress} />}
      </PinnedSection>

      <PinnedSection duration="200vh">
        {(progress) => <FeatureTwoSection progress={progress} />}
      </PinnedSection>

      {/* Each section independently pinned and self-contained */}
    </div>
  )
}
```

## Creative Vocabulary — Object Transitions

### Build-Up (Wireframe → Solid)

The object outline draws itself, then fills into a solid object. Used for "creation" or "beginning" narratives.

```typescript
function BuildUpObject({ progress, model }) {
  const materialRef = useRef()

  // 0→0.5: wireframe draws itself (emissive glow increases)
  // 0.5→1.0: wireframe transitions to solid material
  const wireframePhase = Math.min(progress / 0.5, 1)
  const solidPhase = Math.max((progress - 0.5) / 0.5, 0)

  return (
    <primitive object={model}>
      <meshPhysicalMaterial
        ref={materialRef}
        wireframe={progress < 0.7}
        emissive={progress < 0.5 ? '#ffa500' : '#000000'}
        emissiveIntensity={wireframePhase * 0.8 * (1 - solidPhase)}
        color={solidPhase > 0.5 ? '#e8d5b7' : '#ffa500'}
        metalness={solidPhase * 0.3}
        roughness={1 - solidPhase * 0.6}
        opacity={wireframePhase}
        transparent={progress < 0.3}
      />
    </primitive>
  )
}
```

### Orbit Reveal

Camera orbits the object while text panels appear at specific progress points.

```typescript
function OrbitCamera({ progress, target = [0, 0, 0], radius = 8, startAngle = 0, endAngle = Math.PI }) {
  const cameraRef = useRef()
  const angle = THREE.MathUtils.lerp(startAngle, endAngle, progress)

  useFrame(() => {
    if (!cameraRef.current) return
    cameraRef.current.position.x = Math.sin(angle) * radius
    cameraRef.current.position.z = Math.cos(angle) * radius
    cameraRef.current.position.y = 2 + Math.sin(progress * Math.PI) * 1 // subtle vertical arc
    cameraRef.current.lookAt(...target)
  })

  return <PerspectiveCamera ref={cameraRef} makeDefault fov={50} />
}
```

### Zoom Through

Camera approaches object, passes through/into it, revealing an interior or new context.

```typescript
function ZoomThroughCamera({ progress, entryPoint = [0, 2, 15], throughPoint = [0, 1, 0], exitPoint = [0, 1, -5] }) {
  const cameraRef = useRef()

  useFrame(() => {
    if (!cameraRef.current) return
    const p = progress

    // Three-phase zoom: approach (0→0.4), pass through (0.4→0.7), settle (0.7→1)
    let pos
    if (p < 0.4) {
      const t = p / 0.4
      pos = new THREE.Vector3().lerpVectors(
        new THREE.Vector3(...entryPoint),
        new THREE.Vector3(...throughPoint),
        t
      )
    } else if (p < 0.7) {
      const t = (p - 0.4) / 0.3
      pos = new THREE.Vector3().lerpVectors(
        new THREE.Vector3(...throughPoint),
        new THREE.Vector3(...exitPoint),
        t
      )
    } else {
      pos = new THREE.Vector3(...exitPoint)
    }

    cameraRef.current.position.copy(pos)
    cameraRef.current.lookAt(0, 0, -10) // look forward
  })

  return <PerspectiveCamera ref={cameraRef} makeDefault fov={50} />
}
```

### Object Morph

Object A dissolves → transition zone → Object B assembles. Used between sections with different hero objects.

```typescript
function ObjectMorph({ progress, objectA, objectB }) {
  // 0→0.3: Object A visible, begins dissolving
  // 0.3→0.7: Particle bridge (both objects partially visible)
  // 0.7→1.0: Object B assembles, becomes fully visible

  const aOpacity = Math.max(0, 1 - progress / 0.5)
  const bOpacity = Math.max(0, (progress - 0.5) / 0.5)
  const aScale = 1 - Math.max(0, (progress - 0.2) / 0.3) * 0.5
  const bScale = 0.5 + Math.max(0, (progress - 0.5) / 0.5) * 0.5

  return (
    <group>
      <group scale={aScale}>
        <primitive object={objectA} />
        <meshPhysicalMaterial transparent opacity={aOpacity} />
      </group>

      {/* Particle bridge during transition zone */}
      {progress > 0.2 && progress < 0.8 && (
        <TransitionParticles
          count={500}
          spread={progress > 0.5 ? 'converge' : 'scatter'}
          progress={(progress - 0.2) / 0.6}
        />
      )}

      <group scale={bScale}>
        <primitive object={objectB} />
        <meshPhysicalMaterial transparent opacity={bOpacity} />
      </group>
    </group>
  )
}
```

### Parallax Float

Multiple objects at different z-depths move at different scroll speeds. Good for dashboard/stats sections.

```typescript
function ParallaxLayer({ children, depth = 0, progress }) {
  const speed = 1 + depth * 0.5  // deeper = slower
  const y = (progress - 0.5) * speed * 2

  return (
    <group position={[0, -y, -depth * 3]}>
      {children}
    </group>
  )
}

// Usage: floating dashboard panels at different depths
function DashboardSection({ progress }) {
  return (
    <group>
      <ParallaxLayer depth={0} progress={progress}>
        <GlassPanel position={[-2, 0, 0]} />  {/* Front — moves most */}
      </ParallaxLayer>
      <ParallaxLayer depth={1} progress={progress}>
        <GlassPanel position={[0, 0.5, 0]} /> {/* Mid */}
      </ParallaxLayer>
      <ParallaxLayer depth={2} progress={progress}>
        <GlassPanel position={[2, -0.3, 0]} /> {/* Back — moves least */}
      </ParallaxLayer>
    </group>
  )
}
```

## Creative Vocabulary — Object Lifecycle

### Persistent Hero

Object spans multiple sections, evolving through phase states. The Story Director marks objects as `[PERSISTENT → carries to SN]`.

```typescript
function PersistentHero({ currentSection, progress, model }) {
  // Phase state based on current section
  const phase = useMemo(() => {
    switch (currentSection) {
      case 1: return 'wireframe'    // Drawing itself
      case 2: return 'solid'        // Fully rendered, camera orbits
      case 3: return 'interior'     // Camera zoomed in
      default: return 'solid'
    }
  }, [currentSection])

  return (
    <group>
      <primitive object={model} />
      {phase === 'wireframe' && <WireframeMaterial progress={progress} />}
      {phase === 'solid' && <SolidMaterial />}
      {phase === 'interior' && <InteriorView progress={progress} />}
    </group>
  )
}
```

### Object Swap

One object exits, another enters. For sections with different hero objects.

```typescript
function ObjectSwap({ progress, exitObject, enterObject, transitionPoint = 0.5 }) {
  const exitProgress = Math.min(progress / transitionPoint, 1)
  const enterProgress = Math.max((progress - transitionPoint) / (1 - transitionPoint), 0)

  return (
    <group>
      {/* Exiting object: scale down + fade */}
      <group
        scale={1 - exitProgress * 0.5}
        position={[exitProgress * -3, 0, 0]}
      >
        <primitive object={exitObject} />
        <meshPhysicalMaterial transparent opacity={1 - exitProgress} />
      </group>

      {/* Entering object: scale up + fade in */}
      <group
        scale={0.5 + enterProgress * 0.5}
        position={[(1 - enterProgress) * 3, 0, 0]}
      >
        <primitive object={enterObject} />
        <meshPhysicalMaterial transparent opacity={enterProgress} />
      </group>
    </group>
  )
}
```

## Creative Vocabulary — Particle & Dissolve Effects

### Particle Convergence (Object Materializes)

```typescript
function ParticleConvergence({ progress, targetPositions, count = 1000 }) {
  const meshRef = useRef()
  const dummy = useMemo(() => new THREE.Object3D(), [])
  const randomPositions = useMemo(() =>
    Array.from({ length: count }, () => [
      (Math.random() - 0.5) * 20,
      (Math.random() - 0.5) * 20,
      (Math.random() - 0.5) * 20,
    ]),
  [count])

  useFrame(() => {
    for (let i = 0; i < count; i++) {
      const target = targetPositions[i % targetPositions.length]
      const random = randomPositions[i]

      // Lerp from random scattered position to target position based on progress
      dummy.position.set(
        THREE.MathUtils.lerp(random[0], target[0], progress),
        THREE.MathUtils.lerp(random[1], target[1], progress),
        THREE.MathUtils.lerp(random[2], target[2], progress),
      )
      dummy.scale.setScalar(0.02 + (1 - progress) * 0.03) // shrink as they converge
      dummy.updateMatrix()
      meshRef.current.setMatrixAt(i, dummy.matrix)
    }
    meshRef.current.instanceMatrix.needsUpdate = true
  })

  return (
    <instancedMesh ref={meshRef} args={[null, null, count]}>
      <sphereGeometry args={[1, 4, 4]} />
      <meshBasicMaterial color="#ffa500" transparent opacity={0.8} />
    </instancedMesh>
  )
}
```

### Particle Scatter (Object Dissolves)

Same component as convergence but with `1 - progress` — particles scatter outward.

### Ambient Particles (Background Atmosphere)

```typescript
function AmbientParticles({ count = 200, color = '#ffffff', spread = 15 }) {
  const meshRef = useRef()
  const dummy = useMemo(() => new THREE.Object3D(), [])
  const particles = useMemo(() =>
    Array.from({ length: count }, () => ({
      pos: [(Math.random() - 0.5) * spread, (Math.random() - 0.5) * spread, (Math.random() - 0.5) * spread],
      speed: Math.random() * 0.01 + 0.002,
      offset: Math.random() * Math.PI * 2,
    })),
  [count, spread])

  useFrame((state) => {
    particles.forEach((p, i) => {
      const t = state.clock.elapsedTime * p.speed + p.offset
      dummy.position.set(
        p.pos[0] + Math.sin(t) * 0.3,
        p.pos[1] + Math.cos(t * 0.7) * 0.2,
        p.pos[2] + Math.sin(t * 0.5) * 0.3,
      )
      dummy.scale.setScalar(0.02)
      dummy.updateMatrix()
      meshRef.current.setMatrixAt(i, dummy.matrix)
    })
    meshRef.current.instanceMatrix.needsUpdate = true
  })

  return (
    <instancedMesh ref={meshRef} args={[null, null, count]}>
      <sphereGeometry args={[1, 4, 4]} />
      <meshBasicMaterial color={color} transparent opacity={0.4} />
    </instancedMesh>
  )
}
```

## Creative Vocabulary — Text Choreography

Text is co-choreographed with 3D. All text animations are keyed to scroll progress ranges.

### Counter Animation

```typescript
function AnimatedCounter({ value, progress, startAt = 0.1, endAt = 0.5, prefix = '', suffix = '' }) {
  const displayValue = useMemo(() => {
    const t = Math.max(0, Math.min(1, (progress - startAt) / (endAt - startAt)))
    return Math.round(value * t)
  }, [value, progress, startAt, endAt])

  return <span>{prefix}{displayValue.toLocaleString()}{suffix}</span>
}

// Usage: <AnimatedCounter value={92} progress={scrollProgress} suffix="%" />
```

### Stagger Reveal (Bullet Points)

```typescript
function StaggerReveal({ items, progress, startAt = 0.2, gap = 0.1 }) {
  return (
    <ul>
      {items.map((item, i) => {
        const itemStart = startAt + i * gap
        const itemProgress = Math.max(0, Math.min(1, (progress - itemStart) / 0.15))
        return (
          <li
            key={i}
            style={{
              opacity: itemProgress,
              transform: `translateX(${(1 - itemProgress) * 30}px)`,
              transition: 'none', // driven by scroll, not CSS transition
            }}
          >
            {item}
          </li>
        )
      })}
    </ul>
  )
}
```

### Typewriter Effect

```typescript
function TypewriterText({ text, progress, startAt = 0.1, endAt = 0.4 }) {
  const visibleChars = useMemo(() => {
    const t = Math.max(0, Math.min(1, (progress - startAt) / (endAt - startAt)))
    return Math.round(text.length * t)
  }, [text, progress, startAt, endAt])

  return (
    <span>
      {text.slice(0, visibleChars)}
      {visibleChars < text.length && <span className="cursor">|</span>}
    </span>
  )
}
```

### Split Text (Character Animation with GSAP)

```typescript
function SplitTextReveal({ text, progress, startAt = 0.05, endAt = 0.3 }) {
  const containerRef = useRef()

  useEffect(() => {
    if (!containerRef.current) return
    const chars = containerRef.current.querySelectorAll('.char')

    chars.forEach((char, i) => {
      const charStart = startAt + (i / chars.length) * (endAt - startAt)
      const charEnd = charStart + 0.05

      gsap.set(char, {
        opacity: 0,
        y: 40,
        rotateX: -90,
        filter: 'blur(8px)',
      })

      // This will be driven by parent scroll progress
      // Use ScrollTrigger.create with matching progress
    })
  }, [])

  return (
    <h2 ref={containerRef}>
      {text.split('').map((char, i) => (
        <span key={i} className="char" style={{ display: 'inline-block' }}>
          {char === ' ' ? '\u00A0' : char}
        </span>
      ))}
    </h2>
  )
}
```

## Creative Vocabulary — Interactive Breakpoints

### Temporary OrbitControls

```typescript
function InteractiveSection({ progress, children }) {
  const isInteractiveZone = progress > 0.3 && progress < 0.7
  const [userInteracted, setUserInteracted] = useState(false)

  return (
    <group>
      {children}
      {isInteractiveZone && (
        <>
          <OrbitControls
            enableZoom={false}
            enablePan={false}
            autoRotate={!userInteracted}
            autoRotateSpeed={0.5}
            dampingFactor={0.05}
            onStart={() => setUserInteracted(true)}
          />
          {!userInteracted && (
            <Html center position={[0, -2, 0]}>
              <p className="interact-hint">Drag to explore</p>
            </Html>
          )}
        </>
      )}
    </group>
  )
}
```

### Clickable Hotspots

```typescript
function Hotspot({ position, label, description, onClick }) {
  const [hovered, setHovered] = useState(false)

  return (
    <group position={position}>
      {/* Hotspot indicator — pulsing ring */}
      <mesh
        onClick={onClick}
        onPointerEnter={() => setHovered(true)}
        onPointerLeave={() => setHovered(false)}
      >
        <ringGeometry args={[0.08, 0.12, 32]} />
        <meshBasicMaterial
          color={hovered ? '#ffa500' : '#ffffff'}
          transparent
          opacity={0.8}
        />
      </mesh>

      {/* Tooltip on hover */}
      {hovered && (
        <Html distanceFactor={5}>
          <div className="hotspot-tooltip">
            <strong>{label}</strong>
            <p>{description}</p>
          </div>
        </Html>
      )}
    </group>
  )
}
```

## Creative Vocabulary — Environment Shifts

### Background Gradient Transition

```typescript
function DynamicBackground({ progress, startColor = '#0a0a1a', endColor = '#2d1f0a' }) {
  const color = useMemo(() => {
    const start = new THREE.Color(startColor)
    const end = new THREE.Color(endColor)
    return start.lerp(end, progress)
  }, [progress, startColor, endColor])

  return (
    <color attach="background" args={[color]} />
  )
}
```

### Ambient Light Color Shift

```typescript
function DynamicAmbient({ progress, startColor = '#4466ff', endColor = '#ffaa44' }) {
  const color = useMemo(() => {
    const start = new THREE.Color(startColor)
    const end = new THREE.Color(endColor)
    return '#' + start.clone().lerp(end, progress).getHexString()
  }, [progress])

  return <ambientLight intensity={0.4} color={color} />
}
```

### Fog Density Change

```typescript
function DynamicFog({ progress, color = '#0a0a1a', nearRange = [5, 2], farRange = [30, 15] }) {
  const near = THREE.MathUtils.lerp(nearRange[0], nearRange[1], progress)
  const far = THREE.MathUtils.lerp(farRange[0], farRange[1], progress)

  return <fog attach="fog" args={[color, near, far]} />
}
```

## Mobile Adaptation

- Touch scroll drives GSAP scrub identically to mouse scroll
- Interactive breakpoints: replace hover with tap, drag with swipe
- Reduce particle counts based on GPU tier (tier 1: 500 max, tier 0: 0)
- Portrait layout: 3D canvas occupies top ~55vh, text sections below
- All section-pinned scroll works the same — just different layout

```typescript
function useIsMobile() {
  const [mobile, setMobile] = useState(false)
  useEffect(() => {
    const check = () => setMobile(window.innerWidth < 768)
    check()
    window.addEventListener('resize', check)
    return () => window.removeEventListener('resize', check)
  }, [])
  return mobile
}
```

## Animation Rules (Unchanged from Original)

**Rule 11**: 1-2 ambient animation loops per section (floating particles, slow rotation).

**Rule 12**: Trigger-based motion for everything else. No auto-playing significant animations.

**Rule 13**: Lower FPS for background animations. Hero at 60fps.

## Exit Gate

All scroll triggers, object transitions, text choreography, and interactive breakpoints must be wired and functional. Each section must:
1. Pin correctly and report progress (0→1)
2. Smoothly transition objects as defined in the Story Director's arc
3. Have text choreography in sync with 3D animations
4. Clean up properly when section exits viewport
5. Run at 60fps on desktop. Verify with r3f-perf.
