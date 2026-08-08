# CircuitMind AI

**Local-first visual electronics project builder with an AI copilot.**

> **Idea → Design → Wire → Simulate → Code → Build → Learn**

CircuitMind turns a sentence into a complete electronics project: board, parts,
wiring, Arduino code, a bill of materials and step-by-step build instructions.
Every circuit is checked by a **deterministic validation engine** — the AI
proposes, the engine approves. No account, no cloud, no telemetry; everything
runs on your machine.

---

## ✨ What's in the box

| Feature | Description |
| --- | --- |
| 🤖 **AI Project Generator** | Describe an idea ("smart dustbin that opens automatically") and get a complete, validated project. Uses **LM Studio** or **Ollama** locally when available; a fully offline engine otherwise. |
| 🧩 **Visual Builder** | SVG canvas with 6 boards (Uno, Nano, Mega, ESP32, ESP8266, Pico), click-to-wire pins, drag-to-move, live pin colors (red = power, blue = signal). |
| 🔌 **Validation Engine** | 100% deterministic checks: pin conflicts, missing power/ground, power→signal mistakes, over/under-voltage, PWM requirements, motors without drivers, LEDs without resistors, I2C/SPI/UART protocol matching. |
| ⌨️ **Code ↔ Circuit Sync** | Arduino C++ generated from the wiring, with `#define`d pin constants. Change a wire and the code flags itself out of date — one click to regenerate. |
| 📋 **BOM** | Auto-generated parts list with quantities, required/optional flags, CSV export. |
| 🔧 **Build Mode** | Numbered wiring instructions ordered power-first, with a checklist and progress bar. |
| 💬 **AI Chat** | Ask anything about the current project; the assistant knows the circuit's validation state. |
| 📚 **Learning Mode** | Explain any component: what it is, why it's here, how it works, what happens if you remove it, common mistakes. |
| ✨ **Custom Components** | Create your own parts (pins, voltage, interface) — the validation engine treats them exactly like built-ins. |
| 📦 **~54 built-in components** | Boards, LEDs, resistors, sensors (DHT, HC-SR04, PIR, soil moisture…), displays (OLED, LCD, NeoPixel…), actuators (servo, relay, pump…), communication (HC-05, RC522, NRF24L01…) and power parts. |

## 🏗️ Architecture

```
Electron/React UI (this repo: Vite + React + TS + Tailwind)
        │  /api/v1/*
        ▼
   FastAPI Core (modular monolith)
        │
   ┌────┼────────────┬───────────────┐
   ▼    ▼            ▼               ▼
Circuit  AI Manager  Firmware      Build/BOM
Validator (LM Studio · Generator    services
          Ollama ·   (Arduino C++)
          offline)
        │
        ▼
  SQLite + files (offline-first)
```

**The most important decision:** the AI *proposes*, the deterministic engine
*validates*. The LLM outputs a structured project spec (parts + connections);
every pin is checked against real board/component data before it is accepted.
If the LLM's proposal fails, the engine either repairs it (drops bad wires,
fills in power rails) or falls back to a known-good template. AI can never
corrupt a project.

## 🚀 Run it

### ⚡ One click — no exe needed (Windows)

Download the source (**Code → Download ZIP**) or clone the repo, then
double-click **`start.bat`**. It installs dependencies, builds the UI and
launches the app — your browser opens `http://127.0.0.1:8123` automatically.

### Backend (Python 3.11+)

```bash
cd backend
py -m pip install -r ../requirements.txt
py -m uvicorn app.main:app --port 8123
```

Or from the repo root: `py run.py`

### Frontend (Node 20+)

```bash
cd frontend
npm install
npm run dev            # http://localhost:5173 (proxies /api → :8123)
```

### AI (optional, both fully optional)

- **Ollama** — `ollama pull qwen2.5:7b`; CircuitMind auto-discovers installed models.
- **LM Studio** — start the local server on `http://127.0.0.1:1234`.

Without either, the offline engine plans from project templates and answers
from the component knowledge base — everything still works.

## 🧪 Tests

```bash
cd backend
py -m pytest tests -q      # validation engine, planner, firmware sync
```

## 📁 Project layout

```
backend/app/
  boards.py          # 6 boards with full pin maps (digital/PWM/analog/I2C/SPI/UART)
  data/components.py # ~54 built-in parts + 15 project templates
  core/validation.py # deterministic validation engine (no AI)
  ai/                # provider interface (LM Studio/Ollama/offline) + planner + explainer
  firmware/arduino.py# Arduino C++ generator with sync-hash
  services/          # BOM + build-guide generators
  routers/           # projects, components, circuits, ai, …
  models.py          # SQLAlchemy models (Project, Component, ChatMessage)
backend/tests/       # 22 tests — validation rules, planner, firmware sync
frontend/src/
  components/        # canvas, sidebar, inspector, code/BOM/guide/chat panels
  store.ts           # Zustand store (circuit state, debounced save+validate)
  sync.ts            # client-side sync-hash (code ↔ circuit)
```

## 🗺️ Roadmap

- **V1.5** — more boards/parts, custom simulation models, MicroPython, project version history
- **V2** — community component sharing (`.cmc` files), KiCad export, optional cloud sync

## License

MIT — © 2026 Mahaveer
