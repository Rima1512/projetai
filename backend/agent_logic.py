import os
# pyrefly: ignore [missing-import]
from openai import OpenAI
# pyrefly: ignore [missing-import]
from dotenv import load_dotenv

load_dotenv()

# Initialize Groq client if API key is present
# Using OpenAI-compatible interface
client = None
if os.getenv("GROQ_API_KEY"):
    client = OpenAI(
        api_key=os.getenv("GROQ_API_KEY"),
        base_url="https://api.groq.com/openai/v1"
    )

def generate_email_draft(sender: str, subject: str, content: str) -> str:
    """
    Generates a draft response using an LLM.
    If no API key is found, returns a high-quality template.
    """
    if client:
        try:
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": "You are an AI assistant helping the user draft email replies. Your task is to write a direct email reply to the sender, written from the perspective of the user (the recipient). The reply must be in the first-person ('I' or 'We'), address the sender directly, and sound professional yet personable. Do not write as an assistant (e.g. do not say 'On behalf of the user' or write introductory comments). Output only the email body, starting with the greeting and ending with a signature placeholder (like 'Best regards,\n[Your Name]'). Do not include any headers or text outside of the email itself."},
                    {"role": "user", "content": f"Write a direct reply to this email:\nFrom: {sender}\nSubject: {subject}\nContent: {content}"}
                ]
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"Error using LLM: {str(e)}. Falling back to template."

    # Fallback template logic
    if "deadline" in subject.lower() or "deadline" in content.lower():
        return f"Hi {sender.split()[0]},\n\nThanks for reaching out about the deadline. I've noted the update and will make sure our schedule reflects this. Let me know if there are any other changes we should be aware of.\n\nBest regards,\n[Your Name]"
    
    if "coffee" in content.lower() or "meeting" in content.lower():
        return f"Hi {sender.split()[0]},\n\nIt would be great to catch up! Wednesday sounds like it could work. Let me check my calendar and I'll confirm the exact time shortly.\n\nLooking forward to it,\n[Your Name]"
    
    return f"Hi {sender.split()[0]},\n\nThank you for your email. I've received your message regarding '{subject}' and am looking into it. I'll get back to you as soon as I have more information.\n\nBest,\n[Your Name]"

def triage_email(content: str) -> str:
    """
    Categorizes the email based on content using the LLM.
    Falls back to keyword matching if the LLM is unavailable.
    """
    if client:
        try:
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {
                        "role": "system", 
                        "content": (
                            "You are an email triage assistant. Classify the email content into exactly one of "
                            "these categories: 'Action Required', 'Security', 'Personal', or 'Informational'. "
                            "Provide ONLY the category name as your output. Do not include any other text."
                        )
                    },
                    {"role": "user", "content": f"Classify this email content:\n\n{content}"}
                ],
                max_tokens=10,
                temperature=0.0
            )
            category = response.choices[0].message.content.strip()
            for cat in ["Action Required", "Security", "Personal", "Informational"]:
                if cat.lower() in category.lower():
                    return cat
        except Exception as e:
            print(f"Error triaging email with LLM: {e}")

    content_lower = content.lower()
    if "urgent" in content_lower or "immediately" in content_lower or "deadline" in content_lower:
        return "Action Required"
    if "security" in content_lower or "alert" in content_lower:
        return "Security"
    if "coffee" in content_lower or "catch up" in content_lower:
        return "Personal"
    return "Informational"
