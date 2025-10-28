from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('rbac', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='menu',
            name='permission_code',
            field=models.CharField(blank=True, db_index=True, default='', max_length=100, verbose_name='权限代码'),
        ),
    ]








