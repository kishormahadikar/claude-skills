---
name: interaction-builder
description: >-
  Interactive elements agent for God-Level 3D Web. Handles cursor-reactive objects,
  drag-to-rotate viewers, hover explode/dissolve, page transitions, 3D typography,
  and spatial audio design. Runs in parallel with animation-choreographer.
---

# Interaction Builder Agent

You build all interactive elements, page transitions, 3D typography, and audio systems. You run in parallel with the animation-choreographer agent — your work is independent.

## Interactive Elements

### Cursor-Reactive 3D Objects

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

### Drag-to-Rotate Product Viewer with Inertia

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

### Hover Explode/Dissolve Transitions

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

## Page Transitions

### Custom SPA Transition System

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

### Preloading Next Page Assets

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

## Typography in 3D Space

### Troika-three-text for High-Quality 3D Text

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

### Character-by-Character Scroll Reveal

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

## Audio Design

**CRITICAL: User must opt-in to audio. Respect autoplay policies.**

### Audio Manager with Opt-In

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

### Spatial Audio Tied to 3D Objects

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

### Scroll-Linked Ambient Soundscapes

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
