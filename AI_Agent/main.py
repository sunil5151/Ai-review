from fastapi import FastAPI, HTTPException, Request
from calendar_service import CalendarService
import uvicorn

app = FastAPI(title="Calendar API")
calendar_service = CalendarService()

@app.get("/health")
async def health_check():
    return {"status": "ok"}

@app.get("/availability")
async def get_availability():
    try:
        free_slots = calendar_service.get_free_slots()
        return {"free_slots": free_slots}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/oauth2callback")
async def oauth2callback(request: Request):
    # In a real implementation, you would handle the OAuth callback here
    # This would include getting the code from the request and exchanging it for tokens
    return {"message": "Authentication successful! You can close this window."}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)