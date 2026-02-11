# GradeGuard

GradeGuard is a Python desktop app for tracking courses, prioritizing deliverables, and generating structured study schedules.

It was built to automate semester planning by ranking assignments and optionally pushing study blocks into Google Calendar.

---

## Features

- Add courses and graded deliverables
- Automatically generate a priority list based on:
  - Due date
  - Assignment weight
  - Current grade
  - Minimum desired grade
  - Estimated completion time
- Generate study sessions to fit available calendar gaps
- Optional Google Calendar integration

---

## Important Notes (Calendar Integration)

- The app **does not auto-sync** with Google Calendar.
- It only reads/writes calendar data when you click the relevant button in the UI.
- When generating study sessions, the scheduler will fill **all open time gaps** it finds.
- If you do not want time scheduled during sleep, meals, etc., you must manually create events like:
  - "Sleep"
  - "Lunch"
  - "Dinner"
  - etc.

OAuth credentials and tokens are not included in this repository.

---

## Setup

### 1. Clone the repo

```bash
git clone <repo-url>
cd GradeGuard
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate:

**Windows**
```bash
venv\Scripts\activate
```

**Mac/Linux**
```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. (Optional) Enable Google Calendar API

- Create a Google Cloud project
- Enable Google Calendar API
- Download `credentials.json`
- Place it in the project directory

---

## Project Structure

- `MainGUI.py` – GUI / entry point  
- `GGClasses.py` – Core models  
- `GGFunctions.py` – Prioritization logic  
- `task_scheduler.py` – Study scheduling engine  
- `GoogleCalendarModule.py` – Calendar API logic  

---

## Run

```bash
python MainGUI.py
```

---

Built for personal use only.
