# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 arboeh
# Portions Copyright (c) 2026 TidjyDev (MIT), see THIRD_PARTY_NOTICES.md
"""The toABify custom integration."""

from __future__ import annotations

import logging

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.components.frontend import add_extra_js_url, remove_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME, Platform
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import discovery

from .const import (
    DOMAIN,
    EVENT_TOAST,
    STATIC_PATH,
    STATIC_URL_PATH,
    TOAST_ENGINE_JS,
    WS_TYPE_SUBSCRIBE,
)
from .coordinator import ToastifyCoordinator

_LOGGER = logging.getLogger(__name__)


@websocket_api.websocket_command(
    {
        vol.Required("type"): WS_TYPE_SUBSCRIBE,
    }
)
@callback
def websocket_subscribe_toast(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict,
) -> None:
    """Subscribe to toast notifications via WebSocket."""

    @callback
    def forward_toast(event: Event) -> None:
        connection.send_message(websocket_api.event_message(msg["id"], event.data))

    connection.subscriptions[msg["id"]] = hass.bus.async_listen(EVENT_TOAST, forward_toast)
    connection.send_result(msg["id"])

    _LOGGER.info("WebSocket subscription established for toast notifications")


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Register static path, WebSocket command, and extra JS URL.

    Args:
        hass: HomeAssistant instance
        entry: ConfigEntry for this integration

    Returns:
        True if setup succeeded

    Raises:
        ConfigEntryNotReady: If static path registration fails
    """
    _LOGGER.debug("Setting up toABify integration")

    coordinator = ToastifyCoordinator(hass, entry)
    try:
        toast_path_config = StaticPathConfig(
            url_path=STATIC_URL_PATH,
            path=hass.config.path(STATIC_PATH),
            cache_headers=False,
        )
        await hass.http.async_register_static_paths([toast_path_config])
        _LOGGER.debug("Static path registered: %s", STATIC_URL_PATH)
    except Exception as err:
        _LOGGER.error("Failed to register static path for toABify: %s", err)
        raise ConfigEntryNotReady(f"Failed to register static path: {err}") from err

    websocket_api.async_register_command(hass, websocket_subscribe_toast)
    add_extra_js_url(hass, TOAST_ENGINE_JS)

    coordinator.async_register_static_path(STATIC_URL_PATH)
    coordinator.async_register_ws_command(WS_TYPE_SUBSCRIBE)
    coordinator.async_register_js_url(TOAST_ENGINE_JS)

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = coordinator

    await discovery.async_load_platform(hass, Platform.NOTIFY, DOMAIN, {CONF_NAME: DOMAIN}, {})

    _LOGGER.info("toABify integration setup complete")
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry.

    Args:
        hass: HomeAssistant instance
        entry: ConfigEntry to unload

    Returns:
        True if unload succeeded
    """
    _LOGGER.debug("Unloading toABify integration")

    if DOMAIN in hass.data and entry.entry_id in hass.data[DOMAIN]:
        coordinator: ToastifyCoordinator = hass.data[DOMAIN].pop(entry.entry_id)

        # Remove the extra JS URL registered via add_extra_js_url
        for js_url in coordinator.js_urls:
            try:
                remove_extra_js_url(hass, js_url)
            except ValueError:
                _LOGGER.debug("JS URL %s was not registered", js_url)

        hass.services.async_remove(Platform.NOTIFY, DOMAIN)

        _LOGGER.info("toABify integration unloaded")
        return True

    _LOGGER.warning("toABify config entry %s not found in data", entry.entry_id)
    return True
