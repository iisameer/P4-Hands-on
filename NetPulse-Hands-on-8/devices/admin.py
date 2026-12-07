from django.contrib import admin

from .models import Device

admin.site.site_header = 'NetPulse administration'
admin.site.site_title = 'NetPulse admin'
admin.site.index_title = 'Network inventory'


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
	list_display = ('device_id', 'device_name', 'device_type', 'ip_address', 'status', 'location')
	search_fields = ('device_id', 'device_name', 'ip_address')
	list_filter = ('device_type', 'status')
	ordering = ('device_id',)
