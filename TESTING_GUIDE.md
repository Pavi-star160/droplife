# DropLife - Manual Testing Guide
## Role-Based Dashboards & Blood Group Filtering

**Date**: February 26, 2026  
**Servers**: 
- Frontend: http://localhost:5173
- Backend: http://localhost:8000

---

## QUICK START TEST

### Test 1: Verify Role-Based Dashboard Separation

#### Step 1.1: Test Donor Login
1. Open http://localhost:5173
2. Click "Sign Up" or use existing donor account
3. Fill:
   - Name: `Test Donor O+`
   - Email: `donor1@test.com`
   - Phone: `1234567890`
   - Password: `password123`
   - Role: **Donor**
   - Blood Group: **O+**
4. Click "Sign Up"
5. **Expected Result**: 
   - ✅ Redirected to `/donor-dashboard`
   - ✅ Dashboard shows "Blood Group: O+"
   - ✅ Shows "Donation History", "Matching Requests"

#### Step 1.2: Test Hospital Admin Login
1. Open http://localhost:5173 (new tab)
2. Click "Sign Up"
3. Fill:
   - Name: `Test Hospital`
   - Email: `hospital@test.com`
   - Phone: `9876543210`
   - Password: `password123`
   - Role: **Hospital Admin**
4. Click "Sign Up"
5. **Expected Result**:
   - ✅ Redirected to `/hospital-dashboard`
   - ✅ Dashboard shows "Hospital Admin" title
   - ✅ Can see "Create Emergency Request" form
   - ✅ Can see "All Requests" table

#### Step 1.3: Test Blood Centre Admin Login
1. Open http://localhost:5173 (new tab)
2. Click "Sign Up"
3. Fill:
   - Name: `Test Centre`
   - Email: `centre@test.com`
   - Phone: `5555555555`
   - Password: `password123`
   - Role: **Blood Centre Admin**
4. Click "Sign Up"
5. **Expected Result**:
   - ✅ Redirected to `/centre-dashboard`
   - ✅ Dashboard shows "Centre Admin" title
   - ✅ Can update blood stock

---

### Test 2: Verify Exact Blood Group Matching

#### Step 2.1: Create Multiple Donors with Different Blood Groups
1. Sign up **Donor A**: Blood Group **O+**
2. Sign up **Donor B**: Blood Group **A+**
3. Sign up **Donor C**: Blood Group **B+**
4. Keep all 3 logged in (in different tabs)

#### Step 2.2: Hospital Creates O+ Request
1. Go to Hospital Admin dashboard
2. Fill form (priority is optional but can be set for test):
   - Blood Group: **O+**
   - Units: `2`
   - Hospital: `City Medical`
   - Location: `Downtown`
   - Emergency Level: `Critical`
   - Priority: `0` (or any integer)
3. Click "Create" (the front-end now invokes `/admin/create-request`)
4. **Expected Result**:
   - ✅ Request created successfully
   - ✅ Response includes `matched_count` and `matched_donors` list
   - ✅ Request appears in "All Requests" table with a numeric priority value

#### Step 2.3: Verify Matching Requests in Donor Dashboards
1. **Refresh Donor A (O+) dashboard**
   - ✅ **SHOULD SEE** the O+ request
   - Button to respond: "Available" or "Not Available"

2. **Refresh Donor B (A+) dashboard**
   - ✅ **SHOULD NOT SEE** the O+ request
   - Should show "No requests" message

3. **Refresh Donor C (B+) dashboard**
   - ✅ **SHOULD NOT SEE** the O+ request
   - Should show "No requests" message

**Critical Check**: Only O+ donor sees O+ request! ✅

---

### Test 3: Verify Cross-Role Access Prevention

#### Step 3.1: Try Accessing Hospital Dashboard as Donor
1. Go to Donor dashboard
2. Manually type in address bar: `http://localhost:5173/hospital-dashboard`
3. Press Enter
4. **Expected Result**:
   - ✅ Auto-redirected back to `/donor-dashboard`
   - ✅ No access to Hospital dashboard
   - ✅ Browser URL now shows `/donor-dashboard`

#### Step 3.2: Try Accessing Donor Dashboard as Hospital Admin
1. Go to Hospital dashboard
2. Manually type in address bar: `http://localhost:5173/donor-dashboard`
3. Press Enter
4. **Expected Result**:
   - ✅ Auto-redirected back to `/hospital-dashboard`
   - ✅ No access to Donor dashboard
   - ✅ Browser URL now shows `/hospital-dashboard`

#### Step 3.3: Try Accessing Centre Dashboard as Donor
1. Go to Donor dashboard
2. Manually type in address bar: `http://localhost:5173/centre-dashboard`
3. Press Enter
4. **Expected Result**:
   - ✅ Auto-redirected back to `/donor-dashboard`
   - ✅ No access to Centre dashboard

---

### Test 4: Verify WebSocket Real-Time Notifications

#### Step 4.1: Setup
1. Have Donor (O+) dashboard open in one tab
2. Have Hospital dashboard open in another tab
3. Both should be logged in and active

#### Step 4.2: Create Request in Real-Time
1. Hospital creates O+ blood request
2. **Expected Result**:
   - ✅ Donor (O+) dashboard updates INSTANTLY
   - ✅ New request appears without page refresh
   - ✅ WebSocket connection is active

#### Step 4.3: Check Console for Errors
1. Open Browser DevTools (F12)
2. Go to Console tab
3. Submit a blood request from Hospital
4. **Expected Result**:
   - ✅ No errors shown
   - ✅ WebSocket messages logged (if enabled)
   - ✅ Request appears in donor dashboard

---

### Test 5: Verify Availability Toggling

#### Step 5.1: Donor Turns "Not Available"
1. Go to Donor (O+) dashboard
2. Click "Not Available" button
3. Hospital creates another O+ request
4. **Expected Result**:
   - ✅ Donor does NOT receive the new request
   - ✅ Dashboard shows "No requests"
   - ✅ Hospital shows "matched_count: 0"

#### Step 5.2: Donor Turns Back to "Available"
1. Same Donor clicks "Available" button
2. Hospital creates another O+ request
3. **Expected Result**:
   - ✅ Donor now receives the request
   - ✅ Request appears in dashboard
   - ✅ Can respond "Available" or "Not Available"

---

### Test 6: Verify Donor Response Handling

#### Step 6.1: Donor Responds "AVAILABLE"
1. Donor sees a matching O+ request
2. Click "Available" button
3. **Expected Result**:
   - ✅ Hospital dashboard updates
   - ✅ Request shows "donor_response: AVAILABLE"
   - ✅ Request shows donor ID
   - ✅ Status changes to "DONOR_CONFIRMED"

#### Step 6.2: Hospital Marks Complete
1. Hospital dashboard sees the confirmed request
2. Click "Complete" button
3. **Expected Result**:
   - ✅ Donor gets reward points
   - ✅ Donation appears in Donor's "Donation History"
   - ✅ Request status changes to "COMPLETED"

---

### Test 7: Verify Blood Centre Admin

#### Step 7.1: Update Blood Stock
1. Go to Centre Admin dashboard
2. Fill form:
   - Blood Group: `O+`
   - Units: `10`
3. Click "Save"
4. **Expected Result**:
   - ✅ Stock updated
   - ✅ No error message

#### Step 7.2: Try Updating as Donor (should fail)
1. Go to Donor dashboard
2. Try accessing `/centre/stock` endpoint via API
3. **Expected Result**:
   - ✅ 403 Forbidden error
   - ✅ Access denied

---

## ADVANCED TESTING

### Test A: Multiple Blood Groups

#### Scenario: Hospital needs multiple blood types
1. Create 4 donors:
   - Donor 1: O+
   - Donor 2: O+
   - Donor 3: A-
   - Donor 4: AB+

2. Hospital creates request for **O+**
   - ✅ Donor 1 sees it
   - ✅ Donor 2 sees it
   - ❌ Donor 3 does NOT see it (different type)
   - ❌ Donor 4 does NOT see it (different type)

3. Hospital creates request for **A-**
   - ✅ Only Donor 3 sees it
   - ❌ Donors 1, 2, 4 do NOT see it

---

### Test B: Disaster Mode

#### Setup
1. Hospital Admin dashboard
2. Toggle "Disaster: ON" button

#### Verify
1. Create a request
2. Its emergency level should change to "Critical"
3. All available O+ donors still receive notification (no override)

---

### Test C: Role Isolation Perfection Test

| Donor | Hospital | Centre | Notes |
|-------|----------|--------|-------|
| Can access `/donor-dashboard` | ❌ NO | ✅ YES | ✅ YES |
| Can access `/hospital-dashboard` | ❌ NO | ❌ NO | ✅ YES |
| Can access `/centre-dashboard` | ❌ NO | ❌ NO | ❌ NO |
| Can call `/donor/requests` | ✅ YES | ❌ NO | ❌ NO |
| Can call `/create_request` | ❌ NO | ✅ YES | ❌ NO |
| Can call `/centre/stock` | ❌ NO | ❌ NO | ✅ YES |

**All should match the above!** ✅

---

## DEBUGGING TIPS

### If Donor doesn't see matching request after Hospital creates it:
1. Check Console (F12) for JavaScript errors
2. Check Network tab → WebSocket should show connection
3. Verify Hospital account is `HospitalAdmin` role
4. Verify Donor account is `Donor` role
5. Verify Donor blood group matches request blood group exactly
6. Verify Donor is in "Available" state
7. Try page refresh to trigger HTTP request (fallback polling)

### If Auto-Redirect isn't working:
1. Check that RoleGuard component is properly imported in router
2. Verify user.role is set in localStorage/store
3. Check React DevTools to see user state
4. Try logging out and back in

### If Blood Groups don't match correctly:
1. Check backend console output
2. Verify blood_group is exactly matching (case-sensitive)
3. Check database: `SELECT * FROM users WHERE email='X'`
4. Verify no extra spaces in blood_group value

### Backend logs location:
- Terminal showing uvicorn output
- Look for print statements and errors
- Search for blood_group queries

---

## TEST REPORT TEMPLATE

```
Date: ___________
Tester: ___________

☐ Test 1.1: Donor Login & Dashboard          PASS / FAIL
☐ Test 1.2: Hospital Admin Login & Dashboard PASS / FAIL
☐ Test 1.3: Centre Admin Login & Dashboard   PASS / FAIL
☐ Test 2.1: Create Multiple Donors           PASS / FAIL
☐ Test 2.2: Hospital Creates O+ Request      PASS / FAIL
☐ Test 2.3: Only O+ Donor Sees Request       PASS / FAIL
☐ Test 3.1: Cross-Role Access Prevention     PASS / FAIL
☐ Test 4.1: Real-Time Notifications          PASS / FAIL
☐ Test 5.1: Availability Toggle              PASS / FAIL
☐ Test 6.1: Donor Response Handling          PASS / FAIL
☐ Test 7.1: Blood Centre Admin               PASS / FAIL

OVERALL: ☐ PASS ☐ FAIL

Issues Found:
_________________________________
_________________________________
_________________________________
```

---

## PERFORMANCE CHECK

### Frontend Performance
- Page load time should be < 2 seconds
- Dashboard rendering < 500ms
- Blood requests API call < 200ms

### Backend Performance
- Create request API should respond < 500ms
- Donor requests API should respond < 300ms
- WebSocket notifications should deliver < 100ms

---

## SECURITY CHECKLIST

- ☐ Donor cannot view Hospital dashboard
- ☐ Hospital cannot view Donor dashboard
- ☐ Centre Admin cannot view other roles' dashboards
- ☐ Blood group filtering is exact (no wildcards)
- ☐ Role-based access control enforced on backend
- ☐ WebSocket authenticated with JWT token
- ☐ No sensitive data in frontend localStorage

---

## SUCCESS CRITERIA

All of the following must be true:

✅ **Routing**: 3 separate dashboards work without interference
✅ **Access Control**: Users cannot access wrong role's dashboard
✅ **Blood Matching**: O+ requests only go to O+ donors
✅ **Real-Time**: WebSocket notifications deliver instantly
✅ **Backend**: role_required() enforced on all endpoints
✅ **Database**: No query errors in console
✅ **Frontend**: No JavaScript errors
✅ **Performance**: All pages load < 2 seconds

**If all above pass → IMPLEMENTATION SUCCESSFUL** ✅
