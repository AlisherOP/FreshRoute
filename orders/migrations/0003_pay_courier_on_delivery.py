from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("orders", "0002_card_and_cash_payment_tracking"),
    ]

    operations = [
        migrations.RenameField(
            model_name="order",
            old_name="cash_collected_at",
            new_name="payment_collected_at",
        ),
        migrations.RemoveField(
            model_name="order",
            name="card_holder_name",
        ),
        migrations.RemoveField(
            model_name="order",
            name="card_last4",
        ),
        migrations.AlterField(
            model_name="order",
            name="payment_method",
            field=models.CharField(
                choices=[("COD", "Cash to courier"), ("CARD", "Card to courier"), ("STRIPE", "Paid online")],
                max_length=20,
            ),
        ),
    ]
