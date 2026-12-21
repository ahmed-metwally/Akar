"""Models for the `identity` service.

Every model is `managed = False`: the schema is owned by hand-written SQL in
db/identity/migrations, and Django never creates, alters or drops a table here
(ADR-0005 decision 1).

Table names are schema-qualified on purpose. search_path is kept minimal
(see _shared.settings_base), so an unqualified name cannot resolve to another
service's table by accident.

The tables now live in the `identity` schema (#28 ·
db/identity/migrations/0002_identity_tables.sql), so a model written here
carries `identity"."<table>` as its db_table.

This module is still empty: a model with no caller is a model no test runs,
and the service has no endpoint yet. The first endpoint that needs a table
writes its model, qualified as above.
"""
