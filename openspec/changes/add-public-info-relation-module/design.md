## Context

`authorization-service-operator-shared` currently provides `authorization_service_operator_shared.info` (`AuthorizationServiceInfoProvider` and `AuthorizationServiceInfoRequirer`) for the `authorization-service-info` relation (`interface: authorization_service_info`). That relation is designed for internal coordination between `authorization-service-operator` (Server) and its sibling components (`authorization-service-worker-operator` and `authorization-service-listener-operator`), exchanging sensitive PostgreSQL database credentials (`db_host`, `db_user`, `db_secret_id` / `db-password`), database migration versions, and OpenFGA store/model IDs.

Downstream services in the Identity Platform (such as `tenant-service` and `hook-service`) need to discover the Authorization Service's HTTP (`service_url`) and gRPC (`grpc_url`) endpoints without receiving internal database credentials or OpenFGA store secrets. In `tenant-service-operator`, `lib/charms/tenant_service/v0/tenant_service_info.py` establishes the standard pattern for sharing `service_url` and `grpc_url` over a public relation. Because Charmcraft libraries are deprecated in favor of shared Python packages for the Authorization Service family, this interface belongs in `authorization-service-operator-shared`.

## Goals / Non-Goals

**Goals:**
- Implement `authorization_service_operator_shared.public_info` supporting the `authorization-service-public-info` relation (`interface: authorization_service_public_info`).
- Mirror the API, Pydantic data validation, and event flow of `tenant_service_info.py` (`service_url` and `grpc_url` in the application relation databag) so both provider (`authorization-service-operator`) and multiple requirers (`tenant-service-operator`, `hook-service-operator`, etc.) have a consistent interface.
- Export the public classes from `authorization_service_operator_shared` and cover them with comprehensive unit tests.

**Non-Goals:**
- Modifying the existing internal `authorization-service-info` relation (`authorization_service_operator_shared.info`).
- Sharing any sensitive credentials, secrets, database details, or OpenFGA store/model IDs over `authorization-service-public-info`.

## Decisions

### 1. Dedicated Module `authorization_service_operator_shared.public_info` Modeled After `tenant_service_info.py`
- **Decision**: Create `src/authorization_service_operator_shared/public_info.py` with:
  - Constants:
    - `RELATION_NAME = "authorization-service-public-info"` (and `DEFAULT_RELATION_NAME = RELATION_NAME`)
    - `INTERFACE_NAME = "authorization_service_public_info"`
  - Data Model:
    - `AuthorizationServicePublicInfo(BaseModel)` (with `ProviderData = AuthorizationServicePublicInfo` alias for familiarity with `tenant_service_info.py`):
      ```python
      class AuthorizationServicePublicInfo(BaseModel):
          """Data published by the authorization-service into the relation databag."""

          service_url: str
          grpc_url: str
      ```
  - Events:
    - `AuthorizationServicePublicInfoReadyEvent(EventBase)`
    - `AuthorizationServicePublicInfoRemovedEvent(EventBase)`
    - `AuthorizationServicePublicInfoProviderEvents(ObjectEvents)`: `ready = EventSource(AuthorizationServicePublicInfoReadyEvent)`
    - `AuthorizationServicePublicInfoRequirerEvents(ObjectEvents)`:
      - `authorization_service_public_info_changed = EventSource(AuthorizationServicePublicInfoReadyEvent)`
      - `authorization_service_public_info_removed = EventSource(AuthorizationServicePublicInfoRemovedEvent)`
  - Provider (`AuthorizationServicePublicInfoProvider(Object)`):
    - Observes `self._charm.on[relation_name].relation_created` and emits `self.on.ready.emit()`.
    - Provides `update_relations_app_data(self, service_url: str, grpc_url: str) -> None` (with `publish_info` alias if desired, or `update_relations_app_data` matching `tenant_service_info.py`): checks `if not self._charm.unit.is_leader(): return`, validates via `AuthorizationServicePublicInfo(service_url=service_url, grpc_url=grpc_url)`, and updates `relation.data[self._charm.app].update(data.model_dump())` across all active relations in `self._charm.model.relations.get(self._relation_name, [])` (supporting multiple requirers simultaneously).
  - Requirer (`AuthorizationServicePublicInfoRequirer(Object)`):
    - Observes `relation_changed` and `relation_broken` on `self._charm.on[relation_name]`.
    - `_on_relation_changed`: checks `event.relation.app` and `event.relation.data.get(event.relation.app)` before emitting `self.on.authorization_service_public_info_changed.emit()`.
    - `_on_relation_broken`: emits `self.on.authorization_service_public_info_removed.emit()`.
    - `is_ready(self) -> bool`: returns `True` if the relation exists, has `relation.app`, and both `service_url` and `grpc_url` are non-empty in `relation.data[relation.app]`.
    - `get_provider_data(self) -> AuthorizationServicePublicInfo | None` (and `get_info()` alias): reads `relation.data[relation.app]`, checks `service_url` and `grpc_url` are non-empty, and validates with `AuthorizationServicePublicInfo(**raw)` (catching `ValidationError`, logging a warning, and returning `None`).
    - `get_service_url(self) -> str | None`: returns `data.service_url if data else None`.
    - `get_grpc_url(self) -> str | None`: returns `data.grpc_url if data else None`.
- **Rationale**: Directly matches `charms.tenant_service.v0.tenant_service_info` in structure, method signatures (`update_relations_app_data`, `is_ready`, `get_provider_data`, `get_service_url`, `get_grpc_url`), event names (`on.ready` on provider; `on.authorization_service_public_info_changed` / `on.authorization_service_public_info_removed` on requirer), and multi-requirer support (`for relation in relations:` on provider).
- **Alternatives considered**:
  - Adding `service_url` and `grpc_url` to `AuthorizationServiceInfo` in `info.py` (rejected: `authorization-service-info` grants database secret access and exposes internal DB/OpenFGA fields to every connected relation).

## Risks / Trade-offs

- **[Risk] Inconsistent naming between `tenant_service_info` (`ProviderData` / `get_provider_data`) and `authorization_service_operator_shared.info` (`AuthorizationServiceInfo` / `get_info`)** → Mitigation: Provide `AuthorizationServicePublicInfo` (aliased as `ProviderData`) and support both `get_provider_data()` and `get_info()` on the requirer so callers following either convention work seamlessly.
