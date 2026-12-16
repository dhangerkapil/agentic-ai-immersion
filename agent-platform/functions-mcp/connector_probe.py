# Adapted from Azure/connectors-python-sdk (MIT), commit
# 8626100e6fe94c894e412539136fdef7f0b1020f, sample_connector_usage_office365.py.
# Copyright (c) Microsoft Corporation. See THIRD-PARTY-NOTICES.md.
"""Read category count in an explicitly selected test connection; never read/send mail."""
import asyncio
import os
from urllib.parse import urlsplit

from azure.connectors.office365 import Office365Client
from azure.identity.aio import DefaultAzureCredential
from dotenv import find_dotenv, load_dotenv


async def probe():
    load_dotenv(find_dotenv())
    url = os.getenv('X6_OFFICE365_CONNECTION_URL', '')
    if not url:
        return {'status': 'SKIP', 'reason': 'X6_OFFICE365_CONNECTION_URL is not configured.'}
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or not (parsed.hostname or '').endswith('.azure-apihub.net'):
        raise ValueError('Use the HTTPS runtime URL from your approved Connector Namespace.')
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError('Do not embed credentials or query parameters in the connection URL.')
    async with DefaultAzureCredential() as credential:
        async with Office365Client(url, credential) as client:
            count = 0
            async for _ in client.list_outlook_category_names():
                count += 1
                if count >= 100:
                    break
            return {'status': 'PASS', 'category_count_up_to_100': count}


if __name__ == '__main__':
    print(asyncio.run(asyncio.wait_for(probe(), timeout=45)))
