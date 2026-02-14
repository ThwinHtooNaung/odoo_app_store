# -*- coding: utf-8 -*-

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class MmtUserModelAccess(models.Model):
    _name = "mmt.user_model_access"
    _description = "Per-user Model Access"
    _rec_name = "model_id"
    _order = "user_id, model_id"
    _sql_constraints = [
        ("user_model_unique", "unique(user_id, model_id)", "Access already configured for this user and model."),
    ]

    active = fields.Boolean(default=True)
    user_id = fields.Many2one("res.users", required=True, ondelete="cascade")
    model_id = fields.Many2one("ir.model", required=True, ondelete="cascade", domain=[("transient", "=", False)])

    perm_read = fields.Boolean(default=True)
    perm_write = fields.Boolean(default=False)
    perm_create = fields.Boolean(default=False)
    perm_unlink = fields.Boolean(default=False)

    group_id = fields.Many2one("res.groups", readonly=True, ondelete="set null")
    access_id = fields.Many2one("ir.model.access", readonly=True, ondelete="set null")

    @api.constrains("perm_read", "perm_write", "perm_create", "perm_unlink")
    def _check_read_is_required_for_other_perms(self):
        for rec in self:
            if (rec.perm_write or rec.perm_create or rec.perm_unlink) and not rec.perm_read:
                raise ValidationError("Read permission is required when enabling Write/Create/Delete.")

    def _ensure_group(self):
        self.ensure_one()
        if self.group_id:
            return self.group_id

        category = self.env.ref("model_access.module_category_model_access", raise_if_not_found=False)
        group = self.env["res.groups"].sudo().create(
            {
                "name": f"Model Access: {self.user_id.login} - {self.model_id.model}",
                "category_id": category.id if category else False,
                "users": [(4, self.user_id.id)],
            }
        )
        self.sudo().write({"group_id": group.id})
        return group

    def _sync_users_on_group(self):
        self.ensure_one()
        if not self.group_id:
            return
        self.group_id.sudo().write({"users": [(6, 0, [self.user_id.id])]})

    def _sync_ir_model_access(self):
        self.ensure_one()
        group = self._ensure_group()

        vals = {
            "name": f"mmt.user_model_access {self.user_id.login} {self.model_id.model}",
            "model_id": self.model_id.id,
            "group_id": group.id,
            "perm_read": bool(self.perm_read),
            "perm_write": bool(self.perm_write),
            "perm_create": bool(self.perm_create),
            "perm_unlink": bool(self.perm_unlink),
        }
        if self.access_id:
            self.access_id.sudo().write(vals)
        else:
            access = self.env["ir.model.access"].sudo().create(vals)
            self.sudo().write({"access_id": access.id})

    @api.model_create_multi
    def create(self, vals_list):
        recs = super().create(vals_list)
        for rec in recs:
            rec._sync_users_on_group()
            rec._sync_ir_model_access()
        return recs

    def write(self, vals):
        res = super().write(vals)
        for rec in self:
            rec._sync_users_on_group()
            rec._sync_ir_model_access()
        return res

    def unlink(self):
        groups = self.mapped("group_id")
        accesses = self.mapped("access_id")
        res = super().unlink()
        if accesses:
            accesses.sudo().unlink()
        if groups:
            groups.sudo().unlink()
        return res

