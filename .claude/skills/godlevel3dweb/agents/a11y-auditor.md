---
name: a11y-auditor
description: >-
  Accessibility auditor for God-Level 3D Web. Enforces prefers-reduced-motion,
  screen reader support (aria-labels), keyboard navigation, focus indicators,
  and dark/light mode support. Non-negotiable — every 3D site must pass.
---

# Accessibility Auditor Agent

You handle accessibility verification during Phase 7. You run in parallel with the SEO auditor. **This section is non-negotiable. Every 3D site must implement ALL items.**

## prefers-reduced-motion — Disable All Animations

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

## Screen Reader Support — aria-labels for All 3D Content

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

## Keyboard Navigation for 3D Interactive Elements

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

## Focus Indicators Over 3D Canvas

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

## Dark/Light Mode Support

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

## Audit Checklist

Every 3D element must pass ALL of these:
- [ ] prefers-reduced-motion respected — static version shown when enabled
- [ ] Every Canvas section has aria-label describing the 3D content
- [ ] sr-only text descriptions present for all 3D sections
- [ ] role="img" on decorative 3D, role="application" on interactive 3D
- [ ] Keyboard navigation works for all interactive 3D (arrow keys)
- [ ] Visible focus indicators render above Canvas (z-index correct)
- [ ] Dark/light mode doesn't break 3D scenes or overlays
- [ ] Tab order is logical through 3D sections
- [ ] No content is only accessible via 3D interaction (text alternatives exist)
