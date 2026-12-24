# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 arboeh
# Portions Copyright (c) 2026 TidjyDev (MIT), see THIRD_PARTY_NOTICES.md
"""Config flow for toABify integration."""

from __future__ import annotations

from typing import Any

from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult

from .const import DOMAIN


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Config flow handler for toABify."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Handle the initial setup step."""
        return self.async_create_entry(title="toABify", data={})
