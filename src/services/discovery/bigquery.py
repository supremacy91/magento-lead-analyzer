from google.cloud import bigquery

from src.config import settings


QUERY = """
    SELECT DISTINCT
        root_page AS website
    FROM
        `httparchive.crawl.pages`,
        UNNEST(technologies) AS t
    WHERE
        date = @snapshot_date
        AND client = 'mobile'
        AND is_root_page = TRUE
        AND t.technology = 'Magento'
    ORDER BY website
"""


def fetch_magento_websites() -> list[str]:
    client = bigquery.Client(
        project=settings.google_cloud_project
    )

    job_config = bigquery.QueryJobConfig(
        maximum_bytes_billed=20 * 1024**3,
        query_parameters=[
            bigquery.ScalarQueryParameter(
                "snapshot_date",
                "DATE",
                settings.discovery_snapshot_date,
            )
        ],
    )

    try:
        job = client.query(QUERY, job_config=job_config)

        return [
            row.website
            for row in job.result()
            if row.website
        ]
    finally:
        client.close()