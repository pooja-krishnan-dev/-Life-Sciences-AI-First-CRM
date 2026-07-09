# AI-First Life Science CRM - HCP Module

A premium, state-of-the-art AI-First Customer Relationship Management (CRM) module tailored for Life Science sales representatives. This application features a **Log Interaction Screen** with a dual-input system: a real-time conversational chat interface managed by a **LangGraph AI Agent** and a structured editor form synced via **Redux Toolkit**.

The frontend is built using **Vite + React** with clean, premium **Vanilla CSS** (focusing on glassmorphism, HSL color tokens, and micro-animations) and the **Google Inter** font. The backend is built using **FastAPI** with **SQLAlchemy** and integrated with **LangGraph** (binding custom Python tools and utilizing **Groq's gemma2-9b-it** model).

---

## 🚀 Key Features

*   **Split-Screen Design**: Left side houses the conversational AI Agent Chat; Right side displays the interactive structured forms, history timeline, pending follow-ups, and product monographs.
*   **Real-time Form Sync**: As you chat with the AI (e.g., *"Met Dr. Chen today. Talked about CardioShield. Need to follow up next week to bring reprints"*), the agent invokes SQL tools in the background to log the interaction, and automatically populates/synchronizes the React form fields in real-time.
*   **LangGraph AI Agent & 5 Sales Tools**:
    1.  `search_hcp_tool`: Queries name/specialty to resolve database IDs.
    2.  `get_drug_info_tool`: Looks up product descriptions and prescribing guidelines.
    3.  `log_interaction_tool`: Parses discussion summaries, links product IDs, and automatically schedules follow-up tasks.
    4.  `edit_interaction_tool`: Modifies existing logs dynamically.
    5.  `schedule_followup_tool`: Schedules standalone tasks/reminders.
*   **Chronological Timeline**: Collapsible interactive logs showing historical meetings, follow-up alerts, and discussed products.
*   **Pending Tasks Dashboard**: Manage active follow-ups with instant checkbox updates synced to the DB.
*   **Drug Monograph Reference**: Prescribing guidelines and clinical details for CardioShield, NeuroMax, GlycoBlock, and OncoVane.
*   **Smart Fallback Mode**: If no `GROQ_API_KEY` is provided, the backend falls back to an offline rule-based extractor that invokes the exact same SQL tools, allowing fully functional mock evaluations!

---

## 🛠️ Project Structure

```text
Assignment/
├── backend/
│   ├── venv/                 # Python Virtual Environment
│   ├── config.py             # Environment configuration loading
│   ├── database.py           # SQLAlchemy setup and session provider
│   ├── models.py             # Database schemas (HCP, Product, Interaction, FollowUp)
│   ├── schemas.py            # Pydantic validation schemas
│   ├── tools.py              # LangGraph custom tools implementation
│   ├── agent.py              # LangGraph Agent State & Workflow definition
│   ├── seed.py               # Pre-populates database with mock data
│   ├── main.py               # FastAPI application entrypoint
│   ├── requirements.txt      # Python backend packages
│   └── test_agent.py         # CLI LangGraph test script
├── frontend/
│   ├── node_modules/         # Node dependencies
│   ├── src/
│   │   ├── store/
│   │   │   ├── index.js      # Redux store configuration
│   │   │   └── crmSlice.js   # Redux state & API Thunks
│   │   ├── App.jsx           # Main React UI Layout
│   │   ├── index.css         # Custom Vanilla CSS Design System
│   │   └── main.jsx          # React DOM mounting
│   ├── package.json          # Node scripts and dependencies
│   └── vite.config.js        # Vite configuration (proxying /api to port 8000)
└── README.md                 # Project documentation
```

---

## ⚙️ Installation & Setup

### Prerequisites
*   Python 3.10 or later (Tested on Python 3.14)
*   Node.js v18 or later (Tested on Node v24)
*   groq API Key (Optional but recommended - get it from [Groq Console](https://console.groq.com/))

### 1. Backend Configuration

1.  Navigate to the `backend` directory:
    ```bash
    cd backend
    ```

2.  Create and activate a virtual environment:
    ```bash
    # Windows
    python -m venv venv
    .\venv\Scripts\activate
    
    # macOS/Linux
    python3 -m venv venv
    source venv/bin/activate
    ```

3.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```

4.  Configure Environment Variables:
    Create a file named `.env` in the `backend/` directory:
    ```ini
    GROQ_API_KEY=gsk_your_groq_api_token_here
    DATABASE_URL=postgresql://postgres@localhost:5432/postgres
    GROQ_MODEL=gemma2-9b-it
    PORT=8000
    HOST=127.0.0.1
    ```
    *Note: If no `GROQ_API_KEY` is provided, the application runs in local fallback parser mode.*

5.  Initialize and Start the Database (PostgreSQL):
    The database should be PostgreSQL (as required by the assignment). If you don't have a local PostgreSQL running, you can start the included portable instance:
    ```powershell
    # To start the portable PostgreSQL server:
    .\pgsql\bin\pg_ctl.exe -D .\pgsql\data -l logfile start
    ```

6.  Seed the Database:
    ```bash
    python seed.py
    ```
    *This creates the database tables and populates baseline records in PostgreSQL.*

6.  Start the FastAPI Server:
    ```bash
    python main.py
    ```
    *The API will start running at `http://127.0.0.1:8000`.*

### 2. Frontend Configuration

1.  Navigate to the `frontend` directory:
    ```bash
    cd ../frontend
    ```

2.  Install packages:
    ```bash
    npm install
    ```

3.  Start the React Application:
    ```bash
    npm run dev
    ```
    *Vite will start the client on `http://localhost:3000` and automatically proxy requests to the backend.*

---

## 🧪 Running Integration Tests

To verify that the LangGraph workflow and 5 custom tools are operating correctly, execute the test script:

```bash
cd backend
.\venv\Scripts\python test_agent.py
```

This runs a CLI suite which:
1.  Clears and re-seeds the database.
2.  Tests name searches via `search_hcp_tool`.
3.  Queries drug prescribing info via `get_drug_info_tool`.
4.  Logs a natural language interaction via `log_interaction_tool` to parse fields and auto-schedule a follow-up task.
5.  Modifies logs via `edit_interaction_tool` and prints database results.
