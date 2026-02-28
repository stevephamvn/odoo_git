{
    "name": "Job Public Summary",
    "summary": "Extend website job pages with a public-facing summary.",
    "version": "18.0.1.0.0",
    "category": "Human Resources/Recruitment",
    "author": "Custom",
    "website": "",
    "license": "LGPL-3",
    "depends": ["website_hr_recruitment"],
    "data": [
        "views/website_job_templates.xml",
    ],
    "assets": {
        "web.assets_frontend": [
            "xxbrc_job_public_summary/static/src/scss/xxbrc_job_public.scss",
        ],
        },
    "installable": True,
    "application": False,
}

