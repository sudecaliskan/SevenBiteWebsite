from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from .models import Location, Order, UserProfile


class AuthTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_register_page_loads(self):
        response = self.client.get(reverse('register'))
        self.assertEqual(response.status_code, 200)

    def test_login_page_loads(self):
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)

    def test_register_creates_user(self):
        self.client.post(reverse('register'), {
            'username': 'testuser',
            'first_name': 'Test',
            'last_name': 'User',
            'email': 'test@example.com',
            'phone_number': '5551234567',
            'password1': 'TestPass@123',
            'password2': 'TestPass@123',
        })
        self.assertTrue(User.objects.filter(username='testuser').exists())
        profile = UserProfile.objects.get(user__username='testuser')
        self.assertEqual(profile.role, 'student')

    def test_login_redirects_to_student_home(self):
        """Login should eventually redirect a student to student_home after following the chain."""
        User.objects.create_user('logintest', password='pass1234')
        response = self.client.post(reverse('login'), {
            'username': 'logintest',
            'password': 'pass1234'
        }, follow=True)
        self.assertRedirects(response, reverse('student_home'))

    def test_login_redirects_home_first(self):
        """Login POST should first redirect to /home/."""
        User.objects.create_user('logintest2', password='pass1234')
        response = self.client.post(reverse('login'), {
            'username': 'logintest2',
            'password': 'pass1234'
        }, follow=False)
        self.assertRedirects(response, reverse('home'), fetch_redirect_response=False)


class EmailValidationTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.valid_base = {
            'username': 'emailtest',
            'first_name': 'Email',
            'last_name': 'Test',
            'phone_number': '',
            'password1': 'TestPass@123',
            'password2': 'TestPass@123',
        }

    def test_valid_email_accepted(self):
        data = {**self.valid_base, 'email': 'user@gmail.com'}
        self.client.post(reverse('register'), data)
        self.assertTrue(User.objects.filter(username='emailtest').exists())

    def test_email_without_at_rejected(self):
        data = {**self.valid_base, 'email': 'notanemail'}
        self.client.post(reverse('register'), data)
        self.assertFalse(User.objects.filter(username='emailtest').exists())

    def test_email_without_domain_extension_rejected(self):
        data = {**self.valid_base, 'email': 'user@nodot'}
        self.client.post(reverse('register'), data)
        self.assertFalse(User.objects.filter(username='emailtest').exists())

    def test_email_with_subdomain_accepted(self):
        data = {**self.valid_base, 'email': 'user@mail.university.edu'}
        self.client.post(reverse('register'), data)
        self.assertTrue(User.objects.filter(username='emailtest').exists())


class PhoneValidationTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.valid_base = {
            'first_name': 'Phone',
            'last_name': 'Test',
            'email': 'phonetest@example.com',
            'password1': 'TestPass@123',
            'password2': 'TestPass@123',
        }

    def test_valid_phone_accepted(self):
        data = {**self.valid_base, 'username': 'phonetest1', 'phone_number': '5551234567'}
        self.client.post(reverse('register'), data)
        self.assertTrue(User.objects.filter(username='phonetest1').exists())

    def test_phone_with_dashes_accepted(self):
        data = {**self.valid_base, 'username': 'phonetest2', 'phone_number': '555-123-456'}
        self.client.post(reverse('register'), data)
        self.assertTrue(User.objects.filter(username='phonetest2').exists())

    def test_phone_with_letters_rejected(self):
        data = {**self.valid_base, 'username': 'phonetest3', 'phone_number': 'abc1234567'}
        self.client.post(reverse('register'), data)
        self.assertFalse(User.objects.filter(username='phonetest3').exists())

    def test_phone_over_10_digits_rejected(self):
        data = {**self.valid_base, 'username': 'phonetest4', 'phone_number': '55512345678'}
        self.client.post(reverse('register'), data)
        self.assertFalse(User.objects.filter(username='phonetest4').exists())

    def test_empty_phone_accepted(self):
        """Phone is optional — empty should pass."""
        data = {**self.valid_base, 'username': 'phonetest5', 'phone_number': ''}
        self.client.post(reverse('register'), data)
        self.assertTrue(User.objects.filter(username='phonetest5').exists())


class OrderTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.student = User.objects.create_user('stu', password='pass1234')
        UserProfile.objects.create(user=self.student, role='student')
        self.location = Location.objects.create(
            name='Test Cafe', location_id='T1',
            small_box_stock=5, medium_box_stock=5, large_box_stock=5
        )
        self.client.login(username='stu', password='pass1234')

    def test_order_page_loads(self):
        response = self.client.get(reverse('order_place', args=[self.location.pk]))
        self.assertEqual(response.status_code, 200)

    def test_place_order_creates_order(self):
        self.client.post(reverse('order_place', args=[self.location.pk]), {
            'small_box_qty': 1,
            'medium_box_qty': 0,
            'large_box_qty': 0,
        })
        self.assertEqual(Order.objects.filter(user=self.student).count(), 1)

    def test_place_order_deducts_stock(self):
        self.client.post(reverse('order_place', args=[self.location.pk]), {
            'small_box_qty': 2,
            'medium_box_qty': 0,
            'large_box_qty': 0,
        })
        self.location.refresh_from_db()
        self.assertEqual(self.location.small_box_stock, 3)

    def test_cannot_place_two_active_orders(self):
        self.client.post(reverse('order_place', args=[self.location.pk]), {
            'small_box_qty': 1, 'medium_box_qty': 0, 'large_box_qty': 0,
        })
        self.client.post(reverse('order_place', args=[self.location.pk]), {
            'small_box_qty': 1, 'medium_box_qty': 0, 'large_box_qty': 0,
        })
        self.assertEqual(Order.objects.filter(user=self.student).count(), 1)

    def test_order_max_2_boxes(self):
        self.client.post(reverse('order_place', args=[self.location.pk]), {
            'small_box_qty': 2,
            'medium_box_qty': 1,
            'large_box_qty': 0,
        })
        # total = 3 > 2, should be rejected
        self.assertEqual(Order.objects.filter(user=self.student).count(), 0)

    def test_order_zero_boxes_rejected(self):
        self.client.post(reverse('order_place', args=[self.location.pk]), {
            'small_box_qty': 0,
            'medium_box_qty': 0,
            'large_box_qty': 0,
        })
        self.assertEqual(Order.objects.filter(user=self.student).count(), 0)

    def test_sustainability_score_increases(self):
        profile = UserProfile.objects.get(user=self.student)
        initial_score = profile.sustainability_score
        self.client.post(reverse('order_place', args=[self.location.pk]), {
            'small_box_qty': 1,
            'medium_box_qty': 1,
            'large_box_qty': 0,
        })
        profile.refresh_from_db()
        self.assertEqual(profile.sustainability_score, initial_score + 20)


class AdminTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_user('adm', password='pass1234')
        UserProfile.objects.create(user=self.admin, role='admin')
        self.student = User.objects.create_user('stu2', password='pass1234')
        UserProfile.objects.create(user=self.student, role='student')
        self.location = Location.objects.create(
            name='Cafe', location_id='C1',
            small_box_stock=5, medium_box_stock=5, large_box_stock=5
        )
        self.order = Order.objects.create(
            user=self.student, location=self.location,
            small_box_qty=1, status='pending'
        )
        self.client.login(username='adm', password='pass1234')

    def test_admin_can_see_orders(self):
        response = self.client.get(reverse('admin_orders'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.order.collection_code)

    def test_admin_can_approve_order(self):
        self.client.post(reverse('approve_order', args=[self.order.pk]))
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'active')

    def test_admin_can_complete_order(self):
        self.order.status = 'active'
        self.order.save()
        self.client.post(reverse('complete_order', args=[self.order.pk]))
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'completed')

    def test_student_cannot_access_admin(self):
        self.client.logout()
        self.client.login(username='stu2', password='pass1234')
        response = self.client.get(reverse('admin_home'))
        self.assertRedirects(response, reverse('student_home'), fetch_redirect_response=False)

    def test_admin_stock_page_loads(self):
        response = self.client.get(reverse('admin_stock'))
        self.assertEqual(response.status_code, 200)
