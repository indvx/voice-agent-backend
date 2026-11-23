# AI Voice Agent Project Roadmap

This roadmap is tailored specifically to the project architecture: **Exotel Telephony (India) + Pipecat AI + Deepgram STT/TTS + Groq/OpenAI LLM + FastAPI + PostgreSQL + React Dashboard**.

It is structured into **3 Milestones** across **9 Phases**, prioritized by technical dependencies so each phase delivers a testable component.

---

```text
                       PROJECT EXECUTION TRAJECTORY

  MILESTONE 1: Core Voice & Database (Phases 1 - 3)
  [Voice Stabilization] ──> [Database Completion] ──> [Turn-by-Turn Logging]
                                                                │
  MILESTONE 2: Business Logic & Automation (Phases 4 - 6)       ▼
  [Calendar & Booking]  ──> [Post-Call Processing] ──> [Follow-ups & Retries]
                                                                │
  MILESTONE 3: Operations & Production (Phases 7 - 9)           ▼
  [Human Handoff]       ──> [React Dashboard]      ──> [Deployment & DLT]
```

---

## Milestone 1: Voice Engine Stabilization & Data Persistence

### Phase 1: Real-Time Voice Pipeline Stabilization & Conversational Polish
**Goal**: Ensure calls feel natural, responsive, and grounded in real-world time without audio glitching or interruptions.

1. **Dynamic Temporal Grounding**:
   - Inject dynamic date, day of week, and local time (`Asia/Kolkata`) into the system prompt context at session start.
   - Ensures the LLM accurately understands relative dates (*"tomorrow afternoon"*, *"next Monday at 11 AM"*).
2. **Audio Stream Alignment**:
   - Match telephony audio settings: 8,000 Hz sample rate, 16-bit linear PCM/µ-law across Exotel WebSocket transport and Deepgram STT/TTS.
   - Prevent audio pitch shifting, clipping, and stream packet drops.
3. **Barge-in & Interruption Tuning**:
   - Configure Silero VAD sensitivity and Pipecat interruption handling so that when the caller starts speaking, bot TTS playback cancels immediately with low latency.
4. **Indian Accent & Speech Accuracy**:
   - Set Deepgram STT model to `nova-2` with `en-IN` (Indian English) language code to accurately capture Indian names, addresses, and phone numbers.

- **Deliverable**: A responsive voice assistant that accurately understands temporal questions and natural interruptions over Exotel.

---

### Phase 2: Database Schema Completion & Migration Strategy
**Goal**: Expand the database from basic customer/call tables to support the full operational lifecycle.

1. **Implement Missing Core Models**:
   - `call_transcripts`: Discrete turn-by-turn conversation records (UUID, `call_id`, `speaker`, `message`, `timestamp`).
   - `call_summaries`: AI-generated summaries, detected customer intent, and call outcomes.
   - `appointments`: Booking records with date, time, status, service, and external calendar event reference.
   - `leads`: Lead stage tracking (`new`, `qualified`, `converted`, `lost`) and customer interests.
   - `follow_ups`: Scheduled callbacks, reminder tasks, and retry counters.
   - `business_settings`: Business hours (JSONB), timezone, and dynamic greeting scripts.
2. **Database Optimization & Indexes**:
   - Unique index on `customers.phone_number` with E.164 normalization.
   - Unique index on `calls.call_sid` for rapid webhook matching.
   - Composite index on `follow_ups (status, scheduled_at)` for efficient polling.
3. **Alembic Migrations**:
   - Generate and apply versioned migration scripts to keep schema synchronized.

- **Deliverable**: Complete PostgreSQL schema ready to store all aspects of caller interactions.

---

### Phase 3: Live Turn-by-Turn Transcript Recording
**Goal**: Record every interaction turn as it happens during the call.

1. **In-Call Event Aggregation**:
   - Intercept completed user speech frames from STT and assistant speech frames from the LLM/TTS in Pipecat.
2. **Turn Persistence**:
   - Buffer or write turns directly to `call_transcripts` with millisecond timestamps.
   - Isolate database writes from the audio loop so network latency never disrupts audio streaming.

- **Deliverable**: Every call generates a searchable, turn-by-turn conversation history in the database.

---

## Milestone 2: Business Logic, Scheduling & Post-Call Automation

### Phase 4: Appointment Booking & Google Calendar Engine
**Goal**: Allow callers to inquire about availability and book appointments in real time during the conversation.

1. **Google Calendar API Integration**:
   - Implement `GoogleCalendarClient` using service account credentials.
   - Query free/busy blocks to determine open slots within business operating hours.
2. **LLM Function Tools**:
   - `check_availability(date, service_type)`: Returns open time slots for the customer.
   - `book_appointment(date, time, service_type, customer_notes)`: Locks the slot and creates the booking.
3. **Double-Booking & Conflict Protection**:
   - Validate slot availability immediately before confirming the booking to prevent race conditions.
4. **Multi-Store Persistence**:
   - Create calendar event in Google Calendar.
   - Insert confirmed record into PostgreSQL `appointments`.
   - Voice bot speaks a clear verbal confirmation (*"Your appointment is confirmed for Tuesday, Nov 24 at 3:00 PM"*).

- **Deliverable**: End-to-end voice appointment scheduling with real-time calendar synchronization.

---

### Phase 5: Asynchronous Post-Call Processing & AI Summarization
**Goal**: Automatically extract insights, qualify leads, and update records when a call terminates.

1. **Decoupled Call Finalization**:
   - Move post-call processing out of the WebSocket disconnection handler into an asynchronous background task (`fastapi.BackgroundTasks` or async worker).
   - Immediately close the telephony WebSocket and mark call status (`completed`, `failed`).
2. **LLM Summary & Intent Extraction**:
   - Send full transcript to the LLM with structured output schema (JSON):
     - **Summary**: 2-3 sentence overview of the conversation.
     - **Customer Intent**: e.g., `appointment_booking`, `pricing_inquiry`, `complaint`, `general_support`.
     - **Call Outcome**: e.g., `booked`, `callback_requested`, `ineligible`, `transferred`.
     - **Follow-up Needed**: Boolean and recommended action.
3. **Lead Stage Automation**:
   - Automatically promote/demote lead stage in `leads` based on conversation outcome.
   - Store results in `call_summaries`.

- **Deliverable**: Every completed call automatically receives an AI summary, intent categorization, and lead status update.

---

### Phase 6: Automated Follow-Ups, SMS Confirmations & Outbound Retries
**Goal**: Re-engage callers who didn't book and retry unanswered calls automatically.

1. **Scenario 1: Post-Call SMS Confirmations & Unbooked Follow-Ups**:
   - Send instant SMS confirmation via Exotel REST API upon appointment booking.
   - If a caller showed interest but didn't book, automatically insert a record into `follow_ups` and dispatch an SMS with a direct booking link.
2. **Scenario 2: Unanswered Outbound Call Retries**:
   - Track outbound call attempts.
   - If call status is `busy`, `no-answer`, or `failed`, increment attempt count and schedule next attempt in `follow_ups`.
   - Enforce maximum retry limits (e.g., max 3 attempts).
3. **Scheduled Task Worker**:
   - Lightweight cron/scheduler (APScheduler or Celery Beat) running every minute:
     - Fetches pending follow-ups where `scheduled_at <= NOW()`.
     - Executes SMS dispatch or outbound dialing via Exotel REST client.
     - Automatically cancels pending tasks if the customer books or opts out.

- **Deliverable**: Self-operating follow-up and retry pipeline requiring zero manual employee intervention.

---

## Milestone 3: Human Escalation, Dashboard & Production Launch

### Phase 7: Human Handoff & Live Escalation
**Goal**: Seamlessly route callers to a human team member when the AI cannot resolve the request.

1. **Escalation Triggers**:
   - Explicit caller request (*"I want to speak with a human"* / *"Transfer me to an agent"*).
   - High frustration detection or repeated failed tool calls.
2. **Telephony Call Transfer**:
   - Trigger Exotel call transfer/forwarding API to dial a configured employee phone number.
   - Play a polite transition prompt (*"Please hold while I transfer you to our front desk"*).
3. **Handoff Tracking**:
   - Mark call record with status `transferred` and log the transfer target.

- **Deliverable**: Reliable fallback mechanism ensuring complex queries reach human staff.

---

### Phase 8: Operations Management Dashboard (React)
**Goal**: Provide employees with a unified interface to monitor calls, manage appointments, and view leads.

1. **Analytics Overview**:
   - Metric cards: Total calls, conversion rate, completed appointments, pending follow-ups.
   - Call volume and duration charts.
2. **Call Logs & Detail View**:
   - Filterable list of inbound/outbound calls.
   - Interactive detail view: Audio playback, turn-by-turn chat transcript, AI summary, and intent badges.
3. **Appointments & Calendar View**:
   - Daily/weekly schedule view of booked appointments.
   - Ability to reschedule, confirm, or cancel bookings manually.
4. **Lead & Customer CRM**:
   - Profile view showing full caller history, previous calls, and notes.
   - Lead stage pipeline (Hot, Warm, Cold).
5. **Business & Agent Settings**:
   - Interface to adjust business operating hours, greeting prompt text, and voice model selection.

- **Deliverable**: Fully functioning web dashboard for business managers and receptionists.

---

### Phase 9: Testing, Compliance & Cloud Deployment
**Goal**: Harden the application for production workloads and regulatory compliance.

1. **Indian Telephony & TRAI/DLT Compliance**:
   - Register business headers and DLT templates for outbound calling and SMS.
   - Enforce regulatory calling window restrictions (9:00 AM – 9:00 PM).
   - Add call recording disclosure notice to the greeting.
   - Implement "Do Not Call" (DNC) list support to prevent unwanted dialing.
2. **Resilience & Edge-Case Testing**:
   - Simulated stress testing: Network dropouts, silent callers, audio latency spikes.
   - Concurrency testing: Handling multiple simultaneous inbound Exotel WebSocket streams.
3. **Containerization & Deployment**:
   - Multi-stage `Dockerfile` and `docker-compose.yml` for FastAPI and PostgreSQL.
   - Deploy backend to cloud infrastructure (AWS EC2 / Render) with HTTPS/WSS SSL certificates.
   - Configure centralized logging and error monitoring (Sentry).

- **Deliverable**: Secure, compliant, and production-deployed AI voice agent platform.

---

## Priority & Phase Execution Matrix

| Phase | Description | Complexity | Impact | Target Output |
|---|---|---|---|---|
| **Phase 1** | Voice Pipeline Stabilization & Audio Tuning | Medium | Critical | High-fidelity voice conversations with low latency |
| **Phase 2** | Database Schema Completion & Alembic | Medium | Critical | Full relational schema for all call artifacts |
| **Phase 3** | Turn-by-Turn Transcript Recording | Low | High | Granular conversational records |
| **Phase 4** | Google Calendar Booking Engine | High | Critical | Real-time appointment scheduling |
| **Phase 5** | Async Post-Call LLM Summarization | Medium | High | Automated intent, summary & lead qualification |
| **Phase 6** | Automated Follow-ups & Retry Scheduler | Medium | High | Zero-touch SMS and outbound recall automation |
| **Phase 7** | Human Agent Call Transfer | Medium | Medium | Escalation safety net for complex calls |
| **Phase 8** | React Operations Dashboard | High | High | Visual management tool for business staff |
| **Phase 9** | DLT Compliance, Hardening & Deployment | Medium | Critical | Live production system handling real customers |
