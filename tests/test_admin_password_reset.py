import secrets
from test_app import client
from app import conn,hash_pw,now,uid


def account_with_admin_and_member():
    account,admin_id,member_id,outside_account,outside_member_id=uid(),uid(),uid(),uid(),uid()
    suffix=secrets.token_hex(4)
    admin_email=f'password-admin-{suffix}@test.example'
    member_email=f'password-member-{suffix}@test.example'
    with conn() as c:
        c.execute('INSERT INTO accounts VALUES(?,?,?,?)',(account,'Password Reset Test','password-reset-'+account,now()))
        c.execute('INSERT INTO accounts VALUES(?,?,?,?)',(outside_account,'Other Password Reset Test','password-reset-'+outside_account,now()))
        c.execute('INSERT INTO users VALUES(?,?,?,?,0)',(admin_id,'Password Admin',admin_email,hash_pw('AdminLoginPassword2026!')))
        c.execute('INSERT INTO users VALUES(?,?,?,?,0)',(member_id,'Password Member',member_email,hash_pw('MemberLoginPassword2026!')))
        c.execute('INSERT INTO users VALUES(?,?,?,?,0)',(outside_member_id,'Other Member',f'outside-{suffix}@test.example',hash_pw('OtherMemberPassword2026!')))
        c.execute('INSERT INTO memberships VALUES(?,?,?,?,1)',(uid(),account,admin_id,'account_admin'))
        c.execute('INSERT INTO memberships VALUES(?,?,?,?,1)',(uid(),account,member_id,'employee'))
        c.execute('INSERT INTO memberships VALUES(?,?,?,?,1)',(uid(),outside_account,outside_member_id,'employee'))
    admin=client.post('/api/login',json={'email':admin_email,'password':'AdminLoginPassword2026!'}).json()['token']
    employee=client.post('/api/login',json={'email':member_email,'password':'MemberLoginPassword2026!'}).json()['token']
    return account,member_id,outside_member_id,member_email,{'Authorization':'Bearer '+admin},{'Authorization':'Bearer '+employee}


def test_account_admin_can_reset_a_member_password_and_revoke_sessions():
    account,member_id,_,member_email,admin,employee=account_with_admin_and_member()
    endpoint=f'/api/accounts/{account}/employees/{member_id}/password'
    assert client.post(endpoint,headers=employee,json={'password':'StrongNewPassword2026!'}).status_code==403
    assert client.post(endpoint,headers=admin,json={'password':'short'}).status_code==422

    response=client.post(endpoint,headers=admin,json={'password':'StrongNewPassword2026!'})
    assert response.status_code==200,response.text
    assert client.get('/api/me',headers=employee).status_code==401
    assert client.post('/api/login',json={'email':member_email,'password':'MemberLoginPassword2026!'}).status_code==401
    assert client.post('/api/login',json={'email':member_email,'password':'StrongNewPassword2026!'}).status_code==200


def test_account_admin_cannot_reset_self_or_members_outside_the_account():
    account,_,outside_member_id,_,admin,_=account_with_admin_and_member()
    admin_id=client.get('/api/me',headers=admin).json()['id']

    response=client.post(f'/api/accounts/{account}/employees/{admin_id}/password',headers=admin,json={'password':'StrongNewPassword2026!'})
    assert response.status_code==400
    assert client.post(f'/api/accounts/{account}/employees/{outside_member_id}/password',headers=admin,json={'password':'StrongNewPassword2026!'}).status_code==404
