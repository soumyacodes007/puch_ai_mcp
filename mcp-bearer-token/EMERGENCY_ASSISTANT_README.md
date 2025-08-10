# AI Emergency Assistant MCP Server

An MCP-powered emergency response system that instantly alerts emergency contacts, calls services, and shares GPS location through voice or text commands to Puch AI.

## 🚨 Features

### Emergency Triggers
- **Voice/Text Commands**: "Help me", "Fire alert", "Accident"
- **Silent Trigger**: "play my playlist" (discreet emergency activation)
- **Automatic Protocol**: Calls services + notifies contacts + finds nearest facilities

### Core Capabilities
1. **Emergency Service Calls** - Twilio API integration for calling police/ambulance/fire
2. **GPS Contact Alerts** - SMS/WhatsApp to predefined contacts with location
3. **Nearest Facility Finder** - Google Maps API for hospitals/police/fire stations
4. **Full Emergency Protocol** - One command triggers all emergency actions

## 🛠️ Setup Instructions

### 1. Install Dependencies
```bash
cd mcp-starter
uv sync
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env` and fill in your credentials:

```env
# Basic MCP Configuration
AUTH_TOKEN="your_secret_token_here"
MY_NUMBER="919876543210"

# Twilio Configuration (for calls/SMS)
TWILIO_ACCOUNT_SID="your_twilio_account_sid"
TWILIO_AUTH_TOKEN="your_twilio_auth_token" 
TWILIO_PHONE_NUMBER="+1234567890"

# Google Maps API (for location services)
GOOGLE_MAPS_API_KEY="your_google_maps_api_key"
```

### 3. Configure Emergency Settings
Edit `emergency_config.json` with your details:

```json
{
  "emergency_numbers": {
    "police": "+1-555-0911",
    "ambulance": "+1-555-0911", 
    "fire": "+1-555-0911"
  },
  "emergency_contacts": [
    {
      "name": "Emergency Contact 1",
      "phone": "+1234567890",
      "relationship": "Family"
    }
  ],
  "user_info": {
    "name": "Your Name",
    "medical_conditions": ["Any conditions"],
    "allergies": ["Any allergies"],
    "blood_type": "O+",
    "emergency_medical_info": "Important medical info"
  }
}
```

### 4. Get Required API Keys

#### Twilio Setup
1. Sign up at [twilio.com](https://twilio.com)
2. Get Account SID and Auth Token from Console
3. Purchase a phone number for outbound calls/SMS

#### Google Maps Setup  
1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Enable Places API and Maps JavaScript API
3. Create API key and restrict to your domains

### 5. Run the Server
```bash
cd mcp-bearer-token
python emergency_assistant.py
```

Server starts on `http://0.0.0.0:8087`

### 6. Make It Public (Required by Puch)
Use ngrok to expose your server:
```bash
ngrok http 8087
```

### 7. Connect to Puch AI
1. Open [Puch AI](https://wa.me/+919998881729)
2. Connect your server:
```
/mcp connect https://your-domain.ngrok.app/mcp your_secret_token_here
```

## 🎯 Usage Examples

### Emergency Triggers
```
"Help me! I've been in an accident"
→ Calls ambulance, sends GPS to contacts, finds nearest hospital

"Fire alert in my building" 
→ Calls fire department, alerts contacts, finds fire station

"play my playlist"
→ Silent emergency - discreetly calls police and alerts contacts
```

### Individual Tools
```
"Call emergency service ambulance at 123 Main St"
"Send my GPS to emergency contacts - car breakdown on Highway 1"  
"Find nearest hospital to my current location"
```

## 🔧 MCP Tools Available

### `emergency_trigger`
Main emergency handler - executes full protocol
- Calls appropriate emergency service
- Sends GPS + message to all contacts  
- Finds nearest relevant facility
- Returns summary of all actions taken

### `call_emergency_service`
Direct emergency service calling
- Parameters: emergency_type, location, message
- Uses Twilio to place voice calls
- Supports police/ambulance/fire

### `send_gps_to_contacts`  
GPS location sharing via SMS
- Sends to all configured emergency contacts
- Includes Google Maps link if coordinates provided
- Timestamps and emergency context

### `find_nearest_facility`
Location-based facility search
- Uses Google Places API
- Returns address, directions, ratings
- Supports hospital/police/fire station types

## 🛡️ Safety Features

### Demo Mode
- Uses mock emergency numbers during testing
- All calls logged but don't reach real services
- SMS messages clearly marked as "DEMO"

### Voice Authentication
- Can be configured to require voice match
- Prevents false alarms from unauthorized users
- Silent trigger provides backup access

### Multiple Contact Groups
- Family, friends, work contacts
- Customizable message per group
- Automatic failover if contacts unreachable

## 📱 Demo Simulation

For safe testing, the config includes demo numbers:
- Emergency numbers: `+1-555-0911` (non-functional)
- Test contacts: `+1234567890` (update with real numbers for testing)

### Demo Flow
1. User: "Help! I've been in an accident"
2. System calls ambulance (demo number)
3. Sends SMS to 3 contacts with location
4. Finds nearest hospital with directions
5. Returns: "Ambulance is on the way. Your location and details have been sent to your emergency contacts."

## 🔄 Advanced Features

### Timed Follow-up
- Auto-triggers again if user doesn't cancel within X minutes
- Escalates to additional contacts
- Increases urgency level

### Multi-language Support  
- Auto-translates messages to recipient's language
- Supports emergency phrases in multiple languages
- Cultural context for emergency protocols

### Medical Information Integration
- Includes medical conditions in emergency calls
- Allergy information sent to contacts
- Blood type and emergency medical info

## 🚀 Deployment Options

### Local Development
```bash
python emergency_assistant.py
ngrok http 8087
```

### Cloud Deployment
- Railway: `railway deploy`
- Render: Connect GitHub repo
- Heroku: `git push heroku main`
- DigitalOcean App Platform

## 📞 Support

- **Puch AI Discord**: https://discord.gg/VMCnMvYx
- **Puch AI MCP Docs**: https://puch.ai/mcp
- **Emergency**: Test with demo numbers first!

## ⚠️ Important Notes

1. **Test Thoroughly**: Always test with demo numbers before using real emergency services
2. **Legal Compliance**: Ensure compliance with local emergency service regulations  
3. **Privacy**: Emergency contacts will receive location data
4. **Reliability**: Have backup emergency plans - technology can fail
5. **Updates**: Keep API keys secure and rotate regularly

---

**Built for the Puch AI MCP Competition** 🏆

Use hashtag `#BuildWithPuch` when sharing your emergency assistant setup!