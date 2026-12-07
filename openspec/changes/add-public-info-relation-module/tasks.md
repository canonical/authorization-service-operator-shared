## 1. Implementation

- [x] 1.1 Create `src/authorization_service_operator_shared/public_info.py` implementing `AuthorizationServicePublicInfo` (and `ProviderData` alias), `AuthorizationServicePublicInfoProvider`, `AuthorizationServicePublicInfoRequirer`, and associated event classes (`AuthorizationServicePublicInfoReadyEvent`, `AuthorizationServicePublicInfoRemovedEvent`, `AuthorizationServicePublicInfoProviderEvents`, `AuthorizationServicePublicInfoRequirerEvents`) for the `authorization-service-public-info` relation (`interface: authorization_service_public_info`).
- [x] 1.2 Export `AuthorizationServicePublicInfo`, `AuthorizationServicePublicInfoProvider`, `AuthorizationServicePublicInfoRequirer`, `AuthorizationServicePublicInfoReadyEvent`, and `AuthorizationServicePublicInfoRemovedEvent` in `src/authorization_service_operator_shared/__init__.py`.

## 2. Testing & Quality

- [x] 2.1 Add unit tests in `tests/unit/test_public_info.py` covering provider `relation_created` (`on.ready`), leader/non-leader `update_relations_app_data` across single and multiple requirers, and requirer `is_ready()`, `get_provider_data()`, `get_service_url()`, `get_grpc_url()`, `relation_changed`, and `relation_broken` events.
- [x] 2.2 Run `uv run ruff format --check .`, `uv run ruff check .`, and `uv run pytest` to verify formatting, linting, and unit tests pass.

## 3. Documentation & OpenSpec

- [x] 3.1 Update `README.md` package layout and importing patterns to include `public_info.py` and its exported classes.
- [x] 3.2 Run `openspec validate --change "add-public-info-relation-module" --strict` to verify the OpenSpec change passes validation.
