# pyrefly: ignore [missing-import]
from fastapi import FastAPI, HTTPException
# pyrefly: ignore [missing-import]
from fastapi.middleware.cors import CORSMiddleware
# pyrefly: ignore [missing-import]
from pydantic import BaseModel
from typing import List, Optional
import os
import json
# pyrefly: ignore [missing-import]
import uvicorn
from agent_logic import generate_email_draft, triage_email
from gmail_service import list_recent_emails, get_email_by_id, send_gmail_reply, archive_gmail_email, get_gmail_service, get_user_profile

DRAFTS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "drafts.json")

def load_saved_drafts():
    if os.path.exists(DRAFTS_FILE):
        try:
            with open(DRAFTS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading drafts: {e}")
            return {}
    return {}

def save_drafts(drafts):
    try:
        with open(DRAFTS_FILE, "w", encoding="utf-8") as f:
            json.dump(drafts, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"Error saving drafts: {e}")

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mock Database
emails = [
    {
        "id": 1,
        "sender": "Alex Rivera",
        "subject": "Project Deadline Update",
        "content": "Hi team, I wanted to discuss the timeline for the upcoming launch. We might need an extra week for the final QA pass. Let me know what you think.",
        "category": "Action Required",
        "unread": True,
        "time": "10:24 AM"
    },
    {
        "id": 2,
        "sender": "Sarah Chen",
        "subject": "Coffee next week?",
        "content": "Hey! It's been a while since we caught up. Are you free for coffee next Wednesday around 3 PM? I'd love to hear about your new project.",
        "category": "Personal",
        "unread": False,
        "time": "09:15 AM"
    }
]

class EmailUpdate(BaseModel):
    unread: Optional[bool] = None
    category: Optional[str] = None

class EmailSendRequest(BaseModel):
    content: str

@app.get("/auth/status")
async def auth_status():
    email = get_user_profile()
    if email:
        return {"authenticated": True, "email": email}
    return {"authenticated": False}

@app.post("/auth/login")
async def auth_login():
    try:
        service = get_gmail_service(interactive=True)
        if service:
            email = get_user_profile()
            return {"authenticated": True, "email": email}
    except Exception as e:
        print(f"Login error: {e}")
        raise HTTPException(status_code=500, detail=f"Authentication flow error: {str(e)}")
    raise HTTPException(status_code=400, detail="Authentication failed")

@app.post("/auth/logout")
async def auth_logout():
    base_path = os.path.dirname(os.path.abspath(__file__))
    token_path = os.path.join(base_path, 'token.json')
    if os.path.exists(token_path):
        try:
            os.remove(token_path)
        except Exception as e:
            print(f"Error removing token file: {e}")
            raise HTTPException(status_code=500, detail="Failed to log out")
    
    if os.path.exists(DRAFTS_FILE):
        try:
            save_drafts({})
        except Exception as e:
            print(f"Error clearing drafts: {e}")
            
    return {"status": "success"}

@app.get("/emails")
async def get_emails():
    service = get_gmail_service(interactive=False)
    if not service:
        raise HTTPException(status_code=401, detail="Authentication required")

    recent_emails = []
    try:
        real_emails = list_recent_emails()
        if real_emails is not None:
            # Perform triage on real emails
            for email in real_emails:
                email["category"] = triage_email(email["content"])
            recent_emails = real_emails
    except Exception as e:
        print(f"Gmail Error: {e}")
    
    if not recent_emails:
        # Fallback to mock data if Gmail service is unavailable
        recent_emails = [dict(email) for email in emails]
        
    # Load and merge saved drafts
    saved = load_saved_drafts()
    recent_ids = set()
    
    for email in recent_emails:
        str_id = str(email["id"])
        recent_ids.add(str_id)
        if str_id in saved:
            email["hasDraft"] = saved[str_id].get("hasDraft", True)
            email["draftContent"] = saved[str_id].get("draftContent", "")
            email["sent"] = saved[str_id].get("sent", False)
            email["archived"] = saved[str_id].get("archived", False)
            if saved[str_id].get("sent", False):
                email["unread"] = False

    # Append any saved drafts that are not in the recent list
    for str_id, draft_email in saved.items():
        if str_id not in recent_ids:
            recent_emails.append(draft_email)
            
    return recent_emails

@app.get("/emails/{email_id}")
async def get_email(email_id: int):
    for email in emails:
        if email["id"] == email_id:
            return email
    raise HTTPException(status_code=404, detail="Email not found")


@app.post("/generate-draft/{email_id}")
async def generate_draft(email_id: str): # Change to str since Gmail IDs are strings
    email_to_draft = None
    
    # Check mock data first (if id is numeric)
    if email_id.isdigit():
        for email in emails:
            if email["id"] == int(email_id):
                email_to_draft = email
                break
    
    # If not found in mock, try Gmail
    if not email_to_draft:
        email_to_draft = get_email_by_id(email_id)
    
    if not email_to_draft:
        raise HTTPException(status_code=404, detail="Email not found")
        
    draft = generate_email_draft(
        sender=email_to_draft["sender"],
        subject=email_to_draft["subject"],
        content=email_to_draft["content"]
    )
    
    # Save the draft content and email details to drafts.json
    drafts = load_saved_drafts()
    drafts[email_id] = {
        "id": email_id,
        "sender": email_to_draft["sender"],
        "subject": email_to_draft["subject"],
        "content": email_to_draft["content"],
        "category": triage_email(email_to_draft["content"]),
        "unread": email_to_draft.get("unread", True),
        "time": email_to_draft.get("time", "Unknown Time"),
        "hasDraft": True,
        "draftContent": draft,
        "sent": False
    }
    save_drafts(drafts)
    
    return {"draft": draft}

@app.post("/send-email/{email_id}")
async def send_email(email_id: str, request: EmailSendRequest):
    # Mock data check
    if email_id.isdigit():
        print(f"Mock send email {email_id} with content: {request.content}")
        # Save mock send status to drafts.json
        drafts = load_saved_drafts()
        if email_id in drafts:
            drafts[email_id]["sent"] = True
            drafts[email_id]["unread"] = False
            drafts[email_id]["draftContent"] = request.content
            save_drafts(drafts)
        return {"status": "success", "message": "Email sent (mocked)"}
        
    # Real Gmail send
    success = send_gmail_reply(email_id, request.content)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to send email via Gmail API")
        
    # Update drafts.json for real email
    drafts = load_saved_drafts()
    if email_id in drafts:
        drafts[email_id]["sent"] = True
        drafts[email_id]["unread"] = False
        drafts[email_id]["draftContent"] = request.content
        save_drafts(drafts)
    else:
        # Fallback if somehow sent without pre-generating
        email_to_draft = get_email_by_id(email_id)
        if email_to_draft:
            drafts[email_id] = {
                "id": email_id,
                "sender": email_to_draft["sender"],
                "subject": email_to_draft["subject"],
                "content": email_to_draft["content"],
                "category": triage_email(email_to_draft["content"]),
                "unread": False,
                "time": email_to_draft.get("time", "Unknown Time"),
                "hasDraft": True,
                "draftContent": request.content,
                "sent": True
            }
            save_drafts(drafts)

    return {"status": "success", "message": "Email sent successfully"}

@app.post("/archive-email/{email_id}")
async def archive_email(email_id: str):
    # Mock data check
    if email_id.isdigit():
        print(f"Mock archive email {email_id}")
        drafts = load_saved_drafts()
        if email_id in drafts:
            drafts[email_id]["archived"] = True
            save_drafts(drafts)
        else:
            # Create a mock entry if not present
            email_to_archive = None
            for email in emails:
                if email["id"] == int(email_id):
                    email_to_archive = email
                    break
            if email_to_archive:
                drafts[email_id] = {
                    "id": int(email_id),
                    "sender": email_to_archive["sender"],
                    "subject": email_to_archive["subject"],
                    "content": email_to_archive["content"],
                    "category": email_to_archive["category"],
                    "unread": email_to_archive["unread"],
                    "time": email_to_archive["time"],
                    "hasDraft": False,
                    "draftContent": "",
                    "sent": False,
                    "archived": True
                }
                save_drafts(drafts)
        return {"status": "success", "message": "Email archived (mocked)"}

    # Real Gmail archive
    success = archive_gmail_email(email_id)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to archive email via Gmail API")

    # Update drafts.json for real email
    drafts = load_saved_drafts()
    if email_id in drafts:
        drafts[email_id]["archived"] = True
        save_drafts(drafts)
    else:
        email_to_archive = get_email_by_id(email_id)
        if email_to_archive:
            drafts[email_id] = {
                "id": email_id,
                "sender": email_to_archive["sender"],
                "subject": email_to_archive["subject"],
                "content": email_to_archive["content"],
                "category": triage_email(email_to_archive["content"]),
                "unread": False,
                "time": email_to_archive.get("time", "Unknown Time"),
                "hasDraft": False,
                "draftContent": "",
                "sent": False,
                "archived": True
            }
            save_drafts(drafts)

    return {"status": "success", "message": "Email archived successfully"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
