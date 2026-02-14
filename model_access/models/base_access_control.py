# -*- coding: utf-8 -*-

from odoo import models
from odoo.exceptions import AccessError


class BaseAccessControl(models.AbstractModel):
    _inherit = "base"

    def _check_access(self, operation):
        result = super()._check_access(operation)
        if result:
            return result

        if getattr(self.env, "su", False):
            return None

        model_name = getattr(self, "_name", None) or ""
        if not model_name:
            return None

        # Avoid breaking low-level/security configuration models and avoid self-recursion.
        if model_name.startswith("ir.") or model_name in (
            "res.users",
            "res.groups",
            "mmt.user_model_access",
        ):
            return None

        rule = (
            self.env["mmt.user_model_access"]
            .sudo()
            .search(
                [("active", "=", True), ("user_id", "=", self.env.uid), ("model_id.model", "=", model_name)],
                limit=1,
            )
        )
        if not rule:
            return None

        allowed = {
            "read": bool(rule.perm_read),
            "write": bool(rule.perm_write),
            "create": bool(rule.perm_create),
            "unlink": bool(rule.perm_unlink),
        }.get(operation, True)

        if allowed:
            return None

        return self, lambda: AccessError(
            f"Operation '{operation}' is blocked by per-user model access for model '{model_name}'."
        )
