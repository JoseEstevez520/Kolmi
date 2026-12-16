import { encode } from 'uqr'

// The class invitation as a PNG, made in the browser from the instance's own invite link and class
// code. It is the image docs/brand-visuals.md describes: the honey aurora over a square, the logo,
// "Kolmi" and the slogan, the QR of the link, the link and the code.
//
// It is drawn on a canvas, not rasterised from the DOM: a DOM-to-image library has to re-render the
// Aurora's blurred, drifting lights and its `light-dark()` / `oklch()` colours itself, and does
// that differently in each browser. Here the same four tones (the app's `--aurora-*`, read in the
// light scheme so the image is the same whatever theme the admin uses), the same lights and the
// same wash are laid down by hand, so the picture is the same everywhere. The QR is `uqr`'s
// module matrix, drawn as squares.
const SIZE = 1080 // pixels; the layout below is in a 540 px square, drawn at 2x
const K = SIZE / 540

// A colour as [r, g, b, a] (0-255, 0-1), whatever syntax the browser computed it to. A canvas
// gradient fades to "transparent black", which dims the middle; fading to the same colour at zero
// alpha needs the numbers.
const scratch = document.createElement('canvas')
scratch.width = scratch.height = 1
function rgba(color) {
  const c = scratch.getContext('2d', { willReadFrequently: true })
  c.clearRect(0, 0, 1, 1)
  c.fillStyle = color
  c.fillRect(0, 0, 1, 1)
  const [r, g, b, a] = c.getImageData(0, 0, 1, 1).data
  return [r, g, b, a / 255]
}
const css = ([r, g, b, a]) => `rgba(${r},${g},${b},${a})`

// The Aurora's four lights (elastic-ui): where each rests, as fractions of the square.
const LIGHTS = [
  { token: '--aurora-1', top: -0.15, left: -0.15, size: 0.8 },
  { token: '--aurora-2', top: -0.05, right: -0.2, size: 0.75 },
  { token: '--aurora-3', top: 0.4, left: -0.1, size: 0.7 },
  { token: '--aurora-4', top: 0.55, right: -0.15, size: 0.7 },
]

function paintAurora(ctx, tones) {
  // The wash under the lights: the three first tones, a slanted blend at 18%.
  const wash = ctx.createLinearGradient(0, 0, SIZE, SIZE)
  ;[tones[0], tones[1], tones[2]].forEach((tone, i) => {
    const [r, g, b] = tone
    wash.addColorStop([0, 0.55, 1][i], css([r, g, b, 0.18]))
  })
  ctx.fillStyle = wash
  ctx.fillRect(0, 0, SIZE, SIZE)

  LIGHTS.forEach((light, i) => {
    const d = light.size * SIZE
    const x = light.left !== undefined ? light.left * SIZE : SIZE - d - light.right * SIZE
    const y = light.top * SIZE
    const [r, g, b, a] = tones[i]
    // A touch wider than the CSS light: its 3xl blur spreads the edge past the circle.
    const radius = (d / 2) * 1.12
    const gradient = ctx.createRadialGradient(x + d / 2, y + d / 2, 0, x + d / 2, y + d / 2, radius)
    gradient.addColorStop(0, css([r, g, b, a]))
    gradient.addColorStop(1, css([r, g, b, 0]))
    ctx.fillStyle = gradient
    ctx.fillRect(0, 0, SIZE, SIZE)
  })

  // The library's fine grain, so the soft gradients do not band.
  const tile = document.createElement('canvas')
  tile.width = tile.height = 128
  const t = tile.getContext('2d')
  const image = t.createImageData(128, 128)
  for (let p = 0; p < image.data.length; p += 4) {
    const v = Math.random() * 255
    image.data[p] = image.data[p + 1] = image.data[p + 2] = v
    image.data[p + 3] = 14
  }
  t.putImageData(image, 0, 0)
  ctx.fillStyle = ctx.createPattern(tile, 'repeat')
  ctx.fillRect(0, 0, SIZE, SIZE)
}

function loadImage(src) {
  return new Promise((resolve, reject) => {
    const image = new Image()
    image.onload = () => resolve(image)
    image.onerror = reject
    image.src = src
  })
}

/**
 * The invitation as a PNG blob.
 * @param {{ link: string, code: string, slogan: string, codeLabel: string }} content
 */
export async function invitationBlob({ link, code, slogan, codeLabel }) {
  await document.fonts?.ready

  // The tokens, as the light scheme computes them.
  const probe = document.createElement('div')
  probe.style.cssText = 'position:fixed;visibility:hidden;color-scheme:light'
  document.body.append(probe)
  const token = (prop, name) => {
    probe.style.setProperty(prop, `var(${name})`)
    return getComputedStyle(probe).getPropertyValue(prop)
  }
  const tones = LIGHTS.map((light) => rgba(token('color', light.token)))
  const fg = token('color', '--color-fg')
  const fgSecondary = token('color', '--color-fg-secondary')
  const sans = getComputedStyle(document.body).fontFamily
  const mono = token('font-family', '--font-mono')
  probe.remove()

  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = SIZE
  const ctx = canvas.getContext('2d')
  ctx.fillStyle = '#f8f7f4' // the page tone, under the lights
  ctx.fillRect(0, 0, SIZE, SIZE)
  paintAurora(ctx, tones)

  const logo = await loadImage('/logo.svg')
  const matrix = encode(link, { ecc: 'M', border: 0 })

  // One centred column: [logo, name and slogan], QR, [link, code]. Sizes are in the 540 px layout.
  const LOGO = 60
  const QR = 176
  const head = LOGO + 12 + 34 + 4 + 20
  const tail = 28 + 12 + 16 + 2 + 32
  const GAP = 24
  let y = (540 - (head + GAP + QR + GAP + tail)) / 2
  const cx = SIZE / 2
  ctx.textAlign = 'center'
  ctx.textBaseline = 'alphabetic'

  const logoH = LOGO * (logo.naturalHeight / logo.naturalWidth || 1)
  ctx.drawImage(logo, cx - (LOGO * K) / 2, y * K, LOGO * K, logoH * K)
  y += LOGO + 12

  ctx.fillStyle = fg
  ctx.font = `600 ${34 * K}px ${sans}`
  ctx.letterSpacing = `${-0.025 * 34 * K}px`
  ctx.fillText('Kolmi', cx, (y + 29) * K)
  ctx.letterSpacing = '0px'
  y += 34 + 4

  ctx.fillStyle = fgSecondary
  ctx.font = `400 ${14 * K}px ${sans}`
  ctx.fillText(slogan, cx, (y + 15) * K)
  y += 20 + GAP

  // The QR: whole pixels per module, so its edges stay sharp, and no tile behind it.
  const cell = Math.floor((QR * K) / matrix.size)
  const side = cell * matrix.size
  const x0 = Math.round(cx - side / 2)
  const y0 = Math.round(y * K)
  ctx.fillStyle = '#1b1b1b'
  matrix.data.forEach((row, r) =>
    row.forEach((dark, c) => {
      if (dark) ctx.fillRect(x0 + c * cell, y0 + r * cell, cell, cell)
    }),
  )
  y += QR + GAP

  // The link as people read it (the address), not the long invite it carries.
  ctx.fillStyle = fg
  ctx.font = `600 ${20 * K}px ${sans}`
  ctx.fillText(new URL(link).host, cx, (y + 22) * K)
  y += 28 + 12

  ctx.fillStyle = fgSecondary
  ctx.font = `400 ${12 * K}px ${sans}`
  ctx.fillText(codeLabel, cx, (y + 12) * K)
  y += 16 + 2

  ctx.fillStyle = fg
  ctx.font = `600 ${24 * K}px ${mono}`
  ctx.fillText(code, cx, (y + 24) * K)

  return new Promise((resolve, reject) => canvas.toBlob((blob) => (blob ? resolve(blob) : reject(new Error('png'))), 'image/png'))
}

export async function downloadInvitation(content) {
  const url = URL.createObjectURL(await invitationBlob(content))
  const a = document.createElement('a')
  a.href = url
  a.download = 'kolmi-invitation.png'
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
