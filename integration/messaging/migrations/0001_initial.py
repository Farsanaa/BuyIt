import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


def protect_mail(apps, schema_editor):
    if schema_editor.connection.vendor == 'postgresql':
        schema_editor.execute('ALTER TABLE messaging_message ENABLE ROW LEVEL SECURITY')
        schema_editor.execute('REVOKE ALL ON messaging_message FROM PUBLIC')
        for role in ('anon', 'authenticated'):
            with schema_editor.connection.cursor() as cursor:
                cursor.execute('SELECT 1 FROM pg_roles WHERE rolname=%s', [role])
                if cursor.fetchone():
                    schema_editor.execute('REVOKE ALL ON messaging_message FROM ' + schema_editor.quote_name(role))


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('products', '0002_category_parent'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Message',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('body', models.CharField(max_length=1500)),
                ('sent', models.DateTimeField(default=django.utils.timezone.now)),
                ('seen', models.BooleanField(default=False)),
                ('legacy_id', models.PositiveBigIntegerField(null=True, unique=True)),
                ('buyer', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='+', to=settings.AUTH_USER_MODEL)),
                ('owner', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='+', to=settings.AUTH_USER_MODEL)),
                ('product', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='+', to='products.product')),
                ('recipient', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='+', to=settings.AUTH_USER_MODEL)),
                ('sender', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='+', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'indexes': [models.Index(fields=['product', 'buyer', 'owner', 'id'], name='messaging_m_product_2dd59e_idx'), models.Index(fields=['recipient', 'seen', 'id'], name='messaging_m_recipie_7b1e89_idx')],
                'constraints': [models.CheckConstraint(condition=models.Q(models.Q(('buyer', models.F('owner')), _negated=True), models.Q(models.Q(('recipient', models.F('owner')), ('sender', models.F('buyer'))), models.Q(('recipient', models.F('buyer')), ('sender', models.F('owner'))), _connector='OR')), name='message_participants')],
            },
        ),
        migrations.RunPython(protect_mail, migrations.RunPython.noop),
    ]
