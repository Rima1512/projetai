import os
import os.path
import base64
# pyrefly: ignore [missing-import]
from google.auth.transport.requests import Request
# pyrefly: ignore [missing-import]
from google.oauth2.credentials import Credentials
# pyrefly: ignore [missing-import]
from google_auth_oauthlib.flow import InstalledAppFlow
# pyrefly: ignore [missing-import]
from googleapiclient.discovery import build
# pyrefly: ignore [missing-import]
from googleapiclient.errors import HttpError

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly', 'https://www.googleapis.com/auth/gmail.modify']

def get_gmail_service(interactive=False):
    """
    Authenticates the user and returns the Gmail API service object.
    If interactive is False, does not start a new local login flow.
    """
    creds = None
    # Use absolute paths relative to this script's directory
    base_path = os.path.dirname(os.path.abspath(__file__))
    token_path = os.path.join(base_path, 'token.json')
    creds_path = os.path.join(base_path, 'credentials.json')

    # The file token.json stores the user's access and refresh tokens
    if os.path.exists(token_path):
        try:
            creds = Credentials.from_authorized_user_file(token_path, SCOPES)
        except Exception as e:
            print(f"Error loading token: {e}")
            creds = None
    
    # If there are no (valid) credentials available, let the user log in if interactive.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                with open(token_path, 'w') as token:
                    token.write(creds.to_json())
            except Exception as e:
                print(f"Error refreshing credentials: {e}")
                if not interactive:
                    return None
        else:
            if not interactive:
                return None
                
            if not os.path.exists(creds_path):
                print(f"Error: '{creds_path}' not found. Please follow instructions to get it from Google Cloud Console.")
                return None
            
            flow = InstalledAppFlow.from_client_secrets_file(creds_path, SCOPES)
            # Force account selection so user can switch accounts
            creds = flow.run_local_server(port=0, prompt='select_account')
        
            # Save the credentials for the next run
            with open(token_path, 'w') as token:
                token.write(creds.to_json())

    try:
        service = build('gmail', 'v1', credentials=creds)
        return service
    except HttpError as error:
        print(f'An error occurred: {error}')
        return None

def get_user_profile():
    """
    Fetches the profile info (email address) of the currently authenticated user.
    """
    service = get_gmail_service(interactive=False)
    if not service:
        return None
    try:
        profile = service.users().getProfile(userId='me').execute()
        return profile.get('emailAddress')
    except Exception as e:
        print(f"Error getting user profile: {e}")
        return None

def list_recent_emails(max_results=20):
    """
    Lists the most recent emails from the user's inbox.
    """
    service = get_gmail_service(interactive=False)
    if not service:
        return None

    try:
        results = service.users().messages().list(userId='me', maxResults=max_results, q='label:INBOX category:primary').execute()
        messages = results.get('messages', [])

        email_list = []
        for message in messages:
            msg = service.users().messages().get(userId='me', id=message['id']).execute()
            
            # Extract headers
            payload = msg.get('payload', {})
            headers = payload.get('headers', [])
            
            subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
            sender = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown Sender')
            
            # Get body
            parts = payload.get('parts', [])
            body = ""
            if not parts:
                body = payload.get('body', {}).get('data', '')
            else:
                # Find the text/plain part
                for part in parts:
                    if part['mimeType'] == 'text/plain':
                        body = part.get('body', {}).get('data', '')
                        break
            
            if body:
                body = base64.urlsafe_b64decode(body).decode('utf-8')

            # Parse date header
            date_header = next((h['value'] for h in headers if h['name'] == 'Date'), 'Unknown Time')
            try:
                # Basic cleanup: take the time or first few words
                clean_time = date_header.split(',')[1].strip() if ',' in date_header else date_header
                clean_time = ' '.join(clean_time.split()[:4])
            except:
                clean_time = date_header[:16]

            email_list.append({
                "id": message['id'],
                "sender": sender,
                "subject": subject,
                "content": body[:500],
                "category": "Analyzing...", 
                "unread": 'UNREAD' in msg.get('labelIds', []),
                "time": clean_time
            })
        
        return email_list

    except Exception as error:
        print(f'An error occurred: {error}')
        return []

def get_email_by_id(email_id):
    """
    Fetches a single email by its ID from Gmail.
    """
    service = get_gmail_service(interactive=False)
    if not service:
        return None

    try:
        msg = service.users().messages().get(userId='me', id=email_id).execute()
        payload = msg.get('payload', {})
        headers = payload.get('headers', [])
        
        subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
        sender = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown Sender')
        
        parts = payload.get('parts', [])
        body = ""
        if not parts:
            body = payload.get('body', {}).get('data', '')
        else:
            for part in parts:
                if part['mimeType'] == 'text/plain':
                    body = part.get('body', {}).get('data', '')
                    break
        
        if body:
            body = base64.urlsafe_b64decode(body).decode('utf-8')

        return {
            "id": email_id,
            "sender": sender,
            "subject": subject,
            "content": body
        }
    except Exception as error:
        print(f'An error occurred: {error}')
        return None

def send_gmail_reply(email_id: str, body: str) -> bool:
    """
    Sends a reply to the sender of the original email.
    """
    from email.message import EmailMessage
    
    service = get_gmail_service(interactive=False)
    if not service:
        print("No Gmail service. Cannot send email.")
        return False

    try:
        # Retrieve original email metadata for headers
        orig_msg = service.users().messages().get(userId='me', id=email_id, format='metadata', metadataHeaders=['Message-ID', 'Subject', 'From']).execute()
        thread_id = orig_msg.get('threadId')
        headers = orig_msg.get('payload', {}).get('headers', [])
        
        orig_sender = next((h['value'] for h in headers if h['name'].lower() == 'from'), '')
        orig_subject = next((h['value'] for h in headers if h['name'].lower() == 'subject'), '')
        message_id = next((h['value'] for h in headers if h['name'].lower() == 'message-id'), '')

        # Build reply subject (ensure it starts with Re:)
        reply_subject = orig_subject
        if not orig_subject.lower().startswith('re:'):
            reply_subject = f"Re: {orig_subject}"

        # Build email message
        msg = EmailMessage()
        msg.set_content(body)
        msg['To'] = orig_sender
        msg['Subject'] = reply_subject
        
        if message_id:
            msg['In-Reply-To'] = message_id
            msg['References'] = message_id

        # Encode the message in base64url format
        encoded_message = base64.urlsafe_b64encode(msg.as_bytes()).decode('utf-8')
        
        send_body = {
            'raw': encoded_message
        }
        if thread_id:
            send_body['threadId'] = thread_id

        # Send using the Gmail API
        service.users().messages().send(userId='me', body=send_body).execute()
        
        # Mark original message as read (remove UNREAD label if present)
        try:
            service.users().messages().batchModify(
                userId='me',
                body={
                    'ids': [email_id],
                    'removeLabelIds': ['UNREAD']
                }
            ).execute()
        except Exception as label_err:
            print(f"Failed to remove UNREAD label: {label_err}")

        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False

def archive_gmail_email(email_id: str) -> bool:
    """
    Archives an email by removing the INBOX label.
    """
    service = get_gmail_service(interactive=False)
    if not service:
        print("No Gmail service. Cannot archive email.")
        return False

    try:
        service.users().messages().batchModify(
            userId='me',
            body={
                'ids': [email_id],
                'removeLabelIds': ['INBOX']
            }
        ).execute()
        return True
    except Exception as e:
        print(f"Error archiving email: {e}")
        return False

