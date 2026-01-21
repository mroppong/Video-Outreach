import os
import datetime
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from supabase import create_client
import resend
from pydantic import BaseModel

app = FastAPI()

# --- CONFIGURATION ---
# These will be set in Railway later
supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))
resend.api_key = os.getenv("RESEND_API_KEY")
RAILWAY_DOMAIN = os.getenv("RAILWAY_PUBLIC_DOMAIN")

# --- DATA MODELS ---
class OutreachPayload(BaseModel):
    lead_id: str
    loom_url: str

# --- ROUTES ---

@app.get("/")
def health_check():
    return {"status": "active", "service": "Practicalia Dispatcher"}

# 1. RETOOL TRIGGER (The "Send Video" Button)
@app.post("/start-outreach")
async def start_outreach(payload: OutreachPayload):
    # Update Lead with Loom URL and mark status
    supabase.table('leads').update({
        "loom_url": payload.loom_url,
        "sequence_step": 1, 
        "last_contact_date": datetime.datetime.now().isoformat(),
        "status": "Video Sent"
    }).eq("id", payload.lead_id).execute()

    # Fetch Lead Info
    response = supabase.table('leads').select("*").eq("id", payload.lead_id).execute()
    lead = response.data[0]
    
    # Send Email #1
    magic_link = f"https://{RAILWAY_DOMAIN}/watch?id={lead['id']}"
    
    try:
        resend.Emails.send({
            "from": "Practicalia <me@practicalia.ch>",
            "to": lead['email'],
            "subject": f"Video audit for {lead.get('business_name', 'your website')}",
            "html": f"""
                <p>Hi {lead.get('owner_name') or 'there'},</p>
                <p>I just recorded a quick video analysis of your website. I found a few simple fixes that could get you more leads.</p>
                <p><b><a href='{magic_link}'>Watch the 60-second video here</a></b></p>
                <p>Best,<br>Your Name</p>
            """,
            "reply_to": "me@practicalia.ch"
        })
        
        # Log it
        supabase.table('outreach_logs').insert({
            "lead_id": lead['id'],
            "event_type": "email_sent",
            "description": "Sent Video Email (Step 1)"
        }).execute()
        
        return {"status": "success"}
    except Exception as e:
        return {"status": "error", "detail": str(e)}

# 2. SMART REDIRECT (Magic Link)
@app.get("/watch")
async def watch_video(id: str):
    response = supabase.table('leads').select("loom_url, video_clicks").eq("id", id).execute()
    
    if not response.data or not response.data[0].get('loom_url'):
        return RedirectResponse("https://practicalia.ch")
    
    lead = response.data[0]
    new_count = (lead.get('video_clicks') or 0) + 1
    
    # Log Engagement
    supabase.table('leads').update({"video_clicks": new_count, "status": "Watching"}).eq("id", id).execute()
    supabase.table('outreach_logs').insert({
        "lead_id": id, 
        "event_type": "video_clicked", 
        "description": f"Click #{new_count}"
    }).execute()
    
    return RedirectResponse(lead['loom_url'])

# 3. DAILY FOLLOW-UP (Cron Job)
@app.post("/cron/process-followups")
async def process_followups():
    # Only target leads who haven't replied or booked
    response = supabase.table('leads').select("*").not_.in_('status', ['Replied', 'Lost', 'Meeting Booked']).execute()
    
    count = 0
    for lead in response.data:
        step = lead.get('sequence_step', 0)
        last_date = lead.get('last_contact_date')
        
        if not last_date: continue
        
        # Check if 3 days have passed
        days_diff = (datetime.datetime.now() - datetime.datetime.fromisoformat(last_date.split('+')[0])).days
        
        if days_diff >= 3:
            if step == 1:
                send_followup(lead, 2, "Did you see this?", "Just bumping the video audit I sent.")
                count += 1
            elif step == 2:
                send_followup(lead, 3, "One last thing", "I assume you're busy, so I'll stop reaching out.")
                count += 1
                
    return {"emails_sent": count}

def send_followup(lead, next_step, subject, body):
    magic_link = f"https://{RAILWAY_DOMAIN}/watch?id={lead['id']}"
    resend.Emails.send({
        "from": "Practicalia <me@practicalia.ch>",
        "to": lead['email'],
        "subject": subject,
        "html": f"<p>{body}</p><p><a href='{magic_link}'>Watch Video</a></p>",
        "reply_to": "me@practicalia.ch"
    })
    supabase.table('leads').update({"sequence_step": next_step, "last_contact_date": datetime.datetime.now().isoformat()}).eq("id", lead['id']).execute()

# 4. WEBHOOK (Stop on Reply)
@app.post("/webhook/reply")
async def handle_reply(request: Request):
    payload = await request.json()
    if payload.get('type') == 'email.received':
        email = payload['data']['from'][0]['email']
        supabase.table('leads').update({"status": "Replied", "sequence_step": 99}).eq("email", email).execute()
    return {"status": "ok"}