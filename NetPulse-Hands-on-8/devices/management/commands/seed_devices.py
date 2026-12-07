from django.core.management.base import BaseCommand
from django.db import transaction

from devices.models import Device

DEMO_DEVICES = (
    ('RTR-101', 'Chennai-Core-Router', 'router', '192.168.10.11', 'online', 'Chennai'),
    ('RTR-102', 'Bengaluru-Branch-Router', 'router', '192.168.10.12', 'offline', 'Bengaluru'),
    ('RTR-103', 'Hyderabad-Edge-Router', 'router', '192.168.10.13', 'online', 'Hyderabad'),
    ('RTR-104', 'Coimbatore-Router', 'router', '192.168.10.14', 'online', 'Coimbatore'),
    ('RTR-105', 'Mumbai-Router', 'router', '192.168.10.15', 'online', 'Mumbai'),
    ('SW-201', 'Chennai-Core-Switch', 'switch', '10.20.10.21', 'online', 'Chennai'),
    ('SW-202', 'Bengaluru-Floor-Switch', 'switch', '10.20.10.22', 'online', 'Bengaluru'),
    ('SW-203', 'Hyderabad-Branch-Switch', 'switch', '10.20.10.23', 'offline', 'Hyderabad'),
    ('SW-204', 'Coimbatore-Lab-Switch', 'switch', '10.20.10.24', 'online', 'Coimbatore'),
    ('SW-205', 'Mumbai-Access-Switch', 'switch', '10.20.10.25', 'online', 'Mumbai'),
    ('SRV-301', 'Chennai-App-Server', 'server', '172.16.10.31', 'online', 'Chennai'),
    ('SRV-302', 'Bengaluru-Database-Server', 'server', '172.16.10.32', 'offline', 'Bengaluru'),
    ('SRV-303', 'Hyderabad-Backup-Server', 'server', '172.16.10.33', 'online', 'Hyderabad'),
    ('SRV-304', 'Coimbatore-File-Server', 'server', '172.16.10.34', 'offline', 'Coimbatore'),
    ('SRV-305', 'Mumbai-Monitoring-Server', 'server', '172.16.10.35', 'online', 'Mumbai'),
)


class Command(BaseCommand):
    help = 'Add the 15 NetPulse demo devices without modifying existing records.'

    @transaction.atomic
    def handle(self, *args, **options):
        created_count = 0
        for device_id, name, device_type, ip_address, status, location in DEMO_DEVICES:
            _, created = Device.objects.get_or_create(device_id=device_id, defaults={
                'device_name': name, 'device_type': device_type, 'ip_address': ip_address,
                'status': status, 'location': location,
            })
            created_count += int(created)
        self.stdout.write(f'Created: {created_count}; existing: {len(DEMO_DEVICES) - created_count}; '
                          f'current total: {Device.objects.count()}')