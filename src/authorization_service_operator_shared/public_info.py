# Copyright 2026 Canonical Ltd.
# See LICENSE file for licensing details.

"""Interface module for sharing public Authorization Service endpoint info.

This module provides a Python API for both providing and requesting public
Authorization Service deployment info (`service_url` and `grpc_url`) over the
`authorization-service-public-info` relation (`interface: authorization_service_public_info`).

Unlike `authorization-service-info` (which shares sensitive PostgreSQL credentials
with internal Worker and Listener components), this relation shares only the HTTP
and gRPC endpoints required by downstream services (e.g. `tenant-service`, `hook-service`).
"""

import logging

from ops.charm import (
    CharmBase,
    RelationBrokenEvent,
    RelationChangedEvent,
    RelationCreatedEvent,
)
from ops.framework import EventBase, EventSource, Object, ObjectEvents
from pydantic import BaseModel, ValidationError

RELATION_NAME = "authorization-service-public-info"
DEFAULT_RELATION_NAME = RELATION_NAME
INTERFACE_NAME = "authorization_service_public_info"

logger = logging.getLogger(__name__)


class AuthorizationServicePublicInfo(BaseModel):
    """Data published by the authorization-service into the relation databag."""

    service_url: str
    grpc_url: str


ProviderData = AuthorizationServicePublicInfo


class AuthorizationServicePublicInfoReadyEvent(EventBase):
    """Event emitted when the provider populates the relation with info."""


class AuthorizationServicePublicInfoRemovedEvent(EventBase):
    """Event emitted when the relation is removed or data is no longer available."""


class AuthorizationServicePublicInfoProviderEvents(ObjectEvents):
    """Events for AuthorizationServicePublicInfoProvider."""

    ready = EventSource(AuthorizationServicePublicInfoReadyEvent)


class AuthorizationServicePublicInfoRequirerEvents(ObjectEvents):
    """Events for AuthorizationServicePublicInfoRequirer."""

    authorization_service_public_info_changed = EventSource(AuthorizationServicePublicInfoReadyEvent)
    authorization_service_public_info_removed = EventSource(AuthorizationServicePublicInfoRemovedEvent)


class AuthorizationServicePublicInfoProvider(Object):
    """Provider side of the authorization-service-public-info relation."""

    on = AuthorizationServicePublicInfoProviderEvents()

    def __init__(self, charm: CharmBase, relation_name: str = RELATION_NAME) -> None:
        super().__init__(charm, relation_name)
        self._charm = charm
        self._relation_name = relation_name

        self.framework.observe(
            self._charm.on[relation_name].relation_created,
            self._on_relation_created,
        )

    def _on_relation_created(self, event: RelationCreatedEvent) -> None:
        self.on.ready.emit()

    def update_relations_app_data(self, service_url: str, grpc_url: str) -> None:
        """Write the HTTP and gRPC URLs into all active relation databags."""
        if not self._charm.unit.is_leader():
            return

        data = AuthorizationServicePublicInfo(service_url=service_url, grpc_url=grpc_url)
        relations = self._charm.model.relations.get(self._relation_name, [])
        for relation in relations:
            relation.data[self._charm.app].update(data.model_dump())

    publish_info = update_relations_app_data


class AuthorizationServicePublicInfoRequirer(Object):
    """Requirer side of the authorization-service-public-info relation."""

    on = AuthorizationServicePublicInfoRequirerEvents()

    def __init__(self, charm: CharmBase, relation_name: str = RELATION_NAME) -> None:
        super().__init__(charm, relation_name)
        self._charm = charm
        self._relation_name = relation_name

        self.framework.observe(
            self._charm.on[relation_name].relation_changed,
            self._on_relation_changed,
        )
        self.framework.observe(
            self._charm.on[relation_name].relation_broken,
            self._on_relation_broken,
        )

    def _on_relation_changed(self, event: RelationChangedEvent) -> None:
        if not event.relation.app:
            return
        if not event.relation.data.get(event.relation.app):
            return
        self.on.authorization_service_public_info_changed.emit()

    def _on_relation_broken(self, event: RelationBrokenEvent) -> None:
        self.on.authorization_service_public_info_removed.emit()

    def is_ready(self) -> bool:
        """Return True if the relation exists and contains valid data."""
        relation = self._charm.model.get_relation(self._relation_name)
        if not relation or not relation.app:
            return False
        data = relation.data[relation.app]
        return bool(data.get("service_url") and data.get("grpc_url"))

    def get_provider_data(self) -> AuthorizationServicePublicInfo | None:
        """Return parsed AuthorizationServicePublicInfo, or None if unavailable or invalid."""
        relation = self._charm.model.get_relation(self._relation_name)
        if not relation or not relation.app:
            return None
        raw = dict(relation.data[relation.app])
        if not raw.get("service_url") or not raw.get("grpc_url"):
            return None
        try:
            return AuthorizationServicePublicInfo(**raw)
        except ValidationError:
            logger.warning("Invalid data in authorization-service-public-info relation databag")
            return None

    get_info = get_provider_data

    def get_service_url(self) -> str | None:
        """Return the authorization-service HTTP URL, or None if unavailable."""
        data = self.get_provider_data()
        return data.service_url if data else None

    def get_grpc_url(self) -> str | None:
        """Return the authorization-service gRPC URL, or None if unavailable."""
        data = self.get_provider_data()
        return data.grpc_url if data else None
