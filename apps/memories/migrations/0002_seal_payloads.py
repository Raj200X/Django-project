from django.db import migrations


CREATE_FUNCTION = r"""
CREATE OR REPLACE FUNCTION timecapsule_guard_sealed_payload() RETURNS trigger AS $$
DECLARE
    old_deadline timestamptz;
    new_deadline timestamptz;
    checked_at timestamptz := clock_timestamp();
BEGIN
    IF TG_OP IN ('UPDATE', 'DELETE') THEN
        IF TG_TABLE_NAME = 'memories_capsulecontribution' THEN
            SELECT c.contribution_deadline INTO old_deadline
              FROM capsules_capsulemembership m JOIN capsules_capsule c ON c.id = m.capsule_id
             WHERE m.id = OLD.membership_id;
        ELSE
            SELECT c.contribution_deadline INTO old_deadline
              FROM memories_capsulecontribution x
              JOIN capsules_capsulemembership m ON m.id = x.membership_id
              JOIN capsules_capsule c ON c.id = m.capsule_id
             WHERE x.id = OLD.contribution_id;
        END IF;
        IF old_deadline IS NOT NULL AND checked_at >= old_deadline THEN
            RAISE EXCEPTION 'Capsule contribution is sealed' USING ERRCODE = 'check_violation';
        END IF;
    END IF;

    IF TG_OP IN ('INSERT', 'UPDATE') THEN
        IF TG_TABLE_NAME = 'memories_capsulecontribution' THEN
            SELECT c.contribution_deadline INTO new_deadline
              FROM capsules_capsulemembership m JOIN capsules_capsule c ON c.id = m.capsule_id
             WHERE m.id = NEW.membership_id;
        ELSE
            SELECT c.contribution_deadline INTO new_deadline
              FROM memories_capsulecontribution x
              JOIN capsules_capsulemembership m ON m.id = x.membership_id
              JOIN capsules_capsule c ON c.id = m.capsule_id
             WHERE x.id = NEW.contribution_id;
        END IF;
        IF new_deadline IS NOT NULL AND checked_at >= new_deadline THEN
            RAISE EXCEPTION 'Capsule contribution is sealed' USING ERRCODE = 'check_violation';
        END IF;
    END IF;

    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
"""

CREATE_TRIGGERS = (
    """
CREATE TRIGGER timecapsule_contribution_seal_guard
BEFORE INSERT OR UPDATE OR DELETE ON memories_capsulecontribution
FOR EACH ROW EXECUTE FUNCTION timecapsule_guard_sealed_payload();
""",

    """
CREATE TRIGGER timecapsule_attachment_seal_guard
BEFORE INSERT OR UPDATE OR DELETE ON memories_capsuleattachment
FOR EACH ROW EXECUTE FUNCTION timecapsule_guard_sealed_payload();
""",

    """
CREATE TRIGGER timecapsule_prediction_seal_guard
BEFORE INSERT OR UPDATE OR DELETE ON memories_prediction
FOR EACH ROW EXECUTE FUNCTION timecapsule_guard_sealed_payload();
""",
)

DROP_GUARD = (
    "DROP TRIGGER IF EXISTS timecapsule_prediction_seal_guard ON memories_prediction",
    "DROP TRIGGER IF EXISTS timecapsule_attachment_seal_guard ON memories_capsuleattachment",
    "DROP TRIGGER IF EXISTS timecapsule_contribution_seal_guard ON memories_capsulecontribution",
    "DROP FUNCTION IF EXISTS timecapsule_guard_sealed_payload()",
)


def install_guard(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        with schema_editor.connection.cursor() as cursor:
            cursor.execute(CREATE_FUNCTION)
            for statement in CREATE_TRIGGERS:
                cursor.execute(statement)


def remove_guard(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        with schema_editor.connection.cursor() as cursor:
            for statement in DROP_GUARD:
                cursor.execute(statement)


class Migration(migrations.Migration):
    dependencies = [("memories", "0001_initial")]

    operations = [migrations.RunPython(install_guard, remove_guard)]
