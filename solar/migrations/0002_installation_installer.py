from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('solar', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='installation',
            name='installer',
            field=models.CharField(choices=[('Other / unknown', 'Other / unknown'), ('All Energy Solar', 'All Energy Solar'), ('TruNorth', 'TruNorth'), ('Wolf River', 'Wolf River'), ('Frerichs', 'Frerichs'), ('BRS Field', 'BRS Field'), ('Apadana', 'Apadana'), ('Centauri', 'Centauri'), ('Three Rivers', 'Three Rivers'), ('Cedar Creek', 'Cedar Creek'), ('Powerfully Green', 'Powerfully Green'), ('Blue Raven', 'Blue Raven'), ('Ambia Energy', 'Ambia Energy'), ('Empire Solar', 'Empire Solar')], default='Other / unknown', max_length=40),
        ),
    ]
