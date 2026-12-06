from django.db import migrations, models


def update_extra_guest_counts(apps, schema_editor):
    Room = apps.get_model("App", "Room")
    db_alias = schema_editor.connection.alias
    rooms = Room.objects.using(db_alias).all().only("pk", "capacity")
    batch = []
    for room in rooms.iterator():
        room.extra_guest = max(room.capacity, 0) // 3
        batch.append(room)
        if len(batch) >= 500:
            Room.objects.using(db_alias).bulk_update(batch, ["extra_guest"])
            batch = []
    if batch:
        Room.objects.using(db_alias).bulk_update(batch, ["extra_guest"])


class Migration(migrations.Migration):
    dependencies = [
        ("App", "0032_roomcalendar"),
    ]

    operations = [
        migrations.AlterField(
            model_name="room",
            name="extra_guest",
            field=models.IntegerField(default=0, editable=False),
        ),
        migrations.RunPython(update_extra_guest_counts, migrations.RunPython.noop),
    ]
