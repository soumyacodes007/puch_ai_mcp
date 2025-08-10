#!/usr/bin/env python3
"""
Demo script for AI Emergency Assistant MCP Server
This script demonstrates the emergency assistant functionality safely
"""

import asyncio
import json
import httpx
from datetime import datetime

# Demo configuration
DEMO_SERVER_URL = "http://localhost:8087"
DEMO_AUTH_TOKEN = "demo_token_123"  # Replace with your actual token
DEMO_USER_ID = "demo_user_001"

class EmergencyDemo:
    def __init__(self, server_url: str, auth_token: str):
        self.server_url = server_url
        self.auth_token = auth_token
        self.headers = {
            "Authorization": f"Bearer {auth_token}",
            "Content-Type": "application/json"
        }
    
    async def call_tool(self, tool_name: str, parameters: dict):
        """Call an MCP tool on the server"""
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": parameters
            }
        }
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.server_url}/mcp",
                    json=payload,
                    headers=self.headers,
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    result = response.json()
                    return result.get("result", {})
                else:
                    print(f"❌ Error: {response.status_code} - {response.text}")
                    return None
                    
            except Exception as e:
                print(f"❌ Connection error: {e}")
                return None
    
    async def demo_emergency_trigger(self):
        """Demo the main emergency trigger functionality"""
        print("\n🚨 DEMO: Emergency Trigger - 'Help me! I've been in an accident'")
        print("=" * 60)
        
        parameters = {
            "puch_user_id": DEMO_USER_ID,
            "trigger_phrase": "Help me! I've been in an accident",
            "location": "123 Main Street, Downtown",
            "coordinates": "40.7128,-74.0060"  # NYC coordinates for demo
        }
        
        result = await self.call_tool("emergency_trigger", parameters)
        
        if result:
            print("✅ Emergency Protocol Executed!")
            print(json.dumps(result, indent=2))
        else:
            print("❌ Emergency trigger failed")
    
    async def demo_silent_trigger(self):
        """Demo the silent emergency trigger"""
        print("\n🤫 DEMO: Silent Emergency Trigger - 'play my playlist'")
        print("=" * 60)
        
        parameters = {
            "puch_user_id": DEMO_USER_ID,
            "trigger_phrase": "play my playlist",
            "location": "456 Oak Avenue, Suburb",
            "coordinates": "40.7589,-73.9851",
            "silent_mode": True
        }
        
        result = await self.call_tool("emergency_trigger", parameters)
        
        if result:
            print("✅ Silent Emergency Activated!")
            print(json.dumps(result, indent=2))
        else:
            print("❌ Silent trigger failed")
    
    async def demo_individual_tools(self):
        """Demo individual emergency tools"""
        print("\n🔧 DEMO: Individual Emergency Tools")
        print("=" * 60)
        
        # Demo emergency call
        print("\n📞 Testing Emergency Call...")
        call_params = {
            "puch_user_id": DEMO_USER_ID,
            "emergency_type": "ambulance",
            "location": "789 Pine Street, City Center",
            "message": "Medical emergency - person unconscious"
        }
        
        call_result = await self.call_tool("call_emergency_service", call_params)
        if call_result:
            print("✅ Emergency call placed!")
            print(json.dumps(call_result, indent=2))
        
        # Demo GPS to contacts
        print("\n📱 Testing GPS Alert to Contacts...")
        gps_params = {
            "puch_user_id": DEMO_USER_ID,
            "location": "Central Park, New York",
            "emergency_message": "Lost and injured, need help finding me",
            "coordinates": "40.7829,-73.9654"
        }
        
        gps_result = await self.call_tool("send_gps_to_contacts", gps_params)
        if gps_result:
            print("✅ GPS alert sent to contacts!")
            print(json.dumps(gps_result, indent=2))
        
        # Demo facility finder
        print("\n🏥 Testing Nearest Facility Finder...")
        facility_params = {
            "puch_user_id": DEMO_USER_ID,
            "location": "Times Square, New York",
            "facility_type": "hospital"
        }
        
        facility_result = await self.call_tool("find_nearest_facility", facility_params)
        if facility_result:
            print("✅ Nearest facility found!")
            print(json.dumps(facility_result, indent=2))
    
    async def demo_validate(self):
        """Demo the validate tool (required by Puch)"""
        print("\n✅ DEMO: Validate Tool")
        print("=" * 60)
        
        result = await self.call_tool("validate", {})
        if result:
            print(f"✅ Validation successful: {result}")
        else:
            print("❌ Validation failed")
    
    async def run_full_demo(self):
        """Run the complete demo sequence"""
        print("🚨 AI Emergency Assistant - DEMO MODE")
        print("=" * 60)
        print("⚠️  This is a SAFE DEMO using mock emergency numbers")
        print("⚠️  No real emergency services will be contacted")
        print("=" * 60)
        
        # Test server connection
        print("\n🔌 Testing server connection...")
        await self.demo_validate()
        
        # Demo main emergency scenarios
        await self.demo_emergency_trigger()
        await self.demo_silent_trigger()
        
        # Demo individual tools
        await self.demo_individual_tools()
        
        print("\n" + "=" * 60)
        print("✅ DEMO COMPLETED SUCCESSFULLY!")
        print("🎯 Ready for Puch AI integration")
        print("📝 Remember to update emergency_config.json with real contacts")
        print("⚠️  Test with real numbers only after thorough verification")

async def main():
    """Main demo function"""
    demo = EmergencyDemo(DEMO_SERVER_URL, DEMO_AUTH_TOKEN)
    
    print("Starting Emergency Assistant Demo...")
    print("Make sure the emergency_assistant.py server is running on port 8087")
    
    try:
        await demo.run_full_demo()
    except KeyboardInterrupt:
        print("\n\n🛑 Demo interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Demo failed with error: {e}")

if __name__ == "__main__":
    asyncio.run(main())