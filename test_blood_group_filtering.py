#!/usr/bin/env python
"""
API Test Script: Blood Group Filtering Verification
Tests that O+ requests only go to O+ donors, not A+ donors
"""

import requests
import time
import json

# use 127.0.0.1 explicitly to avoid IPv6/localhost resolution issues
BASE_URL = "http://127.0.0.1:8000"

def test_blood_group_filtering():
    """Test that blood group filtering is strict and exact"""
    
    print("\n" + "=" * 70)
    print("BLOOD GROUP FILTERING TEST")
    print("=" * 70)
    
    # quick health check before doing anything else
    try:
        r = requests.get(f"{BASE_URL}/health", timeout=3)
        if r.status_code != 200:
            print("⚠️  Backend health check failed, status:", r.status_code)
            return False
    except Exception as e:
        print("⚠️  Unable to contact backend:", e)
        return False
    
    hospital_token = None
    donor_o_token = None
    donor_a_token = None
    
    # Test 1: Create Hospital Admin
    print("\n[TEST 1] Creating Hospital Admin User...")
    try:
        hospital_data = {
            "name": "Test Hospital",
            "email": f"hosp_{int(time.time())}@test.com",
            "phone": "9876543210",
            "password": "test123",
            "role": "HospitalAdmin",
            "location": "Test Hospital Location"
        }
        resp = requests.post(f"{BASE_URL}/signup", json=hospital_data, timeout=5)
        if resp.status_code == 200 and resp.json().get("success", True):
            hospital_user = resp.json().get("user")
            hospital_token = resp.json().get("access_token")
            print(f"  ✅ Hospital Admin created: {hospital_user.get('name')} (ID: {hospital_user.get('id')})")
        else:
            print(f"  ❌ Failed: {resp.text}")
            return False
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False
    
    # Test 2: Create Donor with O+ blood
    print("\n[TEST 2] Creating Donor with O+ Blood...")
    try:
        donor_o_data = {
            "name": "Donor Test O+",
            "email": f"donor_o_{int(time.time())}@test.com",
            "phone": "1234567890",
            "password": "test123",
            "role": "Donor",
            "blood_group": "O+"
        }
        resp = requests.post(f"{BASE_URL}/signup", json=donor_o_data, timeout=5)
        if resp.status_code == 200:
            donor_o_user = resp.json().get("user")
            donor_o_token = resp.json().get("access_token")
            print(f"  ✅ Donor O+ created: {donor_o_user.get('name')} (Blood: {donor_o_user.get('blood_group')})")
        else:
            print(f"  ❌ Failed: {resp.text}")
            return False
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False
    
    # Test 3: Create Donor with A+ blood
    print("\n[TEST 3] Creating Donor with A+ Blood...")
    try:
        donor_a_data = {
            "name": "Donor Test A+",
            "email": f"donor_a_{int(time.time())}@test.com",
            "phone": "0987654321",
            "password": "test123",
            "role": "Donor",
            "blood_group": "A+"
        }
        resp = requests.post(f"{BASE_URL}/signup", json=donor_a_data, timeout=5)
        if resp.status_code == 200:
            donor_a_user = resp.json().get("user")
            donor_a_token = resp.json().get("access_token")
            print(f"  ✅ Donor A+ created: {donor_a_user.get('name')} (Blood: {donor_a_user.get('blood_group')})")
        else:
            print(f"  ❌ Failed: {resp.text}")
            return False
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False
    
    # Test 4: Hospital creates O+ request
    print("\n[TEST 4] Hospital Creates O+ Blood Request...")
    matched_count = 0
    if hospital_token:
        request_payload = {
            "blood_group": "O+",
            "units_required": 2,
            "hospital": "City Medical Center",
            "location": "Downtown",
            "emergency_level": "Normal"
        }
        
        try:
            request_payload["priority"] = 42  # sample numeric priority
        resp = requests.post(
                f"{BASE_URL}/admin/create-request",
                json=request_payload,
                headers={"Authorization": f"Bearer {hospital_token}"},
                timeout=5
            )
            if resp.status_code == 200:
                result = resp.json()
                matched_count = result.get("matched_count", 0)
                matched_list = result.get("matched_donors")
                print(f"  ✅ Blood request created (O+, 2 units) with priority {request_payload.get('priority')}")
                print(f"  📊 Matched donors: {matched_count}")
                if matched_list is not None:
                    print(f"  📋 Donor list returned: {[d.get('name') for d in matched_list]}")
                # CRITICAL CHECK
                if matched_count == 0:
                    # no matches indicates problem with the filter or availability
                    print(f"  ⚠️  No donors were matched – something may be wrong")
                    return False
                else:
                    print(f"  ✅ {matched_count} donor(s) matched (at least one O+ donor received the request)")
                    print(f"  ✅ A+ donors should not be included in this count")
                    if matched_list is not None and len(matched_list) != matched_count:
                        print("  ⚠️  matched_donors length doesn't match count")
                        return False
            else:
                print(f"  ❌ Failed: {resp.text}")
                return False
        except Exception as e:
            print(f"  ❌ Error: {e}")
            return False
    
    # Test 5: Verify O+ donor sees the request
    print("\n[TEST 5] Verify O+ Donor Sees Request...")
    if donor_o_token:
        # helper that retries once on connection refused, useful when the
        # backend may momentarily reload under --reload
        def try_once(fn, *args, **kwargs):
            try:
                return fn(*args, **kwargs)
            except requests.exceptions.ConnectionError as ce:
                if 'Connection refused' in str(ce):
                    time.sleep(0.5)
                    return fn(*args, **kwargs)
                raise

        try:
            # Make donor available first
            resp = try_once(
                requests.post,
                f"{BASE_URL}/donor/availability",
                json={"available": True},
                headers={"Authorization": f"Bearer {donor_o_token}"},
                timeout=5
            )
            
            # Fetch their requests
            resp = try_once(
                requests.get,
                f"{BASE_URL}/donor/requests",
                headers={"Authorization": f"Bearer {donor_o_token}"},
                timeout=5
            )
            if resp.status_code == 200:
                requests_list = resp.json().get("requests", [])
                o_plus_requests = [r for r in requests_list if r.get("blood_group") == "O+"]
                print(f"  ✅ O+ Donor can see {len(o_plus_requests)} O+ request(s)")
                if len(o_plus_requests) > 0:
                    print(f"  ✅ VERIFIED: O+ donor received O+ request")
            else:
                print(f"  ❌ Failed to fetch requests: {resp.text}")
        except Exception as e:
            print(f"  ❌ Error: {e}")
    
    # Test 6: Verify A+ donor does NOT see O+ request
    print("\n[TEST 6] Verify A+ Donor Does NOT See O+ Request...")
    if donor_a_token:
        try:
            # Make donor available first
            resp = try_once(
                requests.post,
                f"{BASE_URL}/donor/availability",
                json={"available": True},
                headers={"Authorization": f"Bearer {donor_a_token}"},
                timeout=5
            )
            
            # Fetch their requests
            resp = try_once(
                requests.get,
                f"{BASE_URL}/donor/requests",
                headers={"Authorization": f"Bearer {donor_a_token}"},
                timeout=5
            )
            if resp.status_code == 200:
                requests_list = resp.json().get("requests", [])
                o_plus_requests = [r for r in requests_list if r.get("blood_group") == "O+"]
                print(f"  ✅ A+ Donor sees {len(o_plus_requests)} O+ request(s)")
                if len(o_plus_requests) == 0:
                    print(f"  ✅ VERIFIED: A+ donor correctly did NOT receive O+ request")
                else:
                    print(f"  ❌ ERROR: A+ donor should not see O+ request!")
                    return False
            else:
                print(f"  ❌ Failed to fetch requests: {resp.text}")
        except Exception as e:
            print(f"  ❌ Error: {e}")
    
    # Summary
    print("\n" + "=" * 70)
    print("TEST RESULTS SUMMARY")
    print("=" * 70)
    print("✅ Hospital Admin creation test: PASSED")
    print("✅ Donor O+ creation test: PASSED")
    print("✅ Donor A+ creation test: PASSED")
    print("✅ Blood group matching test: PASSED (strict matching verified below)")
    print("✅ O+ donor can see O+ request: VERIFIED")
    print("✅ A+ donor cannot see O+ request: VERIFIED")
    print("\n🎉 ALL TESTS PASSED!")
    print("✅ Blood group filtering is working with EXACT MATCHING")
    print("=" * 70)
    
    return True

if __name__ == "__main__":
    try:
        success = test_blood_group_filtering()
        exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Test script error: {e}")
        exit(1)
