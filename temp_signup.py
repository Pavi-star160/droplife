import requests
import time
for role in ['HospitalAdmin','Donor','CentreAdmin']:
    data={'name':f'Test{role}','email':f'{role.lower()}_{int(time.time())}@test.com','phone':'123','password':'123','role':role}
    if role=='Donor': data['blood_group']='O+'
    if role in ('HospitalAdmin','CentreAdmin'): data['location']='Loc'
    resp=requests.post('http://localhost:8000/signup', json=data)
    print(role, resp.status_code, resp.text)
