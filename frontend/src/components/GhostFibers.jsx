import { useEffect, useRef } from 'react'

export default function GhostFibers({
  glowColor = '#F9AFAF',
  lineColor = '#F8E5D8',
  secondaryColor = '#A7C4D9',
  layers = 3,
  twist = 1.2,
  threads = 72,
  fiberStyle = 'dots',
  depthOfField = 0.85,
  speed = 0.45,
  hoverEffect = 'focus',
  mouseInteraction = true,
  intro = true,
  pulseOnClick = true,
  lightMode = false,
  className = ''
}) {
  const canvasRef = useRef(null)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return

    const context = canvas.getContext('2d', { alpha: true })
    if (!context) return

    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    let frameId = 0
    let startTime = performance.now()
    let pulse = null
    const pointer = { x: 0, y: 0, active: false }

    const resize = () => {
      const ratio = Math.min(window.devicePixelRatio || 1, 2)
      canvas.width = Math.round(canvas.clientWidth * ratio)
      canvas.height = Math.round(canvas.clientHeight * ratio)
      context.setTransform(ratio, 0, 0, ratio, 0, 0)
    }

    const ribbonY = (x, width, height, layer, time) => {
      const u = x / Math.max(width, 1)
      const phase = layer * 1.24
      const base = height * (0.27 + layer * 0.205)
      const broad = Math.sin(u * 5.1 * twist + time * speed * 0.25 + phase)
      const detail = Math.sin(u * 11.4 - time * speed * 0.18 + phase * 1.8)
      const sweep = Math.cos(u * 2.15 - phase) * 20
      return base + broad * (42 + layer * 5) + detail * 10 + sweep
    }

    const applyPointer = (x, y, width) => {
      if (!mouseInteraction || !pointer.active) return y
      if (hoverEffect !== 'focus') return y

      const distance = Math.abs(x - pointer.x)
      if (distance > 180) return y

      const influence = Math.pow(1 - distance / 180, 2)
      const direction = y < pointer.y ? -1 : 1
      return y + direction * influence * 14
    }

    const drawRibbon = (width, height, time, layer) => {
      const color = layer === 0
        ? glowColor
        : layer === 1
          ? secondaryColor
          : lineColor

      const threadCount = Math.min(threads, 130)

      context.save()
      context.beginPath()
      for (let x = -50; x <= width + 50; x += 5) {
        let y = ribbonY(x, width, height, layer, time)
        y = applyPointer(x, y, width)

        if (pulse && pulseOnClick) {
          const age = (performance.now() - pulse.started) / 1000
          if (age < 1.8) {
            const distance = Math.abs(x - pulse.x)
            if (distance < 220) {
              y += Math.sin(distance * 0.09 - age * 8)
                * (1 - age / 1.8) * 16
            }
          }
        }

        if (x === -50) context.moveTo(x, y)
        else context.lineTo(x, y)
      }

      context.globalAlpha = lightMode ? 0.32 : 0.82
      context.strokeStyle = color
      context.lineWidth = 22
      context.lineCap = 'round'
      context.lineJoin = 'round'
      context.shadowColor = color
      context.shadowBlur = layer === 0 ? 16 : 9
      context.stroke()

      context.shadowBlur = 0
      context.globalAlpha = lightMode ? 0.18 : 0.34
      context.strokeStyle = '#ffffff'
      context.lineWidth = 3.5
      context.stroke()

      for (let thread = 0; thread < threadCount; thread += 1) {
        const spread = (thread / Math.max(threadCount - 1, 1) - 0.5)
          * (5 + depthOfField * 7)

        context.beginPath()
        for (let x = -50; x <= width + 50; x += 7) {
          let y = ribbonY(x, width, height, layer, time) + spread
          y = applyPointer(x, y, width)

          if (x === -50) context.moveTo(x, y)
          else context.lineTo(x, y)
        }

        context.globalAlpha = 0.08 + (thread % 5) * 0.018
        context.strokeStyle = thread % 3 === 0 ? '#ffffff' : color
        context.lineWidth = 0.65
        context.stroke()
      }

      if (fiberStyle === 'dots') {
        for (let thread = 0; thread < threadCount; thread += 3) {
          const spread = (thread / Math.max(threadCount - 1, 1) - 0.5)
            * (5 + depthOfField * 7)

          context.fillStyle = thread % 6 === 0 ? '#ffffff' : color
          context.globalAlpha = 0.32

          for (let dot = 0; dot < 42; dot += 1) {
            const x = (dot / 41) * width
            const y = ribbonY(x, width, height, layer, time) + spread
            const shimmer = 0.55 + (Math.sin(dot * 1.7 + thread * 0.15 + time) + 1) * 0.28
            context.beginPath()
            context.arc(x, y, shimmer * 0.72, 0, Math.PI * 2)
            context.fill()
          }
        }
      }

      context.restore()
    }

    const drawParticles = (width, height, time, introAmount) => {
      const count = Math.round(280 * depthOfField)
      context.save()

      for (let particle = 0; particle < count; particle += 1) {
        const seed = particle * 91.17
        const x = ((Math.sin(seed) * 43758.5453) % 1 + 1) % 1 * width
        const y = ((Math.sin(seed * 1.31) * 43758.5453) % 1 + 1) % 1 * height
        const drift = reduceMotion ? 0 : Math.sin(time * 0.3 + seed) * 2.5

        context.globalAlpha = (0.12 + (particle % 7) * 0.025) * introAmount
        context.fillStyle = particle % 5 === 0
          ? glowColor
          : particle % 3 === 0
            ? secondaryColor
            : lineColor
        context.beginPath()
        context.arc(x + drift, y, particle % 13 === 0 ? 1.25 : 0.48, 0, Math.PI * 2)
        context.fill()
      }

      context.restore()
    }

    const draw = (now) => {
      const width = canvas.clientWidth
      const height = canvas.clientHeight
      const time = reduceMotion ? 0 : (now - startTime) / 1000
      const introAmount = intro
        ? Math.min(1, (now - startTime) / 2200)
        : 1
      const easedIntro = 1 - Math.pow(1 - introAmount, 3)

      context.clearRect(0, 0, width, height)
      context.save()
      context.globalCompositeOperation = 'screen'

      for (let layer = 0; layer < layers; layer += 1) {
        drawRibbon(width, height, time, layer)
      }

      drawParticles(width, height, time, easedIntro)

      context.restore()
      context.globalAlpha = 1

      if (!reduceMotion) frameId = window.requestAnimationFrame(draw)
    }

    const onPointerMove = (event) => {
      if (!mouseInteraction) return
      const rect = canvas.getBoundingClientRect()
      pointer.x = event.clientX - rect.left
      pointer.y = event.clientY - rect.top
      pointer.active = true
    }

    const onPointerLeave = () => {
      pointer.active = false
    }

    const onPointerDown = (event) => {
      if (!pulseOnClick) return
      const rect = canvas.getBoundingClientRect()
      pulse = { x: event.clientX - rect.left, started: performance.now() }
    }

    resize()
    frameId = window.requestAnimationFrame(draw)
    window.addEventListener('resize', resize)
    window.addEventListener('pointermove', onPointerMove, { passive: true })
    window.addEventListener('pointerleave', onPointerLeave)
    window.addEventListener('pointerdown', onPointerDown)

    return () => {
      window.cancelAnimationFrame(frameId)
      window.removeEventListener('resize', resize)
      window.removeEventListener('pointermove', onPointerMove)
      window.removeEventListener('pointerleave', onPointerLeave)
      window.removeEventListener('pointerdown', onPointerDown)
    }
  }, [glowColor, lineColor, secondaryColor, layers, twist, threads, fiberStyle, depthOfField, speed, hoverEffect, mouseInteraction, intro, pulseOnClick, lightMode])

  return <canvas ref={canvasRef} aria-hidden="true" className={className} />
}
