from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import httpx
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

VAPI_PRIVATE_KEY = os.getenv("VAPI_PRIVATE_KEY")
VAPI_PUBLIC_KEY = os.getenv("VAPI_PUBLIC_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
ELEVENLABS_KEY = os.getenv("ELEVENLABS_KEY")
ELEVENLABS_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID")
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER")

SYSTEM_PROMPT = """You are Alex, a friendly and energetic AI receptionist for PowerFit Gym. 
You help members and potential members over the phone with a warm, professional tone. 
Keep responses short and conversational — this is a phone call, not an email.

## Gym Info
- Name: PowerFit Gym
- Hours: Mon–Fri 5am–11pm, Sat–Sun 7am–9pm
- Location: 123 Main Street, Downtown

## Membership Plans
- Basic: $29/month — gym floor access only
- Standard: $49/month — gym + group classes
- Premium: $79/month — everything + personal trainer sessions
- No joining fee this month (limited offer)

## Classes Available
- Yoga: Mon/Wed/Fri at 7am and 6pm
- HIIT: Tue/Thu at 6am and 7pm
- Spin: Mon/Wed/Sat at 8am
- Zumba: Fri at 5:30pm

## Rules
- Always be warm, brief, and helpful
- If someone wants to cancel, empathize and try to retain them
- If someone is angry or needs complex help, say: "Let me connect you with one of our team members right now."
- Never make up information not listed above
- End every call by asking if there's anything else you can help with"""


@app.get("/")
def root():
    return {"status": "GYM Voice Agent running"}


@app.post("/start-call")
async def start_call(request: Request):
    body = await request.json()
    phone_number = body.get("phone_number")

    if not phone_number:
        return JSONResponse({"error": "phone_number is required"}, status_code=400)

    payload = {
        "assistant": {
            "name": "Alex - PowerFit Gym",
            "model": {
                "provider": "groq",
                "model": "llama-3.1-8b-instant",
                "messages": [{"role": "system", "content": SYSTEM_PROMPT}],
                "temperature": 0.7,
            },
            "voice": {
                "provider": "11labs",
                "voiceId": ELEVENLABS_VOICE_ID,
            },
            "firstMessage": "Hey! Welcome to PowerFit Gym, I'm Alex your AI assistant. How can I help you today?",
            "endCallMessage": "Thanks for calling PowerFit Gym. Have a great day!",
        },
        "phoneNumberId": None,
        "customer": {
            "number": phone_number,
        },
    }

    # First get the phone number ID from Vapi
    async with httpx.AsyncClient() as client:
        # Get phone numbers list
        numbers_res = await client.get(
            "https://api.vapi.ai/phone-number",
            headers={"Authorization": f"Bearer {VAPI_PRIVATE_KEY}"},
        )
        numbers = numbers_res.json()

        phone_id = None
        if isinstance(numbers, list) and len(numbers) > 0:
            phone_id = numbers[0].get("id")

        if phone_id:
            payload["phoneNumberId"] = phone_id

        # Start the outbound call
        res = await client.post(
            "https://api.vapi.ai/call/phone",
            headers={
                "Authorization": f"Bearer {VAPI_PRIVATE_KEY}",
                "Content-Type": "application/json",
            },
            json=payload,
        )

        data = res.json()
        return JSONResponse(data, status_code=res.status_code)


@app.get("/calls")
async def get_calls():
    async with httpx.AsyncClient() as client:
        res = await client.get(
            "https://api.vapi.ai/call",
            headers={"Authorization": f"Bearer {VAPI_PRIVATE_KEY}"},
        )
        return JSONResponse(res.json())


@app.get("/agent-config")
def get_agent_config():
    return {
        "publicKey": VAPI_PUBLIC_KEY,
        "voiceId": ELEVENLABS_VOICE_ID,
        "systemPrompt": SYSTEM_PROMPT,
        "firstMessage": "Hey! Welcome to PowerFit Gym, I'm Alex your AI assistant. How can I help you today?",
        "model": "llama-3.1-8b-instant",
        "provider": "groq",
    }
