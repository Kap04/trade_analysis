import requests
import json

BASE_URL = "http://localhost:8000/api/v1"

print("=" * 60)
print("TESTING TRADE OPPORTUNITIES API")
print("=" * 60)

# Step 1: Login
print("\n1. Testing Login...")
login_data = {
    "username": "demo_user",
    "password": "demo_password"
}

try:
    response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        token_data = response.json()
        token = token_data["access_token"]
        print(f"✅ Login successful!")
        print(f"Token: {token[:50]}...")
        
        # Step 2: Test analyze endpoint
        print("\n2. Testing Analyze Endpoint...")
        headers = {"Authorization": f"Bearer {token}"}
        
        analyze_response = requests.get(
            f"{BASE_URL}/analyze/pharmaceuticals",
            headers=headers,
            params={"include_raw_data": False, "cache_enabled": True}
        )
        
        print(f"Status: {analyze_response.status_code}")
        
        if analyze_response.status_code == 200:
            result = analyze_response.json()
            print("✅ Analysis successful!")
            print(f"\nSector: {result['sector']}")
            print(f"Report length: {len(result['report'])} characters")
            print(f"\nFirst 500 characters of report:")
            print("-" * 60)
            print(result['report'][:500])
            print("-" * 60)
            
            # Save report to file
            with open("pharmaceuticals_report.md", "w", encoding="utf-8") as f:
                f.write(result['report'])
            print("\n✅ Full report saved to: pharmaceuticals_report.md")
        else:
            print(f"❌ Analysis failed: {analyze_response.text}")
    else:
        print(f"❌ Login failed: {response.text}")
        
except Exception as e:
    print(f"❌ Error: {e}")

print("\n" + "=" * 60)
print("TEST COMPLETE")
print("=" * 60)
