# Outreach Dispatcher SOP

## Goal
Manage the video outreach sequence, including sending initial videos, tracking engagement, and processing follow-ups.

## Inputs
- `lead_id`: The ID of the lead in Supabase.
- `loom_url`: The URL of the recorded Loom video.

## Tools
- `main.py`: The FastAPI application that handles webhooks, redirects, and cron jobs.

## Workflow
1. **Start Outreach**: Triggered via Retool to `/start-outreach`. Sends initial email with a magic link.
2. **Watch Tracking**: Lead clicks the magic link (`/watch`), which logs the click and redirects to Loom.
3. **Follow-ups**: A daily cron job triggers `/cron/process-followups` to send emails at Step 2 and 3 if no response.
4. **Replies**: Webhook at `/webhook/reply` stops the sequence when an email is received.

## Edge Cases
- **Missing Loom URL**: Redirects to the main website if no video is found.
- **Timezone shifts**: Follow-up logic currently uses local time comparison on the server.
