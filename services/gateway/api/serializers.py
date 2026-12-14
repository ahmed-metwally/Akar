"""The shapes the Gateway promises the client.

These are the contract: the schema in `contracts/openapi.yaml` is generated
from them, and the Flutter client is generated from that schema (issue #72). A
field renamed here is a field renamed in the app, which is exactly why the
check in tests/test_contract.py fails rather than warns.
"""
from rest_framework import serializers


class AccountSerializer(serializers.Serializer):
    """The account behind the current session."""

    account_id = serializers.UUIDField(
        help_text="CI proof: this text was changed without regenerating the contract.",
    )
