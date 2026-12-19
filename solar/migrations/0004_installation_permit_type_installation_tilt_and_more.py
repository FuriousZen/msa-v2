from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('solar', '0003_installation_battery_installation_mount_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='installation',
            name='permit_type',
            field=models.CharField(default='Unknown', max_length=40),
        ),
        migrations.AddField(
            model_name='installation',
            name='tilt',
            field=models.FloatField(null=True),
        ),
        migrations.AddField(
            model_name='installation',
            name='work_type',
            field=models.CharField(default='Unknown', max_length=40),
        ),
    ]
