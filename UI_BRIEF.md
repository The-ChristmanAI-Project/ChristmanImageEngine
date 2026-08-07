# ChristmanImageEngine — UI Builder Brief
## For Claude Design
### The Christman AI Project · Luma Cognify AI

---

## What You're Building

A single-file client.html for ChristmanImageEngine — TCAP's own AI image generation engine.
Connects to a local FastAPI server on http://localhost:8619.
Streams real-time generation progress via SSE (Server-Sent Events).
Match the look and feel of ChristmanVideoEngine exactly.

---

## Design Tokens — Use These Exactly

--bg-void:      #05060A
--bg-night:     #0B0E14   (page background)
--bg-panel:     #11151D   (cards)
--bg-panel-2:   #181D27   (raised/hover)
--fg-1:         #F4F6FA   (primary text)
--fg-2:         #C7CDD9   (body text)
--fg-3:         #8A93A4   (labels, captions)
--signal-teal:  #1FC8B8   (primary CTA, success)
--signal-amber: #F5A623   (warning)
--signal-green: #5BE881   (done)
--signal-red:   #FF4747   (error)

Fonts: "Cinzel" (display/headers), "Inter" (body/UI), "JetBrains Mono" (log stream)
Load via Google Fonts: Cinzel 500,600,700 + Inter 400,500,600,700,800 + JetBrains Mono 400,500,700

Glow effect: box-shadow: 0 0 0 1px rgba(31,200,184,0.55), 0 0 24px rgba(31,200,184,0.45)

---

## Layout

Two-column:
- Left panel (60%) — controls
- Right panel (40%) — log stream + output image

---

## LEFT PANEL CONTROLS

### 1. Prompt Textarea
Dark bg (--bg-panel), teal focus border, placeholder: "Describe your image..."
Min height: 120px

### 2. Style Selector (pill buttons, single select)
Options: steampunk | cinematic | tcap_brand | hope | clinical
Default active: steampunk
Active state: --signal-teal background + glow

### 3. Being Selector (pill buttons, single select)
Options: vega | alphavox | alphawolf | inferno | aegis | alphaden | derek
Default active: vega
Being accent colors (use as subtle left-border or dot on active):
  vega      → #1FC8B8
  alphavox  → #4DA3FF
  alphawolf → #1B5BFF
  inferno   → #FF6A2C
  aegis     → #8FD9FF
  alphaden  → #5BE881
  derek     → #1FC8B8

### 4. Platform Selector (pill buttons, single select)
Options: instagram | tiktok | linkedin | facebook | x | clapper
Default: instagram
Show auto-resolution label beneath:
  instagram → "1080x1350 · Portrait"
  tiktok    → "1080x1920 · Vertical"
  linkedin  → "1200x628 · Landscape"
  facebook  → "1200x628 · Landscape"
  x         → "1200x628 · Landscape"
  clapper   → "1080x1920 · Vertical"

### 5. Advanced Settings (collapsible panel)
  Steps: range slider 10-60, default 30, show value
  CFG Scale: range slider 1.0-20.0, step 0.5, default 7.5, show value
  Seed: number input, default -1, label "(−1 = random)"

### 6. Generate Button
Text: "GENERATE IMAGE" with lightning bolt icon
Full width, Cinzel font, --signal-teal background, glow on hover
While generating: disabled, text "Generating..." with pulsing dot
On error: brief red flash

---

## RIGHT PANEL — LOG STREAM

Terminal-style scrolling window.
Background: --bg-void
Font: JetBrains Mono
Format each line: [HH:MM:SS]  message

Color lines by k field from SSE:
  k="step" → --fg-3 (gray)
  k="ok"   → --signal-teal
  k="warn" → --signal-amber
  k="err"  → --signal-red
  k="done" → --signal-green
  k="sys"  → --fg-3, italic

Auto-scroll to bottom as lines arrive.
Clear log on new generation start.

---

## RIGHT PANEL — PROGRESS BAR

Teal fill (#1FC8B8) on dark track (#11151D)
Smooth CSS transition
Reset to 0% when new job starts
Show percentage label at end of bar

---

## RIGHT PANEL — OUTPUT IMAGE

Hidden until SSE "done" event fires.
Show generated image full-width, max-height 500px, object-fit: contain
Dark panel background behind image.

Buttons beneath image:
  [Download PNG]  → teal button → browser download from /api/output/{filename}
  [Regenerate]    → resend same payload, new random seed

---

## JAVASCRIPT — API CALLS

Health check on page load:
  GET http://localhost:8619/api/health
  If status="ok" → show green dot "ONLINE"
  If fail → show red dot "OFFLINE"

Generate flow:
  POST http://localhost:8619/api/render
  Body (JSON):
    {
      "prompt":   <textarea value>,
      "style":    <selected style>,
      "being":    <selected being>,
      "platform": <selected platform>,
      "steps":    <steps slider value as integer>,
      "cfg":      <cfg slider value as float>,
      "seed":     <seed input value as integer>
    }
  Response: { "jobId": "abc123..." }

SSE Stream:
  GET http://localhost:8619/api/render/{jobId}/stream
  
  event: log      → data: {k, s}     → append line to log, color by k
  event: progress → data: {progress} → update progress bar (0-100)
  event: done     → data: {outputUrl} → show image at localhost:8619 + outputUrl
  event: fail     → data: {s}        → show error in log (k="err"), flash button red

---

## HEADER BRANDING

Eyebrow (top):  "LUMA COGNIFY AI"  — Cinzel, tracked, --signal-teal, 11px uppercase
Title:          "CHRISTMAN IMAGE ENGINE"  — Cinzel, large (48px+), --fg-1
Subtitle:       "The Christman AI Project · AI That Empowers, Protects, and Redefines Humanity"
                — Inter, --fg-3, 14px
Health dot:     Top right corner — green "● ONLINE" or red "● OFFLINE"

---

## OUTPUT FILE

Single file: client.html
All CSS inside <style> tag
All JavaScript inside <script> tag
No external JS frameworks
Only external dependency: Google Fonts

Save to: /Users/EverettN/ChristmanImageEngine/client.html

---

Cardinal Rule 13: If generation fails, show the real error. Never hide a failure.
The Christman AI Project · Luma Cognify AI · Patent Pending TCAP-2026-001
