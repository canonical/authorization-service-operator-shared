## ADDED Requirements

### Requirement: Authorization Service Public Info Relation Provider
`AuthorizationServicePublicInfoProvider` SHALL handle `relation_created` on the `authorization-service-public-info` endpoint (`interface: authorization_service_public_info`), emit `AuthorizationServicePublicInfoReadyEvent` (`on.ready`), and allow leader units to publish `service_url` and `grpc_url` into the application databag of all connected relations via `update_relations_app_data(service_url, grpc_url)`.

#### Scenario: Leader unit publishes service_url and grpc_url to multiple requirer relations
- **WHEN** `update_relations_app_data(service_url="http://authz:8080", grpc_url="authz:50051")` is called on a leader unit with one or more active `authorization-service-public-info` relations
- **THEN** it SHALL validate the data with `AuthorizationServicePublicInfo` and write `{"service_url": "http://authz:8080", "grpc_url": "authz:50051"}` into `relation.data[self._charm.app]` for every active relation on the endpoint

#### Scenario: Non-leader unit does not write relation data
- **WHEN** `update_relations_app_data(...)` is called on a non-leader unit
- **THEN** it SHALL return without modifying any relation databag

#### Scenario: Relation created event emits provider ready event
- **WHEN** a new `authorization-service-public-info` relation is created
- **THEN** `AuthorizationServicePublicInfoProvider` SHALL emit `self.on.ready` (`AuthorizationServicePublicInfoReadyEvent`)

---

### Requirement: Authorization Service Public Info Relation Requirer
`AuthorizationServicePublicInfoRequirer` SHALL observe `relation_changed` and `relation_broken` on the `authorization-service-public-info` endpoint, emit `authorization_service_public_info_changed` when valid remote application data arrives and `authorization_service_public_info_removed` when the relation is broken, and provide `is_ready()`, `get_provider_data()`, `get_service_url()`, and `get_grpc_url()` to inspect the published endpoints.

#### Scenario: Requirer reads valid service_url and grpc_url from databag
- **WHEN** an `authorization-service-public-info` relation exists and the provider application databag contains non-empty `service_url` and `grpc_url`
- **THEN** `is_ready()` SHALL return `True`
- **AND** `get_provider_data()` SHALL return an `AuthorizationServicePublicInfo` instance with matching `service_url` and `grpc_url`
- **AND** `get_service_url()` and `get_grpc_url()` SHALL return the respective URL strings

#### Scenario: Requirer handles missing relation or incomplete databag
- **WHEN** no `authorization-service-public-info` relation exists, or `relation.app` is `None`, or either `service_url` or `grpc_url` is missing or empty in the databag
- **THEN** `is_ready()` SHALL return `False`
- **AND** `get_provider_data()`, `get_service_url()`, and `get_grpc_url()` SHALL return `None`

#### Scenario: Relation changed event emits changed event when app data is present
- **WHEN** `relation_changed` fires on `authorization-service-public-info` and `event.relation.data.get(event.relation.app)` is non-empty
- **THEN** `AuthorizationServicePublicInfoRequirer` SHALL emit `self.on.authorization_service_public_info_changed`

#### Scenario: Relation broken event emits removed event
- **WHEN** `relation_broken` fires on `authorization-service-public-info`
- **THEN** `AuthorizationServicePublicInfoRequirer` SHALL emit `self.on.authorization_service_public_info_removed`
