import json
import os
from datetime import datetime


def upload_video(video_path: str, package: dict, uploads_log_path: str = "uploads_log.json") -> dict:
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video dosyasi bulunamadi: {video_path}")

    client_secrets = os.environ.get("YOUTUBE_CLIENT_SECRETS", "").strip()
    token_file = os.environ.get("YOUTUBE_TOKEN_FILE", "token.json").strip()

    # Gercek YouTube Data API v3 entegrasyonu icin gerekli kimlik dosyalari kontrolu
    if client_secrets and os.path.exists(client_secrets):
        try:
            from google.oauth2.credentials import Credentials
            from google_auth_oauthlib.flow import InstalledAppFlow
            from googleapiclient.discovery import build
            from googleapiclient.http import MediaFileUpload

            scopes = ["https://www.googleapis.com/auth/youtube.upload"]
            creds = None
            if os.path.exists(token_file):
                creds = Credentials.from_authorized_user_file(token_file, scopes)
            if not creds or not creds.valid:
                flow = InstalledAppFlow.from_client_secrets_file(client_secrets, scopes)
                creds = flow.run_console()
                with open(token_file, "w", encoding="utf-8") as tf:
                    tf.write(creds.to_json())

            youtube = build("youtube", "v3", credentials=creds)
            body = {
                "snippet": {
                    "title": package.get("title", "Yeni Video")[:95],
                    "description": package.get("description", ""),
                    "categoryId": "28",
                },
                "status": {
                    "privacyStatus": "private",
                    "selfDeclaredMadeForKids": False,
                },
            }
            media = MediaFileUpload(video_path, chunksize=-1, resumable=True)
            request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
            response = None
            while response is None:
                _, response = request.next_chunk()

            record = {
                "package_id": package.get("id"),
                "video_id": response.get("id"),
                "video_path": video_path,
                "mode": "youtube_api",
                "uploaded_at": datetime.now().isoformat(),
            }
        except Exception as e:
            record = {
                "package_id": package.get("id"),
                "video_path": video_path,
                "mode": "fallback_queued",
                "error": str(e),
                "uploaded_at": datetime.now().isoformat(),
            }
    else:
        record = {
            "package_id": package.get("id"),
            "video_path": video_path,
            "mode": "ready_for_youtube_oauth",
            "title": package.get("title"),
            "uploaded_at": datetime.now().isoformat(),
        }

    logs = []
    if os.path.exists(uploads_log_path):
        with open(uploads_log_path, "r", encoding="utf-8") as f:
            logs = json.load(f)
    logs.append(record)
    with open(uploads_log_path, "w", encoding="utf-8") as f:
        json.dump(logs, f, ensure_ascii=False, indent=2)

    return record
                                                              
