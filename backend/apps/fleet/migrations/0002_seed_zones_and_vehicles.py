from django.db import migrations

from apps.fleet.constants import VEHICLE_COUNT, ZONES


def seed_zones_and_vehicles(apps, schema_editor):
    Zone = apps.get_model('fleet', 'Zone')
    Vehicle = apps.get_model('fleet', 'Vehicle')

    Zone.objects.bulk_create(
        [
            Zone(zone_id=zone_id, name=zone_id.replace('_', ' ').title())
            for zone_id in ZONES
        ],
        ignore_conflicts=True,
    )
    Vehicle.objects.bulk_create(
        [Vehicle(vehicle_id=f'v-{i}') for i in range(1, VEHICLE_COUNT + 1)],
        ignore_conflicts=True,
    )


def unseed_zones_and_vehicles(apps, schema_editor):
    Zone = apps.get_model('fleet', 'Zone')
    Vehicle = apps.get_model('fleet', 'Vehicle')
    Zone.objects.filter(zone_id__in=ZONES).delete()
    Vehicle.objects.filter(
        vehicle_id__in=[f'v-{i}' for i in range(1, VEHICLE_COUNT + 1)]
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('fleet', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_zones_and_vehicles, unseed_zones_and_vehicles),
    ]
