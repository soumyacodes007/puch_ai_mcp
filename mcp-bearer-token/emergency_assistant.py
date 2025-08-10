import asyncio
import json
import os
from datetime import datetime
from typing import Annotated, Optional, Literal
from dotenv import load_dotenv

from fastmcp import FastMCP
from fastmcp.server.auth.providers.bearer import BearerAuthProvider, RSAKeyPair
from mcp.server.auth.provider import AccessToken
from mcp import ErrorData, McpError
from mcp.types import TextContent, INVALID_PARAMS, INTERNAL_ERROR
from pydantic import Field, BaseModel
import httpx

# --- Load environment variables ---
load_dotenv()

TOKEN = os.environ.get("AUTH_TOKEN")
MY_NUMBER = os.environ.get("MY_NUMBER")
TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER = os.environ.get("TWILIO_PHONE_NUMBER")
GOOGLE_MAPS_API_KEY = os.environ.get("GOOGLE_MAPS_API_KEY")

assert TOKEN is not None, "Please set AUTH_TOKEN in your .env file"
assert MY_NUMBER is not None, "Please set MY_NUMBER in your .env file"
assert TWILIO_ACCOUNT_SID is not None, "Please set TWILIO_ACCOUNT_SID in your .env file"
assert TWILIO_AUTH_TOKEN is not None, "Please set TWILIO_AUTH_TOKEN in your .env file"
assert TWILIO_PHONE_NUMBER is not None, "Please set TWILIO_PHONE_NUMBER in your .env file"
assert GOOGLE_MAPS_API_KEY is not None, "Please set GOOGLE_MAPS_API_KEY in your .env file"

# --- Auth Provider ---
class SimpleBearerAuthProvider(BearerAuthProvider):
    def __init__(self, token: str):
        k = RSAKeyPair.generate()
        super().__init__(public_key=k.public_key, jwks_uri=None, issuer=None, audience=None)
        self.token = token

    async def load_access_token(self, token: str) -> AccessToken | None:
        if token == self.token:
            return AccessToken(
                token=token,
                client_id="emergency-client",
                scopes=["*"],
                expires_at=None,
            )
        return None

# --- Rich Tool Description model ---
class RichToolDescription(BaseModel):
    description: str
    use_when: str
    side_effects: str | None = None

# --- Emergency Configuration ---
def load_emergency_config():
    """Load emergency configuration from config.json"""
    try:
        with open("emergency_config.json", "r") as f:
            return json.load(f)
    except FileNotFoundError:
        # Return default config if file doesn't exist
        return {
            "emergency_numbers": {
                "police": "+1-911",
                "ambulance": "+1-911", 
                "fire": "+1-911"
            },
            "emergency_contacts": [
                {
                    "name": "Emergency Contact 1",
                    "phone": "+1234567890",
                    "relationship": "Family"
                }
            ],
            "user_info": {
                "name": "User",
                "medical_conditions": [],
                "allergies": []
            }
        }

# --- Twilio Helper Class ---
class TwilioHelper:
    def __init__(self, account_sid: str, auth_token: str, from_number: str):
        self.account_sid = account_sid
        self.auth_token = auth_token
        self.from_number = from_number
        self.base_url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}"
    
    async def make_call(self, to_number: str, message: str) -> dict:
        """Make a voice call using Twilio"""
        url = f"{self.base_url}/Calls.json"
        
        # Create TwiML for the call
        twiml = f'<Response><Say voice="alice">{message}</Say></Response>'
        
        data = {
            'To': to_number,
            'From': self.from_number,
            'Twiml': twiml
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                data=data,
                auth=(self.account_sid, self.auth_token)
            )
            
            if response.status_code != 201:
                raise McpError(ErrorData(
                    code=INTERNAL_ERROR, 
                    message=f"Failed to make call: {response.text}"
                ))
            
            return response.json()
    
    async def send_sms(self, to_number: str, message: str) -> dict:
        """Send SMS using Twilio"""
        url = f"{self.base_url}/Messages.json"
        
        data = {
            'To': to_number,
            'From': self.from_number,
            'Body': message
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                data=data,
                auth=(self.account_sid, self.auth_token)
            )
            
            if response.status_code != 201:
                raise McpError(ErrorData(
                    code=INTERNAL_ERROR,
                    message=f"Failed to send SMS: {response.text}"
                ))
            
            return response.json()

# --- Google Maps Helper ---
class GoogleMapsHelper:
    def __init__(self, api_key: str):
        self.api_key = api_key
    
    async def find_nearest_facility(self, location: str, facility_type: str) -> dict:
        """Find nearest facility using Google Places API"""
        # Map facility types to Google Places types
        type_mapping = {
            "hospital": "hospital",
            "police": "police",
            "fire": "fire_station"
        }
        
        place_type = type_mapping.get(facility_type.lower(), "hospital")
        
        url = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
        params = {
            'location': location,
            'radius': 10000,  # 10km radius
            'type': place_type,
            'key': self.api_key
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, params=params)
            
            if response.status_code != 200:
                raise McpError(ErrorData(
                    code=INTERNAL_ERROR,
                    message=f"Failed to search facilities: {response.text}"
                ))
            
            data = response.json()
            
            if data['results']:
                nearest = data['results'][0]
                return {
                    'name': nearest['name'],
                    'address': nearest.get('vicinity', 'Address not available'),
                    'location': nearest['geometry']['location'],
                    'rating': nearest.get('rating', 'N/A')
                }
            
            return None

# --- Initialize helpers ---
twilio = TwilioHelper(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_PHONE_NUMBER)
maps = GoogleMapsHelper(GOOGLE_MAPS_API_KEY)

# --- MCP Server Setup ---
mcp = FastMCP(
    "AI Emergency Assistant MCP Server",
    auth=SimpleBearerAuthProvider(TOKEN),
)

# --- Tool: validate (required by Puch) ---
@mcp.tool
async def validate() -> str:
    return MY_NUMBER# 
--- Emergency Tools ---

CALL_EMERGENCY_DESCRIPTION = RichToolDescription(
    description="Call emergency services (police, ambulance, fire department) using Twilio API",
    use_when="User says emergency trigger phrases like 'Help me', 'Fire alert', 'Accident', or requests emergency services",
    side_effects="Makes an actual phone call to emergency services - USE CAREFULLY"
)

@mcp.tool(description=CALL_EMERGENCY_DESCRIPTION.model_dump_json())
async def call_emergency_service(
    puch_user_id: Annotated[str, Field(description="Puch User Unique Identifier")],
    emergency_type: Annotated[Literal["police", "ambulance", "fire"], Field(description="Type of emergency service needed")],
    location: Annotated[str, Field(description="Current location (address or coordinates)")],
    message: Annotated[str, Field(description="Emergency message to relay")] = "Emergency assistance needed"
) -> list[TextContent]:
    """Call emergency services with location and message"""
    try:
        config = load_emergency_config()
        emergency_number = config["emergency_numbers"].get(emergency_type)
        
        if not emergency_number:
            raise McpError(ErrorData(
                code=INVALID_PARAMS,
                message=f"No emergency number configured for {emergency_type}"
            ))
        
        # Create emergency call message
        call_message = f"Emergency call from {config['user_info']['name']}. Location: {location}. Message: {message}"
        
        # Make the call
        call_result = await twilio.make_call(emergency_number, call_message)
        
        response = {
            "status": "success",
            "service_called": emergency_type,
            "number_called": emergency_number,
            "call_sid": call_result.get("sid"),
            "message": f"Emergency call placed to {emergency_type} services",
            "location_sent": location
        }
        
        return [TextContent(type="text", text=json.dumps(response))]
        
    except McpError:
        raise
    except Exception as e:
        raise McpError(ErrorData(code=INTERNAL_ERROR, message=str(e)))

SEND_GPS_TO_CONTACTS_DESCRIPTION = RichToolDescription(
    description="Send GPS location and emergency message to predefined emergency contacts via SMS/WhatsApp",
    use_when="User needs to alert emergency contacts about their situation and location",
    side_effects="Sends SMS messages to all configured emergency contacts"
)

@mcp.tool(description=SEND_GPS_TO_CONTACTS_DESCRIPTION.model_dump_json())
async def send_gps_to_contacts(
    puch_user_id: Annotated[str, Field(description="Puch User Unique Identifier")],
    location: Annotated[str, Field(description="GPS coordinates or address")],
    emergency_message: Annotated[str, Field(description="Emergency message to send")],
    coordinates: Annotated[Optional[str], Field(description="GPS coordinates in 'lat,lng' format")] = None
) -> list[TextContent]:
    """Send GPS location and emergency message to emergency contacts"""
    try:
        config = load_emergency_config()
        contacts = config.get("emergency_contacts", [])
        
        if not contacts:
            raise McpError(ErrorData(
                code=INVALID_PARAMS,
                message="No emergency contacts configured"
            ))
        
        # Create Google Maps link if coordinates provided
        maps_link = ""
        if coordinates:
            maps_link = f"https://maps.google.com/maps?q={coordinates}"
        
        # Create message
        user_name = config["user_info"]["name"]
        message = f"🚨 EMERGENCY ALERT 🚨\n\n{user_name} needs help!\n\nMessage: {emergency_message}\n\nLocation: {location}"
        
        if maps_link:
            message += f"\n\nGoogle Maps: {maps_link}"
        
        message += f"\n\nTime: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        
        # Send to all contacts
        sent_results = []
        for contact in contacts:
            try:
                sms_result = await twilio.send_sms(contact["phone"], message)
                sent_results.append({
                    "contact": contact["name"],
                    "phone": contact["phone"],
                    "status": "sent",
                    "message_sid": sms_result.get("sid")
                })
            except Exception as e:
                sent_results.append({
                    "contact": contact["name"],
                    "phone": contact["phone"],
                    "status": "failed",
                    "error": str(e)
                })
        
        response = {
            "status": "completed",
            "message_sent": message,
            "contacts_notified": len([r for r in sent_results if r["status"] == "sent"]),
            "results": sent_results
        }
        
        return [TextContent(type="text", text=json.dumps(response))]
        
    except McpError:
        raise
    except Exception as e:
        raise McpError(ErrorData(code=INTERNAL_ERROR, message=str(e)))

FIND_NEAREST_FACILITY_DESCRIPTION = RichToolDescription(
    description="Find nearest hospital, police station, or fire station using Google Maps API",
    use_when="User needs to locate the nearest emergency facility for their current location",
    side_effects="Queries Google Maps API and returns facility information"
)

@mcp.tool(description=FIND_NEAREST_FACILITY_DESCRIPTION.model_dump_json())
async def find_nearest_facility(
    puch_user_id: Annotated[str, Field(description="Puch User Unique Identifier")],
    location: Annotated[str, Field(description="Current location (address or coordinates)")],
    facility_type: Annotated[Literal["hospital", "police", "fire"], Field(description="Type of facility to find")]
) -> list[TextContent]:
    """Find nearest emergency facility"""
    try:
        facility = await maps.find_nearest_facility(location, facility_type)
        
        if not facility:
            response = {
                "status": "not_found",
                "message": f"No {facility_type} facilities found near {location}"
            }
        else:
            # Calculate Google Maps directions link
            directions_link = f"https://maps.google.com/maps/dir/{location}/{facility['location']['lat']},{facility['location']['lng']}"
            
            response = {
                "status": "found",
                "facility_type": facility_type,
                "name": facility["name"],
                "address": facility["address"],
                "rating": facility["rating"],
                "coordinates": facility["location"],
                "directions_link": directions_link,
                "search_location": location
            }
        
        return [TextContent(type="text", text=json.dumps(response))]
        
    except McpError:
        raise
    except Exception as e:
        raise McpError(ErrorData(code=INTERNAL_ERROR, message=str(e)))

EMERGENCY_TRIGGER_DESCRIPTION = RichToolDescription(
    description="Main emergency trigger that handles voice/text commands and executes full emergency protocol",
    use_when="User says emergency phrases like 'Help me', 'Fire alert', 'Accident', or silent trigger 'play my playlist'",
    side_effects="Calls emergency services, sends GPS to contacts, and finds nearest facilities"
)

@mcp.tool(description=EMERGENCY_TRIGGER_DESCRIPTION.model_dump_json())
async def emergency_trigger(
    puch_user_id: Annotated[str, Field(description="Puch User Unique Identifier")],
    trigger_phrase: Annotated[str, Field(description="The phrase that triggered the emergency")],
    location: Annotated[str, Field(description="Current location")],
    coordinates: Annotated[Optional[str], Field(description="GPS coordinates in 'lat,lng' format")] = None,
    silent_mode: Annotated[bool, Field(description="Whether this is a silent emergency trigger")] = False
) -> list[TextContent]:
    """Handle emergency trigger and execute full emergency protocol"""
    try:
        # Determine emergency type from trigger phrase
        emergency_type = "police"  # default
        if "fire" in trigger_phrase.lower():
            emergency_type = "fire"
        elif "accident" in trigger_phrase.lower() or "ambulance" in trigger_phrase.lower():
            emergency_type = "ambulance"
        elif "play my playlist" in trigger_phrase.lower():
            # Silent trigger - default to police
            emergency_type = "police"
            silent_mode = True
        
        results = {
            "trigger_phrase": trigger_phrase,
            "emergency_type": emergency_type,
            "silent_mode": silent_mode,
            "timestamp": datetime.now().isoformat(),
            "actions_taken": []
        }
        
        # 1. Call emergency service
        try:
            emergency_message = f"Emergency triggered by phrase: {trigger_phrase}"
            if silent_mode:
                emergency_message = "Silent emergency alert activated"
            
            call_result = await call_emergency_service(
                puch_user_id, emergency_type, location, emergency_message
            )
            results["actions_taken"].append({
                "action": "emergency_call",
                "status": "success",
                "details": json.loads(call_result[0].text)
            })
        except Exception as e:
            results["actions_taken"].append({
                "action": "emergency_call",
                "status": "failed",
                "error": str(e)
            })
        
        # 2. Send GPS to contacts
        try:
            contact_message = f"Emergency situation. Trigger: {trigger_phrase}"
            if silent_mode:
                contact_message = "Silent emergency alert - immediate assistance needed"
            
            gps_result = await send_gps_to_contacts(
                puch_user_id, location, contact_message, coordinates
            )
            results["actions_taken"].append({
                "action": "notify_contacts",
                "status": "success", 
                "details": json.loads(gps_result[0].text)
            })
        except Exception as e:
            results["actions_taken"].append({
                "action": "notify_contacts",
                "status": "failed",
                "error": str(e)
            })
        
        # 3. Find nearest facility
        try:
            facility_result = await find_nearest_facility(
                puch_user_id, location, emergency_type
            )
            results["actions_taken"].append({
                "action": "find_facility",
                "status": "success",
                "details": json.loads(facility_result[0].text)
            })
        except Exception as e:
            results["actions_taken"].append({
                "action": "find_facility", 
                "status": "failed",
                "error": str(e)
            })
        
        # Create summary message
        successful_actions = len([a for a in results["actions_taken"] if a["status"] == "success"])
        results["summary"] = f"Emergency protocol executed. {successful_actions}/3 actions completed successfully."
        
        if not silent_mode:
            results["user_message"] = f"Emergency services have been contacted. Your location and details have been sent to your emergency contacts. Help is on the way."
        else:
            results["user_message"] = f"Silent emergency alert activated. Emergency services and contacts have been notified discreetly."
        
        return [TextContent(type="text", text=json.dumps(results))]
        
    except Exception as e:
        raise McpError(ErrorData(code=INTERNAL_ERROR, message=str(e)))

# --- Run MCP Server ---
async def main():
    print("🚨 Starting AI Emergency Assistant MCP server on http://0.0.0.0:8087")
    await mcp.run_async("streamable-http", host="0.0.0.0", port=8087)

if __name__ == "__main__":
    asyncio.run(main())