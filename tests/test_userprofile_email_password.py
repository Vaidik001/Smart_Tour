"""
Comprehensive test suite verifying UserProfile email/password requirements,
synchronization, authentication architecture, and regression behavior.
"""
from django.test import TestCase, Client, RequestFactory
from django.contrib.auth.models import User
from django.core import mail
from django.contrib.auth.hashers import check_password

from smarttour_app.models import (
    UserProfile, UserPreference, Destination, TouristPlace,
    Hotel, Restaurant, Transportation, Trip, TripPlace, TripRestaurant, Review, PasswordResetOTP
)


class UserProfileEmailPasswordSyncTests(TestCase):
    """
    Verifies that UserProfile.email and UserProfile.password mirror auth_user,
    remain synchronized across all update paths, never store plain text,
    never contain NULL, and do not break authentication or admin views.
    """

    def setUp(self):
        # Existing user with profile
        self.user = User.objects.create_user(
            username='syncuser',
            email='syncuser@example.com',
            password='InitialPassword123!',
            first_name='Sync User'
        )
        self.profile = UserProfile.objects.create(
            user=self.user,
            full_name='Sync User',
            phone='9876543210',
            bio='Test bio',
            email=self.user.email,
            password=self.user.password
        )
        # Superuser for admin tests
        self.admin_user = User.objects.create_superuser(
            username='adminuser',
            email='admin@example.com',
            password='AdminPassword123!'
        )

    def test_01_existing_frontend_user_login(self):
        """TEST 1: Existing frontend user login."""
        client = Client()
        resp = client.post('/accounts/login/', {
            'username': 'syncuser',
            'password': 'InitialPassword123!',
        })
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp.headers.get('Location'), '/accounts/dashboard/')

    def test_02_wrong_password_rejection(self):
        """TEST 2: Wrong password rejection."""
        client = Client()
        resp = client.post('/accounts/login/', {
            'username': 'syncuser',
            'password': 'WrongPassword!',
        })
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Invalid username or password')

    def test_03_new_user_registration(self):
        """TEST 3: New user registration creates User, UserPreference, and UserProfile with synced email/password."""
        client = Client()
        resp = client.post('/accounts/register/', {
            'full_name': 'New Registered User',
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password1': 'StrongPass1234!',
            'password2': 'StrongPass1234!',
        })
        self.assertEqual(resp.status_code, 302)

        user = User.objects.get(username='newuser')
        self.assertTrue(user.check_password('StrongPass1234!'))
        self.assertEqual(user.email, 'newuser@example.com')

        profile = UserProfile.objects.get(user=user)
        self.assertEqual(profile.full_name, 'New Registered User')
        self.assertEqual(profile.email, 'newuser@example.com')
        self.assertEqual(profile.password, user.password)
        self.assertNotEqual(profile.password, 'StrongPass1234!')
        self.assertTrue(profile.password.startswith('pbkdf2_sha256$') or profile.password.startswith('argon2') or profile.password.startswith('bcrypt'))

    def test_04_frontend_logout(self):
        """TEST 4: Frontend logout."""
        client = Client()
        client.login(username='syncuser', password='InitialPassword123!')
        resp = client.get('/accounts/logout/')
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp.headers.get('Location'), '/')

    def test_05_admin_login(self):
        """TEST 5: Admin login at /admin/."""
        client = Client()
        resp = client.post('/admin/login/', {
            'username': 'adminuser',
            'password': 'AdminPassword123!',
        })
        self.assertEqual(resp.status_code, 302)

    def test_06_frontend_admin_session_isolation(self):
        """TEST 6: Frontend/Admin session isolation."""
        client = Client()
        # Login to admin
        client.post('/admin/login/', {
            'username': 'adminuser',
            'password': 'AdminPassword123!',
        })
        admin_cookie = client.cookies.get('admin_sessionid')
        self.assertIsNotNone(admin_cookie)

        # Login to frontend
        client.post('/accounts/login/', {
            'username': 'syncuser',
            'password': 'InitialPassword123!',
        })
        frontend_cookie = client.cookies.get('smarttour_sessionid')
        self.assertIsNotNone(frontend_cookie)
        self.assertNotEqual(admin_cookie.value, frontend_cookie.value)

    def test_07_08_09_10_11_forgot_password_and_otp_and_reset(self):
        """
        TEST 7: Forgot Password.
        TEST 8: OTP verification.
        TEST 9: Password reset.
        TEST 10: Login using newly reset password.
        TEST 11: Verify UserProfile.password == auth_user.password after reset.
        """
        client = Client()
        mail.outbox.clear()

        # 7. Request OTP
        resp = client.post('/accounts/password-reset/', {'email': 'syncuser@example.com'})
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)

        otp_record = PasswordResetOTP.objects.filter(user=self.user, is_used=False).order_by('-created_at').first()
        self.assertIsNotNone(otp_record)

        # Retrieve raw OTP from sent email
        sent_body = mail.outbox[0].body
        otp_digits = [word for word in sent_body.split() if len(word) == 6 and word.isdigit()][0]
        self.assertTrue(otp_record.check_otp(otp_digits))

        # 8. Verify OTP
        resp_verify = client.post('/accounts/verify-otp/', {'otp': otp_digits})
        self.assertEqual(resp_verify.status_code, 302)
        self.assertEqual(resp_verify.headers.get('Location'), '/accounts/reset-password/')

        # 9. Set new password
        resp_reset = client.post('/accounts/reset-password/', {
            'new_password1': 'BrandNewPassword999!',
            'new_password2': 'BrandNewPassword999!',
        })
        self.assertEqual(resp_reset.status_code, 302)
        self.assertEqual(resp_reset.headers.get('Location'), '/accounts/login/')

        # 11. Verify UserProfile.password == auth_user.password
        self.user.refresh_from_db()
        self.profile.refresh_from_db()
        self.assertTrue(self.user.check_password('BrandNewPassword999!'))
        self.assertEqual(self.profile.password, self.user.password)
        self.assertNotEqual(self.profile.password, 'BrandNewPassword999!')

        # 10. Login with new password
        resp_new_login = client.post('/accounts/login/', {
            'username': 'syncuser',
            'password': 'BrandNewPassword999!',
        })
        self.assertEqual(resp_new_login.status_code, 302)
        self.assertEqual(resp_new_login.headers.get('Location'), '/accounts/dashboard/')

    def test_12_admin_password_change_syncs_profile_password(self):
        """
        TEST 12: Change password through Django Admin.
        Verify: UserProfile.password == auth_user.password after Admin password change.
        """
        client = Client()
        client.login(username='adminuser', password='AdminPassword123!')
        client.cookies['admin_sessionid'] = client.session.session_key

        admin_change_pw_url = f'/admin/auth/user/{self.user.pk}/password/'
        resp = client.post(admin_change_pw_url, {
            'password1': 'AdminChangedPass555!',
            'password2': 'AdminChangedPass555!',
        })
        self.assertEqual(resp.status_code, 302)

        self.user.refresh_from_db()
        self.profile.refresh_from_db()
        self.assertTrue(self.user.check_password('AdminChangedPass555!'))
        self.assertEqual(self.profile.password, self.user.password)

    def test_13_14_existing_users_and_email_sync(self):
        """
        TEST 13: Verify existing users continue working.
        TEST 14: Verify UserProfile.email == auth_user.email.
        """
        self.user.email = 'updated_sync@example.com'
        self.user.save()

        self.profile.refresh_from_db()
        self.assertEqual(self.profile.email, 'updated_sync@example.com')
        self.assertEqual(self.profile.email, self.user.email)

    def test_15_16_not_null_constraints(self):
        """
        TEST 15: Verify UserProfile.email does not contain NULL.
        TEST 16: Verify UserProfile.password does not contain NULL.
        """
        p = UserProfile.objects.create(
            user=self.admin_user,
            full_name='Admin Profile',
            email=None,
            password=None,
        )
        self.assertIsNotNone(p.email)
        self.assertIsNotNone(p.password)
        self.assertEqual(p.email, self.admin_user.email)
        self.assertEqual(p.password, self.admin_user.password)

        null_email_count = UserProfile.objects.filter(email__isnull=True).count()
        null_pw_count = UserProfile.objects.filter(password__isnull=True).count()
        self.assertEqual(null_email_count, 0)
        self.assertEqual(null_pw_count, 0)

    def test_17_userprofile_password_not_editable_in_admin(self):
        """Verify UserProfile.password is not in admin form fields and is not manually editable."""
        from django.contrib import admin
        rf = RequestFactory()
        req = rf.get('/admin/smarttour_app/userprofile/add/')
        req.user = self.admin_user

        profile_admin = admin.site._registry[UserProfile]
        form_class = profile_admin.get_form(req)
        self.assertNotIn('password', form_class.base_fields)
        self.assertIn('email', profile_admin.readonly_fields)
