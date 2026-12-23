import csv
from io import StringIO

from src.models.website import Website


def safe_csv_value(value):
    if isinstance(value, str):
        if value.lstrip().startswith(
            ("=", "+", "-", "@")
        ) or value.startswith(("\t", "\r", "\n")):
            return "'" + value

    return value


def export_leads_to_csv(
    websites: list[Website],
) -> str:
    output = StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "ID",
        "Domain",
        "URL",
        "Company Name",
        "Magento Version",
        "Contact Email",
        "Contact URL",
        "Performance Score",
        "SEO Score",
        "Response Time (ms)",
        "Lead Score",
        "Priority",
        "Issues",
    ])

    for website in websites:
        scoring = (
            website.analysis_data or {}
        ).get("scoring", {})

        row = [
            website.id,
            website.domain,
            website.url,
            website.company_name,
            website.magento_version,
            website.contact_email,
            website.contact_url,
            website.performance_score,
            website.seo_score,
            website.response_time_ms,
            website.lead_score,
            scoring.get("priority"),
            "; ".join(website.issues or []),
        ]

        writer.writerow([
            safe_csv_value(value)
            for value in row
        ])

    return output.getvalue()
