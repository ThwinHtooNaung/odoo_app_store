# -*- coding: utf-8 -*-
{
    "name": "Model Access Control",
    "version": "18.0.1.0.0",
    "author": 'Coala',
    "category": "Administration",
    "summary": "Control per-user access (read/write/create/delete) for any model",
    "depends": ["base"],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "views/user_model_access_views.xml",
    ],
    "license": "LGPL-3",
    "installable": True,
    "application": False,
}
