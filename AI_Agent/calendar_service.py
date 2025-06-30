import os
import datetime
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/calendar.readonly']

class CalendarService:
    def __init__(self):
        self.service = self._get_calendar_service()
    
    def _get_calendar_service(self):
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
    
    def get_today_events(self):
        # Get today's date
        today_start = datetime.datetime.combine(datetime.datetime.today(), datetime.time.min).isoformat() + 'Z'
        today_end = datetime.datetime.combine(datetime.datetime.today(), datetime.time.max).isoformat() + 'Z'
        
        events_result = self.service.events().list(
            calendarId='primary',
            timeMin=today_start,
            timeMax=today_end,
            singleEvents=True,
            orderBy='startTime'
        ).execute()
        
        return events_result.get('items', [])
    
    def get_free_slots(self, start_time=None, end_time=None):
        # Default to today if no times provided
        if not start_time:
            start_time = datetime.datetime.combine(datetime.datetime.today(), datetime.time.min)
        if not end_time:
            end_time = datetime.datetime.combine(datetime.datetime.today(), datetime.time.max)
            
        start_time_str = start_time.isoformat() + 'Z'
        end_time_str = end_time.isoformat() + 'Z'
        
        # Get busy slots
        body = {
            "timeMin": start_time_str,
            "timeMax": end_time_str,
            "items": [{"id": "primary"}]
        }
        
        free_busy_request = self.service.freebusy().query(body=body).execute()
        busy_slots = free_busy_request['calendars']['primary']['busy']
        
        # Convert busy slots to free slots
        free_slots = []
        current_time = start_time
        
        for busy in busy_slots:
            busy_start = datetime.datetime.fromisoformat(busy['start'].replace('Z', '+00:00'))
            busy_end = datetime.datetime.fromisoformat(busy['end'].replace('Z', '+00:00'))
            
            # Add free slot before this busy slot if there's time
            if current_time < busy_start:
                free_slots.append({
                    "start": current_time.isoformat(),
                    "end": busy_start.isoformat()
                })
            
            # Move current time to after this busy slot
            current_time = busy_end
        
        # Add final free slot after all busy slots if there's time left
        if current_time < end_time:
            free_slots.append({
                "start": current_time.isoformat(),
                "end": end_time.isoformat()
            })
            
        return free_slots