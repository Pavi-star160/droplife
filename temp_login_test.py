import requests
s = requests.Session()
resp = s.post('http://localhost:8000/login', json={'email':'a@test.com','password':'123'})
print('login', resp.status_code, resp.text)
if resp.ok:
    token = resp.json().get('access_token')
    print('token', token)
    prof = s.get('http://localhost:8000/user_profile', headers={'Authorization':f'Bearer {token}'})
    print('profile', prof.status_code, prof.text)
