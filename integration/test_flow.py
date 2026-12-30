"""Exercise real BuyIt forms with a temporary local database and CSRF checks."""
import os, tempfile
os.environ['BRIDGE_DEMO'] = '1'
import run
from django.conf import settings
from django.test import Client
from django.core.management import call_command
from pathlib import Path

with tempfile.TemporaryDirectory(dir=run.HERE) as tmp:
    settings.DATABASES['default']['NAME'] = ':memory:'
    settings.SESSION_FILE_PATH = tmp
    run.django.setup()
    call_command('migrate', interactive=False, verbosity=0)
    c = Client(enforce_csrf_checks=True, HTTP_HOST='127.0.0.1')
    def post(path, **fields):
        fields['csrfmiddlewaretoken'] = c.cookies[settings.CSRF_COOKIE_NAME].value
        return c.post('/accounts/'+path+'/',fields)
    assert b'Stockout!' in b''.join(c.get('/').streaming_content)
    assert c.post('/state',{},content_type='application/json').json()['products']
    assert c.get('/products/').url == '/accounts/login/'
    assert c.get('/signin.html',follow=True).status_code == 200
    def check_step(step):
        url = '/accounts/' + step + '/'
        response = c.get(url)
        assert response.status_code == 200, step
        html = response.content.decode()
        style = 'class="pill"' if step == 'password-setup' else 'class="next-arrow"'
        assert html.count('class="signup"') == html.count(style) == 1
        assert html.index('action="'+url+'"') < html.index('class="signup"') < html.index(style) < html.index('</form>')
        assert ('Sign Up' if step == 'password-setup' else 'aria-label="Next"') in html.split(style)[1].split('<svg')[0]
    check_step('register')
    for role in ['student', 'teacher']:
        step = role + '-details'
        assert post('register',full_name='Test Member',contact=role+'@example.com',user_type=role).url == '/accounts/'+step+'/'
        check_step(step)
        result = post(step,user_id=role+'01',date_of_birth='1990-01-01',department='Art')
        if role == 'student':
            assert result.url == '/accounts/student-academic/'
            check_step('student-academic')
            fields = dict(department='CS',course='BCA',level='UG',semester='2nd sem',expected_graduation_date='2099-10-01')
            assert post('student-academic',**{**fields,'semester':'7th sem'}).status_code == 200
            result = post('student-academic',**fields)
        assert result.url == '/accounts/password-setup/'
        check_step('password-setup')
        pw = os.urandom(18).hex()
        assert post('password-setup',password=pw,confirm_password=pw).url == '/accounts/dashboard/'
        assert b'Picked for you' in c.get('/accounts/dashboard/').content
        assert post('logout').url == '/'
        if role == 'student':
            from accounts.models import User
            from shop_profile import academics
            saved = academics(User.objects.get(user_id='student01'))
            assert all(saved[k]==fields[k] for k in ('department','level','course','semester'))
    assert post('register',full_name='Test Member',contact='staff@example.com',user_type='staff').url == '/accounts/staff-details/'
    check_step('staff-details')
    assert post('staff-details',user_id='staff01',date_of_birth='1990-01-01').url == '/accounts/password-setup/'
    check_step('password-setup')
    pw = run.os.urandom(18).hex()
    assert post('password-setup',password=pw,confirm_password=pw).url == '/accounts/dashboard/'
    assert b'Picked for you' in c.get('/accounts/dashboard/').content
    assert post('logout').url == '/'
    assert post('login',user_id='staff01',password=pw).url == '/accounts/dashboard/'
    for url in ['/accounts/dashboard/', '/', '/products/']:
        assert c.get(url).status_code == 200
    assert post('logout').url == '/'
    assert b'Stockout!' in b''.join(c.get('/').streaming_content)
    print('Explore, registration, login, dashboard, home, products, logout passed.')
