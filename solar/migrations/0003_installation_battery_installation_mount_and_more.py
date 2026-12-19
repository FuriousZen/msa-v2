from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('solar', '0002_installation_installer'),
    ]

    operations = [
        migrations.AddField(
            model_name='installation',
            name='battery',
            field=models.BooleanField(null=True),
        ),
        migrations.AddField(
            model_name='installation',
            name='mount',
            field=models.CharField(default='Unknown', max_length=40),
        ),
        migrations.AddField(
            model_name='installation',
            name='project_id',
            field=models.CharField(max_length=100, null=True, unique=True),
        ),
        migrations.AddField(
            model_name='installation',
            name='size_kw',
            field=models.FloatField(null=True),
        ),
        migrations.AddField(
            model_name='snapshot',
            name='kind',
            field=models.CharField(default='public', max_length=16),
        ),
        migrations.AlterField(
            model_name='installation',
            name='city',
            field=models.CharField(default='Unknown', max_length=80),
        ),
        migrations.AlterField(
            model_name='installation',
            name='installer',
            field=models.CharField(default='Other / unknown', max_length=100),
        ),
        migrations.AlterField(
            model_name='installation',
            name='residential',
            field=models.BooleanField(null=True),
        ),
    ]
