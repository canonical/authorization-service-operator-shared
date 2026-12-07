# Copyright 2026 Canonical Ltd.
# See LICENSE file for licensing details.

"""Unit tests for authorization_service_operator_shared.public_info module."""

from unittest.mock import MagicMock

from ops.charm import CharmBase

from authorization_service_operator_shared.public_info import (
    INTERFACE_NAME,
    RELATION_NAME,
    AuthorizationServicePublicInfo,
    AuthorizationServicePublicInfoProvider,
    AuthorizationServicePublicInfoRequirer,
    ProviderData,
)


def _make_mock_charm() -> MagicMock:
    """Create a mock charm with ops Object attributes configured."""
    charm = MagicMock(spec=CharmBase)
    charm.framework = MagicMock()
    charm.handle = MagicMock()
    charm.on = MagicMock()
    charm.app.name = "authorization-service"
    return charm


def test_public_info_constants_and_alias() -> None:
    """Test module constants and ProviderData alias."""
    assert RELATION_NAME == "authorization-service-public-info"
    assert INTERFACE_NAME == "authorization_service_public_info"
    assert ProviderData is AuthorizationServicePublicInfo


def test_provider_on_relation_created_emits_ready() -> None:
    """Test provider emits ready event when relation_created fires."""
    charm = _make_mock_charm()
    provider = AuthorizationServicePublicInfoProvider(charm)
    provider.on = MagicMock()

    event = MagicMock()
    provider._on_relation_created(event)

    provider.on.ready.emit.assert_called_once()


def test_provider_update_relations_app_data_non_leader() -> None:
    """Test provider does not write relation data on non-leader units."""
    charm = _make_mock_charm()
    charm.unit.is_leader.return_value = False

    provider = AuthorizationServicePublicInfoProvider(charm)
    provider.update_relations_app_data(
        service_url="http://authorization-service:8080",
        grpc_url="authorization-service:50051",
    )

    charm.model.relations.get.assert_not_called()


def test_provider_update_relations_app_data_leader_multiple_requirers() -> None:
    """Test provider writes service_url and grpc_url to all active relation databags when leader."""
    charm = _make_mock_charm()
    charm.unit.is_leader.return_value = True

    databag_1: dict[str, str] = {}
    relation_1 = MagicMock()
    relation_1.data = {charm.app: databag_1}

    databag_2: dict[str, str] = {}
    relation_2 = MagicMock()
    relation_2.data = {charm.app: databag_2}

    charm.model.relations.get.return_value = [relation_1, relation_2]

    provider = AuthorizationServicePublicInfoProvider(charm)
    provider.update_relations_app_data(
        service_url="http://authorization-service:8080",
        grpc_url="authorization-service:50051",
    )

    expected = {
        "service_url": "http://authorization-service:8080",
        "grpc_url": "authorization-service:50051",
    }
    assert databag_1 == expected
    assert databag_2 == expected


def test_requirer_when_no_relation() -> None:
    """Test requirer returns False/None when no relation exists."""
    charm = _make_mock_charm()
    charm.model.get_relation.return_value = None

    requirer = AuthorizationServicePublicInfoRequirer(charm)
    assert requirer.is_ready() is False
    assert requirer.get_provider_data() is None
    assert requirer.get_info() is None
    assert requirer.get_service_url() is None
    assert requirer.get_grpc_url() is None


def test_requirer_when_relation_has_no_app_or_incomplete_data() -> None:
    """Test requirer returns False/None when relation.app is None or data is incomplete."""
    charm = _make_mock_charm()
    relation = MagicMock()
    relation.app = None
    charm.model.get_relation.return_value = relation

    requirer = AuthorizationServicePublicInfoRequirer(charm)
    assert requirer.is_ready() is False
    assert requirer.get_provider_data() is None

    app = MagicMock()
    relation.app = app
    relation.data = {app: {"service_url": "http://authz:8080"}}
    assert requirer.is_ready() is False
    assert requirer.get_provider_data() is None
    assert requirer.get_service_url() is None
    assert requirer.get_grpc_url() is None


def test_requirer_valid_data() -> None:
    """Test requirer parses valid service_url and grpc_url from databag."""
    charm = _make_mock_charm()
    app = MagicMock()
    relation = MagicMock()
    relation.app = app
    relation.data = {
        app: {
            "service_url": "http://authorization-service:8080",
            "grpc_url": "authorization-service:50051",
        }
    }
    charm.model.get_relation.return_value = relation

    requirer = AuthorizationServicePublicInfoRequirer(charm)
    assert requirer.is_ready() is True

    data = requirer.get_provider_data()
    assert data is not None
    assert data.service_url == "http://authorization-service:8080"
    assert data.grpc_url == "authorization-service:50051"
    assert requirer.get_service_url() == "http://authorization-service:8080"
    assert requirer.get_grpc_url() == "authorization-service:50051"


def test_requirer_events() -> None:
    """Test requirer relation_changed and relation_broken event emission."""
    charm = _make_mock_charm()
    requirer = AuthorizationServicePublicInfoRequirer(charm)
    requirer.on = MagicMock()

    # relation_changed without app -> does not emit
    event_no_app = MagicMock()
    event_no_app.relation.app = None
    requirer._on_relation_changed(event_no_app)
    requirer.on.authorization_service_public_info_changed.emit.assert_not_called()

    # relation_changed with empty app databag -> does not emit
    app = MagicMock()
    event_empty = MagicMock()
    event_empty.relation.app = app
    event_empty.relation.data = {app: {}}
    requirer._on_relation_changed(event_empty)
    requirer.on.authorization_service_public_info_changed.emit.assert_not_called()

    # relation_changed with populated app databag -> emits changed
    event_valid = MagicMock()
    event_valid.relation.app = app
    event_valid.relation.data = {app: {"service_url": "http://authz:8080", "grpc_url": "authz:50051"}}
    requirer._on_relation_changed(event_valid)
    requirer.on.authorization_service_public_info_changed.emit.assert_called_once()

    # relation_broken -> emits removed
    requirer._on_relation_broken(MagicMock())
    requirer.on.authorization_service_public_info_removed.emit.assert_called_once()
