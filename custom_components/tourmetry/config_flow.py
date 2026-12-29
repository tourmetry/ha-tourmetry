"""Config flow for TourMetry."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .const import BRAND_NAME, DOMAIN


class TourmetryConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the TourMetry config flow."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Create the single TourMetry instance."""
        del user_input

        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")

        return self.async_create_entry(title=BRAND_NAME, data={})
