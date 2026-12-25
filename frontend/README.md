# STRIDE — Part 2: Road Integrity Command Platform (Frontend)

Modern dark command-centre web application built with **React**, **Vite**, **Tailwind CSS**, **React Router**, **Axios**, **Lucide React**, and **Recharts**, connected to the Part 1 FastAPI Intelligence Backend.

## Pages

1. **Command Center (`/`)**: KPI cards, schematic NetworkX road network graph, Recharts hazard distribution, recent alerts, sensor health overview, highest-risk roads, and inline road analysis.
2. **Intelligent Routing (`/routing`)**: NetworkX route planner comparing shortest-distance vs lowest-risk routes for `two_wheeler`, `car`, `heavy_vehicle`, and `ambulance` (with conservative routing policy).
3. **Municipal Intelligence (`/municipal`)**: Repair priority ranking with filter/sort, measured historical telemetry charts, separated forecast estimates (`INSUFFICIENT HISTORICAL DATA` when applicable), and sensor reliability diagnostics.
4. **Rider Safety (`/rider`)**: Driver-facing hazard, vehicle risk, experimental speed advisory, available measurements, and Web Speech API voice alerts on meaningful hazard changes.
5. **Sensor Intelligence (`/sensors`)**: TerraProbe Sentinel Tile v1.0 telemetry table, semantic rules (`OPEN`, `DEEP_SLEEP`, unavailable values), trust diagnostics, and historical telemetry charts.

## Installation

```powershell
cd frontend
npm install
```

## Configuration

Copy `.env.example` to `.env` (already configured for local development):

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

## Running the Frontend

1. Start the Part 1 FastAPI backend:
   ```powershell
   cd ..\backend
   .\.venv\Scripts\Activate.ps1
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```
2. Start the Vite dev server:
   ```powershell
   cd ..\frontend
   npm run dev
   ```
3. Open `http://127.0.0.1:5173` in your browser.

## Production Build

```powershell
npm run build
```
