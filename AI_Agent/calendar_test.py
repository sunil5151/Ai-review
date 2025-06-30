import os
import datetime
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/calendar.readonly']

def get_calendar_service():
    creds = None
    # The file token.json stores the user's access and refresh tokens
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_info(eval(open('token.json').read()))
    # If there are no valid credentials available, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            # For local script usage, use a local redirect
            flow = Flow.from_client_secrets_file(
                'credentials.json',
                scopes=SCOPES,
                redirect_uri='urn:ietf:wg:oauth:2.0:oob'  # Use local redirect
            )
            # Generate authorization URL
            auth_url, _ = flow.authorization_url(prompt='consent')
            print(f"Please go to this URL and authorize the application: {auth_url}")
            
            # User will get an authorization code to copy/paste
            code = input("Enter the authorization code: ")
            flow.fetch_token(code=code)
            creds = flow.credentials
        # Save the credentials for the next run
        with open('token.json', 'w') as token:
            token.write(str(creds.to_json()))

    return build('calendar', 'v3', credentials=creds)

def list_todays_events():
    service = get_calendar_service()
    
    # Get today's date
    now = datetime.datetime.utcnow().isoformat() + 'Z'  # 'Z' indicates UTC time
    today_start = datetime.datetime.combine(datetime.datetime.today(), datetime.time.min).isoformat() + 'Z'
    today_end = datetime.datetime.combine(datetime.datetime.today(), datetime.time.max).isoformat() + 'Z'
    
    print('Getting today\'s calendar events')
    events_result = service.events().list(
        calendarId='primary',
        timeMin=today_start,
        timeMax=today_end,
        singleEvents=True,
        orderBy='startTime'
    ).execute()
    events = events_result.get('items', [])

    if not events:
        print('No events found for today.')
    for event in events:
        start = event['start'].get('dateTime', event['start'].get('date'))
        print(f"Event: {event['summary']}")
        print(f"Start: {start}")
        print("-------------------")

if __name__ == '__main__':
    list_todays_events()