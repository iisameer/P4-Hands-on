import json
from io import StringIO
from ipaddress import ip_address
from pathlib import Path

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .admin import DeviceAdmin
from .models import Device
from .management.commands.seed_devices import DEMO_DEVICES


class DeviceModelTests(TestCase):
	def test_default_status_and_string(self):
		device = Device.objects.create(device_id='RTR-101', device_name='Branch Router',
									   device_type=Device.DeviceType.ROUTER, ip_address='192.168.10.1',
									   location='Chennai')
		self.assertEqual(device.status, Device.Status.ONLINE)
		self.assertEqual(str(device), 'RTR-101 - Branch Router')
		self.assertIsNotNone(device.created_at)

	def test_device_id_is_unique(self):
		Device.objects.create(device_id='RTR-101', device_name='Router', device_type='router',
							  ip_address='192.168.10.1', location='Chennai')
		with self.assertRaises(IntegrityError), transaction.atomic():
			Device.objects.create(device_id='RTR-101', device_name='Other', device_type='switch',
								  ip_address='192.168.10.2', location='Mumbai')

	def test_admin_registration(self):
		self.assertIsInstance(admin.site._registry[Device], DeviceAdmin)
		self.assertEqual(admin.site._registry[Device].list_filter, ('device_type', 'status'))


class DeviceAdminTests(TestCase):
	def setUp(self):
		self.user = get_user_model().objects.create_user(username='admin-test', is_staff=True, is_superuser=True)
		self.client.force_login(self.user)

	def test_admin_add_change_delete(self):
		add_url = reverse('admin:devices_device_add')
		data = {'device_id': 'RTR-201', 'device_name': 'Admin Router', 'device_type': 'router',
				'ip_address': '192.168.20.1', 'status': 'online', 'location': 'Chennai'}
		self.assertEqual(self.client.post(add_url, data).status_code, 302)
		device = Device.objects.get(device_id='RTR-201')
		data['device_name'] = 'Updated Router'
		self.assertEqual(self.client.post(reverse('admin:devices_device_change', args=[device.pk]), data).status_code, 302)
		device.refresh_from_db()
		self.assertEqual(device.device_name, 'Updated Router')
		self.assertEqual(self.client.post(reverse('admin:devices_device_delete', args=[device.pk]), {'post': 'yes'}).status_code, 302)
		self.assertFalse(Device.objects.filter(pk=device.pk).exists())

	def test_admin_list_search_and_filter(self):
		Device.objects.create(device_id='RTR-201', device_name='Admin Router', device_type='router',
							  ip_address='192.168.20.1', status='online', location='Chennai')
		Device.objects.create(device_id='SW-202', device_name='Office Switch', device_type='switch',
							  ip_address='192.168.20.2', status='offline', location='Mumbai')
		response = self.client.get(reverse('admin:devices_device_changelist'), {'q': 'RTR-201', 'status__exact': 'online'})
		self.assertContains(response, 'Admin Router')
		self.assertNotContains(response, 'Office Switch')


class DashboardTests(TestCase):
	def test_empty_dashboard_and_inventory(self):
		response = self.client.get(reverse('devices:dashboard'))
		self.assertEqual(response.context['totals'], {'total': 0, 'online': 0, 'offline': 0, 'locations': 0})
		self.assertContains(response, 'No devices registered yet.')
		self.assertContains(response, reverse('admin:devices_device_add'))
		self.assertContains(self.client.get(reverse('devices:device_list')), 'No devices registered yet.')

	def test_dashboard_counts_and_locations(self):
		Device.objects.create(device_id='RTR-101', device_name='Branch Router', device_type='router',
							  ip_address='192.168.10.1', status='online', location='Chennai')
		Device.objects.create(device_id='SW-201', device_name='Floor Switch', device_type='switch',
							  ip_address='192.168.10.2', status='offline', location='Mumbai')
		response = self.client.get(reverse('devices:dashboard'))
		self.assertEqual(response.context['totals'], {'total': 2, 'online': 1, 'offline': 1, 'locations': 2})
		self.assertContains(response, 'Branch Router')
		self.assertContains(response, 'Mumbai')

	def test_search_and_combined_filters(self):
		Device.objects.create(device_id='RTR-101', device_name='Chennai Router', device_type='router',
							  ip_address='192.168.10.1', status='online', location='Chennai')
		Device.objects.create(device_id='SW-201', device_name='Floor Switch', device_type='switch',
							  ip_address='192.168.10.2', status='offline', location='Mumbai')
		url = reverse('devices:device_list')
		for search in ('chennai', 'RTR-101', '192.168.10.1'):
			response = self.client.get(url, {'search': search})
			self.assertContains(response, 'Chennai Router')
			self.assertNotContains(response, 'Floor Switch')
		response = self.client.get(url, {'search': 'Mumbai', 'device_type': 'switch', 'status': 'offline'})
		self.assertContains(response, 'Floor Switch')
		self.assertNotContains(response, 'Chennai Router')
		self.assertContains(self.client.get(url, {'search': 'NoSuchDevice'}), 'No devices match your filters.')

	def test_filter_input_is_escaped(self):
		response = self.client.get(reverse('devices:device_list'), {'search': '<script>'})
		self.assertContains(response, '&lt;script&gt;')
		self.assertNotContains(response, '<script>')

	def test_individual_status_and_type_filters(self):
		Device.objects.create(device_id='RTR-101', device_name='Router', device_type='router',
							  ip_address='192.168.10.1', status='online', location='Chennai')
		Device.objects.create(device_id='SW-201', device_name='Switch', device_type='switch',
							  ip_address='192.168.10.2', status='offline', location='Mumbai')
		url = reverse('devices:device_list')
		response = self.client.get(url, {'status': 'offline'})
		self.assertContains(response, 'SW-201')
		self.assertNotContains(response, 'RTR-101')
		response = self.client.get(url, {'device_type': 'router'})
		self.assertContains(response, 'RTR-101')
		self.assertNotContains(response, 'SW-201')

	def test_swagger_page_documents_html_routes(self):
		response = self.client.get(reverse('devices:swagger'))
		self.assertContains(response, 'devices/openapi.json')
		schema = json.loads(Path(finders.find('devices/openapi.json')).read_text())
		self.assertEqual(set(schema['paths']), {reverse('devices:dashboard'), reverse('devices:device_list')})
		for path in schema['paths'].values():
			self.assertEqual(set(path['get']['responses']['200']['content']), {'text/html'})


class SeedDevicesTests(TestCase):
	def test_seed_counts_and_repeatability(self):
		first = StringIO()
		second = StringIO()
		call_command('seed_devices', stdout=first)
		call_command('seed_devices', stdout=second)
		self.assertIn('Created: 15; existing: 0; current total: 15', first.getvalue())
		self.assertIn('Created: 0; existing: 15; current total: 15', second.getvalue())
		self.assertEqual(Device.objects.count(), 15)
		self.assertEqual(Device.objects.filter(status='online').count(), 11)
		self.assertEqual(Device.objects.filter(status='offline').count(), 4)
		self.assertEqual(Device.objects.values('location').distinct().count(), 5)
		for device_type in ('router', 'switch', 'server'):
			self.assertEqual(Device.objects.filter(device_type=device_type).count(), 5)
		self.assertEqual(len({row[0] for row in DEMO_DEVICES}), 15)
		self.assertTrue(all(ip_address(row[3]).is_private for row in DEMO_DEVICES))
		self.assertEqual(self.client.get(reverse('devices:dashboard')).context['totals'],
						 {'total': 15, 'online': 11, 'offline': 4, 'locations': 5})

	def test_seed_preserves_existing_and_unrelated_records(self):
		Device.objects.create(device_id='RTR-101', device_name='Learner Router', device_type='router',
							  ip_address='10.1.1.1', status='offline', location='Pune')
		Device.objects.create(device_id='CUSTOM-1', device_name='Learner Server', device_type='server',
							  ip_address='10.1.1.2', status='online', location='Pune')
		output = StringIO()
		call_command('seed_devices', stdout=output)
		self.assertIn('Created: 14; existing: 1; current total: 16', output.getvalue())
		original = Device.objects.get(device_id='RTR-101')
		self.assertEqual((original.device_name, original.ip_address, original.status, original.location),
						 ('Learner Router', '10.1.1.1', 'offline', 'Pune'))
		self.assertTrue(Device.objects.filter(device_id='CUSTOM-1').exists())
