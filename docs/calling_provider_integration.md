# Calling Provider Integration — Proposal & Architecture

## Overview

The Recruitment Management System includes a **consent-aware calling prototype** for managing candidate outreach. This module is a **simulation layer** — no actual phone calls are made, and no bulk automated calling is performed. All call records are stored as simulated entries for testing and workflow validation.

## Proposed Calling Provider

For future live implementation, we recommend integrating with a programmable voice/API calling provider such as:

| Provider | Use Case | Region | Notes |
|----------|----------|--------|-------|
| Twilio Voice | Programmable calls, SMS, consent tracking | Global | Mature API, India DND registry support |
| Exotel | IVR, click-to-call, call tracking | India | Local compliance, Indian mobile numbers |
| Knowlarity | Virtual numbers, call analytics | India | Enterprise-grade, TRAI compliance |
| Ozonetel | Cloud contact center, outbound calling | India | Campaign management, consent logs |

**Recommended provider for India-based operations:** Exotel or Knowlarity (local DND/NDNC compliance, Indian mobile number support).

## Integration Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     Recruitment Management System               │
│                                                                   │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐ │
│  │ Calling     │  │ Consent     │  │ Frequency Restriction   │ │
│  │ Dashboard   │  │ Management  │  │ Engine                  │ │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘ │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │              Calling Adapter (Future Integration)           │ │
│  │  • Map simulated CallLog → Provider API call                │ │
│  │  • Handle provider webhooks (call status, duration)         │ │
│  │  • Store provider response in CallLog.call_outcome          │ │
│  └─────────────────────────────────────────────────────────────┘ │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
                    ┌───────────────┐
                    │   Provider    │
                    │   API (REST)  │
                    └───────────────┘
```

### Data Flow (Live Implementation)

1. **Recruiter selects candidate** from Calling Dashboard (shortlisted applicants only).
2. **System checks consent** — call proceeds only if `consent_status = GIVEN` and not withdrawn.
3. **System checks frequency** — max 3 calls/day, min 2 hours between calls.
4. **Adapter initiates provider API call** to candidate's phone number.
5. **Provider webhook** returns call outcome (answered, no answer, busy, etc.).
6. **CallLog updated** with outcome, duration, and provider reference ID.

## Current Model: CallLog

| Field | Type | Description |
|-------|------|-------------|
| `applicant` | FK → Applicant | Candidate being called |
| `consent_status` | TextChoices | GIVEN / NOT_GIVEN / WITHDRAWN |
| `consent_recorded_at` | DateTime | When consent was given |
| `opt_out_at` | DateTime | When candidate opted out |
| `call_outcome` | TextChoices | ANSWERED / NO_ANSWER / BUSY / INVALID_NUMBER / CALLBACK_REQUESTED / INTERESTED / NOT_INTERESTED |
| `call_duration_seconds` | Integer | Duration of the call |
| `called_at` | DateTime | When the call was made |
| `simulated_call` | Boolean | True = simulated, False = live provider call |
| `operator_notes` | Text | Internal notes |

## Approvals Required for Live Implementation

Before switching from simulated to live calling, the following approvals and configurations are required:

### 1. Legal & Compliance
- **TRAI DND/NDNC Registration** — Register as a telemarketer with TRAI (India) and scrub numbers against the National Do Not Call registry.
- **Consent Records** — Maintain auditable proof of consent (timestamp, method, scope) for every candidate.
- **Opt-Out Mechanism** — Provide a working opt-out mechanism (missed call, SMS STOP, web portal).
- **Data Processing Agreement** — DPA with the calling provider covering candidate PII (phone, name).

### 2. Technical Approvals
- **Provider API Credentials** — API key, auth token, sender ID from the chosen provider.
- **Webhook Endpoint** — Public HTTPS endpoint to receive call status callbacks.
- **IP Whitelisting** — Whitelist provider IPs for outbound API calls.
- **Rate Limiting** — Configure provider rate limits to match system frequency restrictions.

### 3. Business Approvals
- **Calling Hours** — Define allowed calling windows (e.g., 9 AM–7 PM IST, no Sundays).
- **Call Purpose Disclosure** — Script for disclosing call purpose and obtaining verbal consent at call start.
- **Data Retention Policy** — Define how long call recordings and logs are retained.

## Security Considerations

- **PII Protection** — Phone numbers are candidate personal data; encrypt at rest and in transit.
- **Access Control** — Only authenticated recruiters with `EMPLOYER` or `ADMIN` role can initiate calls.
- **Audit Trail** — All call attempts, consent changes, and opt-outs are logged with timestamps.
- **No Bulk Calling** — System is designed for individual, consent-based calling only. No bulk/automated dialing.

## Migration Path from Simulated to Live

1. **Configure provider credentials** in `.env` (CALLING_PROVIDER_API_KEY, etc.).
2. **Implement CallingAdapter** class to wrap provider API.
3. **Replace `simulated_call=True`** with provider call initiation in `simulate_call` view.
4. **Add webhook endpoint** to receive call status updates from provider.
5. **Update `CallLog.call_outcome`** from provider response.
6. **Remove simulated-only constraint** — allow `simulated_call=False` for live calls.
