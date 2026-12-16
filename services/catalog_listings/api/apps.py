"""Django app config for the catalog+listings internal surface."""
from django.apps import AppConfig


class CatalogListingsApiConfig(AppConfig):
    name = "catalog_listings.api"
    label = "catalog_listings_api"
