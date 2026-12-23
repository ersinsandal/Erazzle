# ERAZZLE — Project Report

**Project Title:** ERAZZLE — Time Travel & Trivia Game (*The Puzzle of Ages*)  
**Document Scope:** Initial report draft covering Sections 1–4 (Introduction, Related work, Requirements and scope, Design).

---

## 1. Introduction

ERAZZLE (*The Puzzle of Ages*) is a web-based time-travel and general-knowledge puzzle game centered on chronological reasoning rather than isolated date recall. Conventional trivia quizzes repeatedly ask the same pattern—*"In what year did event X happen?"*—which rewards rote memorization but leaves little room for deduction when a player does not know an exact date. Conversely, single-mechanic timeline games offer a stronger sense of historical sequence, yet can feel repetitive over longer sessions because every round follows the same card-ordering loop.

ERAZZLE addresses this gap by combining **four distinct temporal puzzle mechanics** inside one cohesive web application:

- **Time Traveler** — deduce which listed year satisfies a set of simultaneous "already happened / not yet happened" event clues.
- **Paradox** — inspect a set of dated events, spot the single corrupted year, and supply the true calendar year.
- **Time Gap** — estimate the exact number of calendar years separating two events whose years are hidden.
- **Classic Timeline** — arrange shuffled event cards from oldest to newest.

Across all four modes, players can deduce answers by relating unfamiliar events to milestones they already know, while concise post-round explanations reinforce learning without turning the game into a lecture or exam dashboard.

From a software engineering perspective, ERAZZLE also targets a recurring weakness of modern LLM-powered trivia prototypes. Many generative quiz demos send every player answer to a language model for grading, resulting in inconsistent scoring, unpredictable latency, recurring API costs, and complete failure without an internet connection. ERAZZLE enforces a strict separation of responsibilities:

1. **Deterministic pure-Python game engine:** All rule validation, round preparation (such as corrupting one year in Paradox or shuffling cards in Timeline), answer verification, and scoring execute deterministically on the server in pure Python.
2. **Gemini API as a bounded content provider only:** Structured JSON output from the Gemini API supplies candidate events and questions when the local pool lacks enough matching items. No playable question bank is hardcoded in the source repository, and the model never evaluates player answers or computes scores.
3. **Persistent local-first SQLite pool:** Every validated question is stored in SQLite for reuse across sessions, preventing duplicate calls for existing topics and enabling local offline play with saved content whenever internet access or an API key is unavailable.

---

## 2. Related work

Existing web games and quiz applications in this space generally fall into three categories, each solving part of the design problem while leaving key trade-offs open.

### 2.1 Chronological Ordering and Date-Guessing Games
Tabletop-inspired card games such as *Timeline* and browser games such as *Wikitrivia*, *Chronophoto*, and *YearGuessr* demonstrate that reasoning about relative time is engaging even when players do not know exact dates. However, these experiences typically center on a single gameplay loop (placing cards onto a line or estimating a single year on a slider) and rely on static, manually curated decks. Once a player exhausts a fixed deck—or wants to explore a niche interest such as spaceflight or console releases—content variety stalls.

### 2.2 General-Purpose Trivia Platforms
Platforms such as *Kahoot!*, *Quizizz*, and *Sporcle* offer wide topical coverage and fast web play, but their dominant interaction model is multiple-choice recall or free-text list matching. Temporal relationships between events are rarely first-class mechanics, and user-created quizzes vary sharply in structure and date consistency.

### 2.3 LLM-Powered Dynamic Quiz Prototypes
Recent generative quiz web apps use large language models to synthesize questions on arbitrary user-entered topics. While this solves the static-deck problem, naive implementations exhibit four engineering issues:
- **Non-deterministic grading:** Asking the LLM to judge answers produces inconsistent scores and hallucinated explanations.
- **Unverified logical constraints:** Valid JSON does not guarantee valid game logic (for example, a multiple-choice deduction puzzle where two options satisfy all clues, or a timeline with duplicate years).
- **Tight online coupling:** Generating fresh content on every page load or round wastes quota and breaks immediately offline.
- **Client-side answer exposure:** Sending full question objects to the browser leaks hidden years in network payloads or DOM attributes.

### 2.4 Positioning of ERAZZLE

| Dimension | Single-Mechanic Timeline Games | General Trivia Platforms | Naive LLM Quiz Prototypes | ERAZZLE |
|---|---|---|---|---|
| Temporal mechanics | 1 (ordering or year guess) | Mostly multiple-choice recall | Usually multiple-choice | **4 distinct temporal modes** |
| Topic flexibility | Fixed curated deck | Manual user quizzes | Dynamic custom topics | **7 categories + custom topics** |
| Answer checking & scoring | Deterministic | Deterministic | Often LLM-judged | **Deterministic pure Python** |
| Content validation | Manual | Manual | Minimal / prompt-only | **Schema + game-rule validation** |
| Content reuse & local offline play | Local or static bundle | Online-dependent | Online-dependent per run | **Persistent SQLite pool (DB-first)** |

ERAZZLE combines the topical breadth of structured AI generation with the reliability, fairness, and local playability of a traditional server-authoritative game engine.

---

## 3. Requirements and scope

### 3.1 Core Functional Requirements (v1)
1. **Four Playable Game Modes:** Distinct gameplay controls, validation rules, and scoring contracts for *Time Traveler*, *Paradox*, *Time Gap*, and *Classic Timeline*, plus brief how-to-play instructions.
2. **Game Personalization:** Selection of mode, category (`Mixed`, `History`, `Technology`, `Science`, `Cinema`, `Sports`, `Games`), optional custom topic (3–120 characters), difficulty (`Easy`, `Medium`, `Hard`), and round count (`5`, `10`, `20`, or a user-confirmed shorter game when the pool has fewer items).
3. **DB-First Pool & Bounded Gemini Generation:** Search active, unseen saved questions in SQLite first. Only call the Gemini API when saved content is insufficient, bounded by strict call budgets (max 2 provider calls per start, 12 s per-call timeout, 30 s preparation budget, stop on `429`/missing key). Never embed hardcoded playable questions in application source code.
4. **Deterministic Validation & Scoring:**
   - **Time Traveler:** `100` for the single valid option, `0` otherwise. Reject candidates with `0` or `2+` matching options.
   - **Paradox:** Python (not Gemini) corrupts exactly one event's displayed year per difficulty shift range; `40` points for spotting the corrupted card, `+60` (`100` total) for also entering the exact true year, `0` for choosing the wrong card.
   - **Time Gap:** `max(0, 100 - 5 × |correct_gap - guess|)` with non-negative integer guesses; near misses are clearly distinguished from exact matches.
   - **Classic Timeline:** `10` raw points per card in its exact chronological position, normalized to `0–100` using half-up integer rounding (`round_half_up`). Duplicate event years within a single card set are rejected.
5. **Session Persistence & Integrity:** Support page refresh without reshuffling cards/options or replaying answered rounds, idempotent game creation and answer submission (`409 ROUND_ALREADY_ANSWERED` on conflicting resubmission), explicit skip and abandon actions, and an end-of-game summary with full answer review.
6. **Local-First Offline Play:** When running the local Python/Flask server without internet access, players can start and complete games using previously saved SQLite questions. If the database is empty and Gemini is unavailable, the UI displays an honest empty-pool state instead of fabricated fallback content.
7. **Issue Reporting & Content Moderation (`/admin`):** Every round provides an unobtrusive "Report an Issue" action saved against the specific question version. A server-authenticated `/admin` interface (disabled by default, bootstrapped via CLI) supports reviewing reports, archiving items, creating immutable new question versions without altering completed game snapshots, and validating/applying JSON content exports and imports.
8. **CLI Operations & Data Portability:** Command-line utilities for database initialization (`db-init`), bounded Gemini pool generation (`generate-pool`), pool auditing (`content-validate`), admin account creation (`admin-create`), and safe SQLite backup/restore verification (`backup`, `restore-validate`).

### 3.2 Non-Functional Requirements
- **Historical Date Model:** Calendar-year precision with signed integer storage (`BCE < 0`, `CE > 0`, lower bound `10000 BCE`, no year `0`, no future planned events). Gaps across the BCE/CE boundary use a zero-free ordinal mapping (`ordinal(y) = y if y < 0 else y - 1`), so `1 BCE` to `1 CE` is `1` calendar year.
- **Security & Fair Play:** Signed cookie-based anonymous `player_id`, per-player session authorization, allow-listed public round DTOs (hidden years, true order, corrupted slot IDs, and future rounds are never sent before round completion), CSRF protection for cookie-authenticated mutations, parameterized SQL, escaped rendering, and strict server-side isolation of API keys.
- **Usability & Accessibility:** Plain English UI throughout, responsive layout verified across `320 px` to `1440 px` without horizontal overflow, `>= 44×44 px` touch targets, full keyboard operation across all four modes, touch Move Up/Move Down controls as a non-drag alternative for Classic Timeline, `aria-live` feedback announcements, and `prefers-reduced-motion` support.
- **Maintainability:** Simple, readable Python (`Flask`, standard library `sqlite3`, small single-purpose functions) and vanilla HTML/CSS/ES modules without unnecessary framework or ORM complexity.

### 3.3 Explicit Non-Goals (Out of Scope for v1)
To keep v1 focused and verifiable, the following are explicitly excluded and will not appear as placeholder or "coming soon" UI stubs:
- Real-time online multiplayer, global leaderboards, or anti-cheat infrastructure.
- Mandatory user accounts, social login, payments, or subscriptions.
- Model fine-tuning, vector databases, microservices, or per-answer LLM verification.
- Automated web-scraping fact-check pipelines during gameplay.
- Standalone browser-only offline PWA (client-side game engine/storage).

---

## 4. Design

### 4.1 System Architecture
ERAZZLE uses a lightweight layered monolith built on **Python + Flask**, **HTML/CSS/JavaScript ES modules**, **SQLite (`sqlite3`)**, and the **Google GenAI SDK**. Dependencies point strictly inward so pure game rules remain independent of HTTP, storage, and external providers:

```mermaid
flowchart TD
    UI["HTML / CSS / JS ES Modules"] --> API["Flask Pages & JSON API"]
    API --> ENGINE["Pure Python Game Engine (app/engine/)"]
    API --> SESSION["Game Session Service (app/game.py)"]
    API --> CONTENT["Content Pipeline (app/content.py)"]
    SESSION --> ENGINE
    SESSION --> DB["SQLite via sqlite3 (app/db.py)"]
    CONTENT --> ENGINE
    CONTENT --> DB
    CONTENT --> GEMINI["Gemini Provider (app/gemini.py)"]
```

- **`app/engine/` (Pure Python):** Date/ordinal helpers (`dates.py`), shared half-up normalization (`scoring.py`), and four isolated mode modules (`time_traveler.py`, `paradox.py`, `time_gap.py`, `classic_timeline.py`). Zero imports from Flask, SQLite, or Gemini.
- **`app/db.py` & `app/schema.sql` (Persistence):** Standard `sqlite3` with `PRAGMA foreign_keys = ON`, parameterized queries, WAL concurrency/busy timeout, and safe `PRAGMA user_version` schema migrations that never drop user data.
- **`app/gemini.py` & `app/prompts/` (Content Provider):** Single provider entry point (`generate_questions`) paired with a shared system prompt and four mode-specific structured JSON schemas.
- **`app/content.py` (Pool Orchestration):** DB-first lookup, canonical `dedup_key` / `family_key` deduplication, conflicting-year checks, and bounded Gemini fallback.
- **`app/routes*.py` & `app/game.py` (Web & Session Layer):** Jinja page rendering, signed session handling, idempotency, safe public DTO construction, and authenticated admin routes.

### 4.2 Game Rules and Scoring Design

| Mode | Core Input | Difficulty Scaling | Raw Score | Normalized Score | Key Invariant |
|---|---|---|---|---|---|
| **Time Traveler** | Select 1 of 4 years (`selected_year`) | 2–3 / 3–4 / 4–5 clues; tighter distractors | `100` or `0` | `100` or `0` | Exactly 1 of 4 options satisfies all `gte/gt/lt/lte` conditions |
| **Paradox** | Pick card + enter true year (`selected_slot_id`, `corrected_year`) | 4 / 5 / 6 cards; year shift 5–20 / 2–10 / 1–5 | `40` card + `60` year (`0` if wrong card) | `0`, `40`, or `100` | Python corrupts exactly 1 card; shifted year never collides with other cards |
| **Time Gap** | Non-negative integer (`guess_years`) | Iconic to less-known event pairs | `max(0, 100 - 5 × error)` | `0–100` | Zero-free ordinal calendar difference; order of events does not change score |
| **Classic Timeline** | Ordered card IDs (`ordered_slot_ids`) | 4 / 5 / 6 cards; closer dates | `10 × exact_positions` | `round_half_up(raw / max × 100)` | All event years strictly distinct; initial shuffle differs from solution |

Every round stores its fixed presentation (`presentation_json`) and hidden server answer key (`answer_key_json`) at game creation time. Public responses are assembled exclusively from allow-listed fields so hidden years and solutions cannot leak into HTML, `data-*` attributes, or JSON payloads before the round ends.

### 4.3 Data Model Design
The relational schema keeps filterable metadata in indexed SQL columns and mode-specific question/round structures in validated JSON columns:

- **`questions`:** Immutable versioned content rows (`id`, `family_key`, `version`, `mode`, `category`, `topic`, `difficulty`, `language`, `payload_json`, `origin`, `provider_model`, `created_at`, `active`). Editing an erroneous question inserts a new version row and deactivates the old row so completed games retain their exact historical reference.
- **`games`:** Player sessions (`id`, `player_id`, `start_key`, `settings_json`, `status`, `current_round`, `round_count`, `created_at`, `completed_at`).
- **`rounds`:** Fixed per-game round snapshots (`id`, `game_id`, `position`, `question_id`, `presentation_json`, `answer_key_json`, `status`) with `UNIQUE(game_id, position)`.
- **`answers`:** Single recorded submission per round (`id`, `round_id`, `answer_json`, `is_skipped`, `raw_score`, `max_raw_score`, `normalized_score`, `is_exact`, `answered_at`) enforced by `UNIQUE(round_id)`.
- **`reports`:** User issue reports linked to `question_id`, optional `round_id`, `player_id`, `reason_type`, `description`, moderation `status` (`open`, `reviewed`, `resolved`, `dismissed`), and `admin_note`.

### 4.4 Visual Identity and User Experience Design
ERAZZLE's interface follows a restrained dark-navy, antique-gold, and temporal-blue visual language defined centrally in `app/static/css/tokens.css`:

| Token | Hex | Role |
|---|---|---|
| `--bg` | `#0D1724` | Primary deep-navy canvas |
| `--surface` | `#142235` | Play stage and card surfaces |
| `--surface-raised` | `#1B2D43` | Interactive hover and raised panels |
| `--gold` | `#D9B875` | Primary brand accent and main CTA (paired with dark-navy text) |
| `--temporal-blue` | `#579CBB` | Secondary accent, selected options, focus rings |
| `--text` / `--muted` | `#F5F3EE` / `#A8B3C5` | High-contrast body and secondary copy |
| `--border` | `#304157` | Subtle 1 px structural dividers |
| `--success` / `--error` | `#79C7A0` / `#ED9494` | Feedback indicators (always paired with text/labels) |

The official ERAZZLE puzzle-clock emblem (`app/static/assets/logo.png`) anchors the favicon, header mark, and home hero while keeping the in-game screen compact and distraction-free. Each screen concentrates on one clear action: selecting a mode on `/`, configuring optional settings on `/play/setup`, solving one round at a time on `/games/<id>`, and reviewing answers on `/games/<id>/results`.

### 4.5 Current Baseline Status
The foundational layer of the design is already implemented in the repository:
- Flask application factory, environment configuration, static game catalog, signed anonymous session cookies, and initial page/API routes (`/`, `/play/setup`, `/games/<id>`, `/api/catalog`, `/api/content/availability`, initial `POST /api/games`).
- Initial SQLite schema (`questions`, `games`, `rounds`, `answers`), `db-init` CLI command, and parameterized pool storage/lookup helpers.
- Home screen with official ERAZZLE emblem and four mode cards, interactive game setup page (`setup.js`), and base game play shell (`game.html`, `game.css`).
- Pure-Python initial implementations for `dates.py`, `time_gap.py`, and `classic_timeline.py`, backed by a `pytest` suite (`23 passed, 13 xfailed` documenting edge-case QA findings queued for the next engine revision).
