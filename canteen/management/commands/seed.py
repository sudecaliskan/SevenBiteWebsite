"""
Seed the database with initial locations and a demo admin + student account.
Run: python manage.py seed
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from canteen.models import Location, UserProfile


class Command(BaseCommand):
    help = 'Seed initial data (locations, admin user, demo student)'

    def handle(self, *args, **options):
        # Locations (mirroring the Kotlin app)
        locations_data = [
            {'name': 'Kırmızı Cafe', 'location_id': '1', 'small_box_stock': 10, 'medium_box_stock': 8, 'large_box_stock': 6},
            {'name': 'Mavi Cafe', 'location_id': '2', 'small_box_stock': 8, 'medium_box_stock': 6, 'large_box_stock': 4},
            {'name': 'Cafeteria', 'location_id': '3', 'small_box_stock': 15, 'medium_box_stock': 12, 'large_box_stock': 10},
            {'name': 'Glass Dome', 'location_id': '4', 'small_box_stock': 5, 'medium_box_stock': 5, 'large_box_stock': 3},
        ]
        for loc in locations_data:
            obj, created = Location.objects.get_or_create(
                location_id=loc['location_id'],
                defaults=loc
            )
            if created:
                self.stdout.write(f'  Created location: {obj.name}')
            else:
                self.stdout.write(f'  Location already exists: {obj.name}')

        # Admin user
        if not User.objects.filter(username='admin').exists():
            admin = User.objects.create_superuser('admin', 'admin@sevenbite.com', 'admin123')
            admin.first_name = 'Admin'
            admin.last_name = 'User'
            admin.save()
            UserProfile.objects.create(user=admin, role='admin', sustainability_score=0)
            self.stdout.write('  Created admin user: admin / admin123')

        # Demo student
        if not User.objects.filter(username='student').exists():
            student = User.objects.create_user('student', 'student@sevenbite.com', 'student123')
            student.first_name = 'Demo'
            student.last_name = 'Student'
            student.save()
            UserProfile.objects.create(user=student, role='student', sustainability_score=50)
            self.stdout.write('  Created student user: student / student123')

        self.stdout.write(self.style.SUCCESS('\n✅ Seed complete!'))
        self.stdout.write('  Admin login: admin / admin123')
        self.stdout.write('  Student login: student / student123')
