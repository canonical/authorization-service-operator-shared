## Why

The existing `authorization-service-info` relation (`interface: authorization_service_info`) shares sensitive internal data—including PostgreSQL database credentials (`db_host`, `db_user`, `db_secret_id` / `db-password`), schema migration state, and OpenFGA store/model IDs—meant strictly for internal Authorization Service components (Worker and Listener). Downstream services such as `tenant-service` and `hook-service` only need the Authorization Service's HTTP (`service_url`) and gRPC (`grpc_url`) endpoints and must not be granted access to sensitive database credentials, requiring a separate public relation interface (`authorization-service-public-info`, `interface: authorization_service_public_info`) modeled after `tenant_service_info`.

## What Changes

- Add `src/authorization_service_operator_shared/public_info.py` implementing the `authorization-service-public-info` relation (`interface: authorization_service_public_info`), modeled after `charms.tenant_service.v0.tenant_service_info`:
  - `AuthorizationServicePublicInfo` (and alias `ProviderData`): Pydantic `BaseModel` validating `service_url: str` and `grpc_url: str`.
  - `AuthorizationServicePublicInfoProvider`: Juju provider component (`ops.Object`) observing `relation_created` on `authorization-service-public-info` (emitting `on.ready` / `AuthorizationServicePublicInfoReadyEvent`) and providing `update_relations_app_data(service_url: str, grpc_url: str)` (leader-only) to publish `service_url` and `grpc_url` into all active relation application databags.
  - `AuthorizationServicePublicInfoRequirer`: Juju requirer component (`ops.Object`) observing `relation_changed` and `relation_broken` on `authorization-service-public-info` (emitting `on.authorization_service_public_info_changed` and `on.authorization_service_public_info_removed`), with `is_ready()`, `get_provider_data()`, `get_service_url()`, and `get_grpc_url()` helper methods.
- Export `AuthorizationServicePublicInfo`, `AuthorizationServicePublicInfoProvider`, `AuthorizationServicePublicInfoRequirer`, `AuthorizationServicePublicInfoReadyEvent`, and `AuthorizationServicePublicInfoRemovedEvent` from `authorization_service_operator_shared/__init__.py`.
- Add unit tests in `tests/unit/test_public_info.py` and update `README.md`.

## Capabilities

### New Capabilities
- `public-info-relation`: Provider and requirer components for the `authorization-service-public-info` relation (`interface: authorization_service_public_info`) sharing non-sensitive `service_url` and `grpc_url` endpoints with downstream services.

### Modified Capabilities
<!-- None -->

## Impact

- **Shared library package**: `src/authorization_service_operator_shared/public_info.py`, `src/authorization_service_operator_shared/__init__.py`, `README.md`.
- **Unit tests**: `tests/unit/test_public_info.py`.
- **Downstream consumers**: `authorization-service-operator` (provider) and multiple requirer charms (`tenant-service-operator`, `hook-service-operator`, etc.).
