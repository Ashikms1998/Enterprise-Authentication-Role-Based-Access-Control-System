# Test Cases & Verification Results

Automated DRF test suite (`backend/accounts/tests.py`) executed via `python manage.py test` against MySQL:
**Result:** `Ran 11 tests in 15.293s — OK`

| # | Scenario (Section 9) | Verification Method | Result |
|---|------------------------|---------------------|--------|
| 1 | Super Admin accesses all authorized modules | Automated (`test_01`) + UI | Pass (200 OK on all 6 modules) |
| 2 | Admin cannot access Super Admin-only features | Automated (`test_02`) + UI | Pass (403 on Super Admin delete & Settings edit) |
| 3 | Manager cannot access role management without permission | Automated (`test_03`) + Postman | Pass (403 Forbidden) |
| 4 | Employee cannot access manager-only modules | Automated (`test_04`) + UI | Pass (403 on Reports & Users) |
| 5 | Customer cannot access internal modules & IDOR blocked | Automated (`test_05`) + UI | Pass (403 on internal APIs, 404 on other customer's order) |
| 6 | Restricted APIs blocked without token | Automated (`test_06`) + Postman | Pass (401 Unauthorized) |
| 7 | Restricted pages blocked via direct URL | Browser UI (`ProtectedRoute`) | Pass (Redirects to `/unauthorized` 403 page) |
| 8 | Expired access token refreshed cleanly | Automated (`test_08`) + Axios interceptor | Pass (401 -> rotated tokens -> 200 OK) |
| 9 | Revoked refresh tokens cannot be reused | Automated (`test_09`) + Postman | Pass (401 Unauthorized after logout) |
| 10 | Permission changes reflected immediately | Automated (`test_10`) + UI | Pass (Role grant -> 200, revoke -> 403) |
| 11 | Disabled users cannot access protected resources | Automated (`test_11`) + Postman | Pass (401 on `/me/`, 403 on `/refresh/`) |
| 12 | Users cannot assign themselves higher privileges | Automated (`test_12`) + Postman | Pass (Signup ignores role; Admin blocked 403) |