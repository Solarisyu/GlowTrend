# GlowTrend Frontend

React + TypeScript + Vite + Tailwind CSS + ECharts + Lucide React.

## Local development

Start the FastAPI backend from the repository root first:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Then start the frontend:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

The backend address defaults to `http://127.0.0.1:8000`. To override it,
copy `.env.example` to `.env.local` and change `VITE_API_BASE_URL`.
Never put DeepSeek API keys or database credentials in frontend
environment variables.

## Scripts

```powershell
npm run dev        # Vite development server
npm run build      # TypeScript check + production build
npm test           # Vitest unit tests
npm run preview    # Preview production build
```

## Pages

- `/` Overview — real PostgreSQL Dashboard from `GET /api/dashboard`:
  overview KPIs, brand and product rankings, yearly/monthly trends,
  category analysis, data-range notes, manual refresh, thresholds and
  loading/error/retry states. Local history and AI Analyst entry points
  remain below the Dashboard.
- `/analyst` AI Analyst — multi-turn chat, local history, retry on failure,
  inline SQL/validation/result panels, and Markdown answers.
- `/results` Query Results — SQL, validation status, fields, real result
  tables, truncation state, and data-driven ECharts charts.
- `/history` Query History — create/switch/open/delete local conversations.
- `/database` Database — explicit waiting state until the backend exposes
  a read-only schema endpoint. No schema data is fabricated.

## Data and privacy notes

- The browser only calls the FastAPI HTTP API. It never connects to
  PostgreSQL and never executes SQL directly.
- Conversation history is stored in the browser's `localStorage` for
  convenience. It is not a server-side persistent archive.
- The backend uses LangGraph `MemorySaver`, which is process-local. A
  backend restart can lose server-side conversation memory.
