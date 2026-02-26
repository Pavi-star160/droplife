import requests
resp=requests.post('http://localhost:8000/signup', json={'name':'Test','email':'a@test.com','phone':'123','password':'123','role':'Donor','blood_group':'O+'})
print(resp.status_code, resp.text)
