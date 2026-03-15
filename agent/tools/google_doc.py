"""
Google Docs tool — creates a formatted recipe document via the Google Docs API.

Setup (one-time):
1. Go to https://console.cloud.google.com/ and create a project.
2. Enable the "Google Docs API" and "Google Drive API".
3. Create a Service Account under IAM & Admin → Service Accounts.
4. Download the JSON credentials and save as `credentials.json` in the project root.
5. Set GOOGLE_CREDENTIALS_PATH in your .env (default: credentials.json).
6. Optionally set SHARE_WITH_EMAIL to auto-share created docs with your account.
"""

import os
from datetime import datetime

from google.oauth2 import service_account
from googleapiclient.discovery import build


_SCOPES = [
    "https://www.googleapis.com/auth/documents",
    "https://www.googleapis.com/auth/drive",
]


def _get_services():
    credentials_path = os.getenv("GOOGLE_CREDENTIALS_PATH", "credentials.json")
    if not os.path.exists(credentials_path):
        raise FileNotFoundError(
            f"Google credentials file not found at '{credentials_path}'. "
            "See the setup instructions at the top of google_doc.py."
        )
    creds = service_account.Credentials.from_service_account_file(
        credentials_path, scopes=_SCOPES
    )
    docs = build("docs", "v1", credentials=creds)
    drive = build("drive", "v3", credentials=creds)
    return docs, drive


def create_recipe_google_doc(title: str, content: str) -> str:
    """
    Create a Google Doc with the given title and content.

    Applies basic formatting:
    - The document title is set on the Doc itself.
    - The first line of content is styled as HEADING_1.
    - Lines starting with a recipe number (e.g. "1. ") are styled as HEADING_2.

    Args:
        title:   Title for the Google Doc (shown in Drive).
        content: Plain-text content to insert. Claude formats this before calling.

    Returns:
        The URL of the created Google Doc.
    """
    docs_service, drive_service = _get_services()

    # 1. Create an empty document
    doc = docs_service.documents().create(body={"title": title}).execute()
    doc_id = doc["documentId"]

    # 2. Insert the content text
    docs_service.documents().batchUpdate(
        documentId=doc_id,
        body={
            "requests": [
                {
                    "insertText": {
                        "location": {"index": 1},
                        "text": content,
                    }
                }
            ]
        },
    ).execute()

    # 3. Apply heading styles based on line structure
    _apply_heading_styles(docs_service, doc_id, content)

    # 4. Optionally share the document
    share_email = os.getenv("SHARE_WITH_EMAIL", "").strip()
    if share_email:
        drive_service.permissions().create(
            fileId=doc_id,
            body={
                "type": "user",
                "role": "writer",
                "emailAddress": share_email,
            },
            fields="id",
        ).execute()

    return f"https://docs.google.com/document/d/{doc_id}/edit"


def _apply_heading_styles(docs_service, doc_id: str, content: str) -> None:
    """
    Walk through lines and apply HEADING_1 / HEADING_2 paragraph styles.

    Conventions used by the agent prompt:
    - Line 1 is the main title  → HEADING_1
    - Lines starting with a digit followed by ". " → HEADING_2 (recipe titles)
    """
    requests = []
    index = 1  # Google Docs text starts at index 1

    for line in content.split("\n"):
        line_length = len(line) + 1  # +1 for the newline character

        if line.strip():
            style = None
            # First non-empty heading line
            if index == 1:
                style = "HEADING_1"
            # Recipe title lines like "1. Chicken Tikka Masala"
            elif len(line) > 2 and line[0].isdigit() and line[1:3] in (". ", ") "):
                style = "HEADING_2"

            if style:
                requests.append(
                    {
                        "updateParagraphStyle": {
                            "range": {
                                "startIndex": index,
                                "endIndex": index + line_length - 1,
                            },
                            "paragraphStyle": {"namedStyleType": style},
                            "fields": "namedStyleType",
                        }
                    }
                )

        index += line_length

    if requests:
        docs_service.documents().batchUpdate(
            documentId=doc_id, body={"requests": requests}
        ).execute()
