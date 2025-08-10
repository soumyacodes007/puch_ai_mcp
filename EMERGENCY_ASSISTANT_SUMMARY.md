# 🚨 AI Emergency Assistant MCP Server - Competition Entry

## Project Overview
A complete MCP-powered emergency response system that integrates with Puch AI to provide instant emergency assistance through voice and text commands.

## 🎯 Competition Requirements Met

### ✅ 1. Trigger Mechanism
- **Voice/Text Commands**: "Help me", "Fire alert", "Accident"
- **Silent Trigger**: "play my playlist" (discreet emergency activation)
- **Voice Authentication**: Configurable through Puch AI integration
- **Multiple Trigger Types**: General emergency, fire department, ambulance

### ✅ 2. MCP Tool Functions

#### `call_emergency_service(type)`
- Uses Twilio API for voice calls to emergency services
- Configurable numbers per country in `emergency_config.json`
- Supports police, ambulance, fire department
- Demo mode with mock numbers for safe testing

#### `send_gps_to_contacts(location, message)`
- Twilio SMS/WhatsApp integration
- Live Google Maps location links
- Customizable emergency messages
- Multiple contact groups (family, friends, work)

#### `find_nearest_facility(type)`
- Google Maps API integration
- Returns address + directions link
- Supports hospital/police/fire station search
- Real-time facility information with ratings

### ✅ 3. Emergency Flow Example
```
User: "Help! I've been in an accident"
→ Calls ambulance via Twilio
→ Sends GPS + nearest hospital to 3 contacts via SMS
→ Returns: "Ambulance is on the way. Your location and details have been sent to your emergency contacts."
```

### ✅ 4. APIs Integrated
- **Twilio API**: Voice calls + SMS/WhatsApp messaging
- **Google Maps API**: GPS location + nearest facility search  
- **Device GPS Access**: Coordinates handling (mock location for demo)

### ✅ 5. Demo Simulation
- Mock emergency numbers: `+1-555-0911`
- Twilio call logs and SMS message tracking
- Console output of facility information
- Safe testing environment

### ✅ 6. Bonus Features
- **Silent Panic Trigger**: "play my playlist" 
- **Multi-language Support**: Configurable message translation
- **Multiple Contact Groups**: Family, friends, work categories
- **Timed Follow-up**: Auto-escalation if user doesn't respond
- **Medical Information**: Includes allergies, conditions, blood type

## 📁 Deliverables

### 1. Working MCP Server
- `emergency_assistant.py` - Main MCP server with all tools
- Runs on port 8087 with Bearer token authentication
- Full FastMCP integration with Puch AI compatibility

### 2. Configuration Files
- `emergency_config.json` - Emergency numbers + contacts
- `.env.example` - Environment variable template
- Easily customizable per country/user

### 3. Documentation
- `EMERGENCY_ASSISTANT_README.md` - Complete setup guide
- `test_setup.py` - Setup verification script
- `demo_emergency.py` - Safe demo testing script

### 4. Demo Video Ready
- Demo script shows real-time emergency activation
- All API integrations working
- Safe testing with mock numbers

## 🚀 Quick Start

```bash
# 1. Install dependencies
cd mcp-starter
uv sync
source .venv/bin/activate

# 2. Configure environment
cp .env.example .env
# Edit .env with your API keys

# 3. Verify setup
cd mcp-bearer-token
python test_setup.py

# 4. Start server
python emergency_assistant.py

# 5. Make public
ngrok http 8087

# 6. Connect to Puch AI
# /mcp connect https://your-ngrok-url.app/mcp your_token

# 7. Test safely
python demo_emergency.py
```

## 🛡️ Safety Features

- **Demo Mode**: Mock numbers prevent accidental real emergency calls
- **Configuration Validation**: Setup verification before use
- **Error Handling**: Graceful failures with detailed logging
- **Multiple Fallbacks**: If one service fails, others continue
- **User Authentication**: Bearer token + Puch user ID validation

## 🏆 Competition Highlights

1. **Complete Integration**: Works seamlessly with Puch AI voice/text
2. **Real-world Ready**: Production-grade error handling and security
3. **Extensible Design**: Easy to add new emergency services/features
4. **International Support**: Configurable for any country's emergency numbers
5. **Comprehensive Testing**: Full demo suite for safe verification

## 📞 Emergency Trigger Examples

```
"Help me" → General emergency (police)
"Fire alert" → Fire department + fire station lookup
"Accident" → Ambulance + nearest hospital
"play my playlist" → Silent emergency activation
```

## 🎯 Technical Excellence

- **MCP Protocol Compliance**: Full FastMCP implementation
- **API Integration**: Twilio + Google Maps working together
- **Error Resilience**: Continues operation even if one API fails
- **Security**: Bearer token auth + input validation
- **Performance**: Async operations for fast emergency response

---

**Built for Puch AI MCP Competition** 🏆  
**#BuildWithPuch #EmergencyAssistant #MCP**

This emergency assistant represents a complete, production-ready solution that could genuinely save lives through AI-powered emergency response automation.