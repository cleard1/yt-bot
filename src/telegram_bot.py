import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_TOKEN = "8620671948:AAGNbPzoq5Qps7H-QZ5mbOT8Xa3s-7qsIDg"
DEFAULT_CHAT_ID = "5909306866"


def _api_request(token: str, method: str, payload: dict) -> dict:
    url = f"https://api.telegram.org/bot{token}/{method}"
    data = urllib.parse.urlencode(
        {k: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else str(v) for k, v in payload.items()}
    ).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        print(f"Telegram API hatasi ({method}): {e.code} -> {body}")
        return {"ok": False, "error": body}


def send_approval_package(token: str, chat_id: str, package: dict) -> dict:
    video_type_label = "Shorts" if package.get("type") == "short" else "Uzun Video"
    text = (
        f"{video_type_label} Onay Bekliyor\n\n"
        f"Baslik:\n{package.get('title', '')}\n\n"
        f"Aciklama:\n{package.get('description', '')}"
    )
    keyboard = {
        "inline_keyboard": [
            [
                {"text": "Yayinla", "callback_data": f"approve:{package['id']}"},
                {"text": "Reddet", "callback_data": f"reject:{package['id']}"},
            ]
        ]
    }
    return _api_request(
        token,
        "sendMessage",
        {
            "chat_id": chat_id,
            "text": text,
            "reply_markup": keyboard,
        },
    )


def listen_for_decisions(token: str, allowed_chat_id: str, poll_seconds: int = 3):
    offset = None
    decisions_path = "decisions.json"
    print("Telegram onay dinleyicisi basladi. Butonlara basabilirsin...")
    while True:
        params = {"timeout": 20}
        if offset is not None:
            params["offset"] = offset
        url = f"https://api.telegram.org/bot{token}/getUpdates?{urllib.parse.urlencode(params)}"
        try:
            with urllib.request.urlopen(url, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            print(f"Baglanti hatasi, tekrar deneniyor: {e}")
            time.sleep(poll_seconds)
            continue

        for item in data.get("result", []):
            offset = item["update_id"] + 1
            cb = item.get("callback_query")
            if not cb:
                continue

            sender_id = str(cb.get("from", {}).get("id", ""))
            if sender_id != str(allowed_chat_id):
                continue

            cb_id = cb["id"]
            raw_data = cb.get("data", "")
            if ":" not in raw_data:
                continue

            action, pkg_id = raw_data.split(":", 1)
            status = "approved" if action == "approve" else "rejected"
            status_text = "Yayinlama onaylandi!" if status == "approved" else "Reddedildi."

            decisions = {}
            if os.path.exists(decisions_path):
                with open(decisions_path, "r", encoding="utf-8") as f:
                    decisions = json.load(f)
            decisions[pkg_id] = {"status": status, "updated_at": int(time.time())}
            with open(decisions_path, "w", encoding="utf-8") as f:
                json.dump(decisions, f, ensure_ascii=False, indent=2)

            _api_request(token, "answerCallbackQuery", {"callback_query_id": cb_id, "text": status_text})
            _api_request(
                token,
                "editMessageReplyMarkup",
                {
                    "chat_id": cb["message"]["chat"]["id"],
                    "message_id": cb["message"]["message_id"],
                    "reply_markup": {"inline_keyboard": []},
                },
            )
            _api_request(
                token,
                "sendMessage",
                {
                    "chat_id": allowed_chat_id,
                    "text": f"Paket {pkg_id} -> {status_text}",
                },
            )
            print(f"Karar alindi: {pkg_id} -> {status}")


if __name__ == "__main__":
    from generator import build_package, load_config

    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", DEFAULT_TOKEN).strip() or DEFAULT_TOKEN
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", DEFAULT_CHAT_ID).strip() or DEFAULT_CHAT_ID

    cfg = load_config()
    pkg = build_package("short", "Test Video Basligi", cfg)
    send_approval_package(bot_token, chat_id, pkg)
    listen_for_decisions(bot_token, chat_id)
    
