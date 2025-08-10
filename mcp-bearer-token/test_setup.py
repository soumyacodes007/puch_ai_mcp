#!/usr/bin/env python3
"""
Setup verification script for AI Emergency Assistant
Checks if all required dependencies and configurations are in place
"""

import os
import json
import sys
from pathlib import Path

def check_env_variables():
    """Check if all required environment variables are set"""
    print("🔍 Checking environment variables...")
    
    required_vars = [
        "AUTH_TOKEN",
        "MY_NUMBER", 
        "TWILIO_ACCOUNT_SID",
        "TWILIO_AUTH_TOKEN",
        "TWILIO_PHONE_NUMBER",
        "GOOGLE_MAPS_API_KEY"
    ]
    
    missing_vars = []
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"❌ Missing environment variables: {', '.join(missing_vars)}")
        print("💡 Please check your .env file")
        return False
    else:
        print("✅ All environment variables are set")
        return True

def check_config_file():
    """Check if emergency_config.json exists and is valid"""
    print("\n🔍 Checking emergency configuration...")
    
    config_path = Path("emergency_config.json")
    
    if not config_path.exists():
        print("❌ emergency_config.json not found")
        return False
    
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        required_keys = ["emergency_numbers", "emergency_contacts", "user_info"]
        missing_keys = [key for key in required_keys if key not in config]
        
        if missing_keys:
            print(f"❌ Missing config keys: {', '.join(missing_keys)}")
            return False
        
        # Check if emergency contacts are configured
        if not config["emergency_contacts"]:
            print("⚠️  No emergency contacts configured")
            return False
        
        print("✅ Emergency configuration is valid")
        print(f"📞 {len(config['emergency_contacts'])} emergency contacts configured")
        return True
        
    except json.JSONDecodeError:
        print("❌ Invalid JSON in emergency_config.json")
        return False
    except Exception as e:
        print(f"❌ Error reading config: {e}")
        return False

def check_dependencies():
    """Check if all required Python packages are installed"""
    print("\n🔍 Checking Python dependencies...")
    
    required_packages = [
        "fastmcp",
        "httpx", 
        "python-dotenv",
        "pydantic"
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package.replace("-", "_"))
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print(f"❌ Missing packages: {', '.join(missing_packages)}")
        print("💡 Run: uv sync")
        return False
    else:
        print("✅ All required packages are installed")
        return True

def check_server_file():
    """Check if the emergency assistant server file exists"""
    print("\n🔍 Checking server file...")
    
    server_path = Path("emergency_assistant.py")
    
    if not server_path.exists():
        print("❌ emergency_assistant.py not found")
        return False
    
    print("✅ Emergency assistant server file found")
    return True

def print_next_steps():
    """Print next steps for the user"""
    print("\n" + "="*50)
    print("🚀 SETUP VERIFICATION COMPLETE")
    print("="*50)
    print("\n📋 Next Steps:")
    print("1. Start the server: python emergency_assistant.py")
    print("2. In another terminal: ngrok http 8087")
    print("3. Connect to Puch AI: /mcp connect https://your-ngrok-url.app/mcp your_token")
    print("4. Test with: python demo_emergency.py")
    print("\n⚠️  IMPORTANT:")
    print("- Test with demo numbers first!")
    print("- Update emergency_config.json with real contact numbers")
    print("- Verify Twilio and Google Maps API keys work")
    print("\n🎯 Ready for Puch AI Emergency Assistant!")

def main():
    """Main setup verification function"""
    print("🚨 AI Emergency Assistant - Setup Verification")
    print("="*50)
    
    # Load environment variables
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        print("❌ python-dotenv not installed. Run: uv sync")
        sys.exit(1)
    
    checks = [
        check_dependencies(),
        check_env_variables(),
        check_config_file(),
        check_server_file()
    ]
    
    if all(checks):
        print("\n✅ ALL CHECKS PASSED!")
        print_next_steps()
    else:
        print("\n❌ SETUP INCOMPLETE")
        print("Please fix the issues above before proceeding.")
        sys.exit(1)

if __name__ == "__main__":
    main()