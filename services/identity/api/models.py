"""Models for the `identity` service.

Every model is `managed = False`: the schema is owned by hand-written SQL in
db/identity/migrations, and Django never creates, alters or drops a table here
(ADR-0005 decision 1).

Table names are schema-qualified on purpose. search_path is kept minimal
(see _shared.settings_base), so an unqualified name cannot resolve to another
service's table by accident.

The tables still live in `public` until #28 moves them into the `identity`
schema. This module stays empty until that move lands, so the models are
written once against their final location.
"""
