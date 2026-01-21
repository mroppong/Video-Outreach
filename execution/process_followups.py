import os
import datetime
from supabase import create_client
import resend
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))
resend.api_key = os.getenv("RESEND_API_KEY")
RAILWAY_DOMAIN = os.getenv("RAILWAY_PUBLIC_DOMAIN")

def send_followup(lead, next_step, subject, body):
    magic_link = f"https://{RAILWAY_DOMAIN}/watch?id={lead['id']}"
    print(f"Sending Follow-up Step {next_step} to {lead['email']}...")
    
    try:
        resend.Emails.send({
            "from": "Practicalia <me@practicalia.ch>",
            "to": lead['email'],
            "subject": subject,
            "html": f"<p>{body}</p><p><a href='{magic_link}'>Watch Video</a></p>",
            "reply_to": "me@practicalia.ch"
        })
        
        supabase.table('leads').update({
            "sequence_step": next_step, 
            "last_contact_date": datetime.datetime.now().isoformat()
        }).eq("id", lead['id']).execute()
        
        supabase.table('outreach_logs').insert({
            "lead_id": lead['id'],
            "event_type": "email_sent",
            "description": f"Sent Follow-up (Step {next_step})"
        }).execute()
        
        return True
    except Exception as e:
        print(f"Error sending to {lead['email']}: {e}")
        return False

def main():
    print("Checking for leads needing follow-up...")
    # Only target leads who haven't replied or booked
    response = supabase.table('leads').select("*").not_.in_('status', ['Replied', 'Lost', 'Meeting Booked']).execute()
    
    count = 0
    for lead in response.data:
        step = lead.get('sequence_step', 0)
        last_date = lead.get('last_contact_date')
        
        if not last_date:
            continue
            
        # Parse date (handling potential timezone info)
        try:
            last_date_obj = datetime.datetime.fromisoformat(last_date.replace('Z', '+00:00'))
            # If it's a naive datetime from the split in main.py, handle that
            # but fromisoformat is generally better if the format is consistent.
            # main.py used .split('+')[0] which is dangerous if it's naive vs aware.
            # We'll stick to a robust check.
            if last_date_obj.tzinfo:
                now = datetime.datetime.now(datetime.timezone.utc)
            else:
                now = datetime.datetime.now()
                
            days_diff = (now - last_date_obj).days
            
            if days_diff >= 3:
                if step == 1:
                    if send_followup(lead, 2, "Did you see this?", "Just bumping the video audit I sent."):
                        count += 1
                elif step == 2:
                    if send_followup(lead, 3, "One last thing", "I assume you're busy, so I'll stop reaching out."):
                        count += 1
        except Exception as e:
            print(f"Error processing lead {lead['id']}: {e}")
            
    print(f"Follow-up process complete. Emails sent: {count}")

if __name__ == "__main__":
    main()
