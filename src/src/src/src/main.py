import json
import os
import time
import urllib.parse
import urllib.request

from generator import build_package, load_config
from renderer import render_video
from telegram_bot import DEFAULT_CHAT_ID, DEFAULT_TOKEN, _api_request, send_approval_package
from uploader import upload_video


def wait_and_process(token: str, chat_id: str, package: dict, poll_seconds: int = 3):
    pkg_id = package["id"]
    offset = None
    decisions_path = "decisions.json"

    print(f"Paket {pkg_id} icin Telegram onayi bekleniyor...")
    while True:
        params = {"timeout": 20}
        if offset is not None:
            params["offset"] = offset
        url = f"https://api.telegram.org/bot{token}/getUpdates?{urllib.parse.urlencode(params)}"
        try:
            with urllib.request.urlopen(url, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            print(f"Baglanti hatasi: {e}")
            time.sleep(poll_seconds)
            continue

        for item in data.get("result", []):
            offset = item["update_id"] + 1
            cb = item.get("callback_query")
            if not cb:
                continue

            if str(cb.get("from", {}).get("id", "")) != str(chat_id):
                continue

            raw_data = cb.get("data", "")
            if ":" not in raw_data:
                continue

            action, cb_pkg_id = raw_data.split(":", 1)
            if cb_pkg_id != pkg_id:
                continue

            status = "approved" if action == "approve" else "rejected"
            status_text = "Yayinlama onaylandi!" if status == "approved" else "Reddedildi."

            decisions = {}
            if os.path.exists(decisions_path):
                with open(decisions_path, "r", encoding="utf-8") as f:
                    decisions = json.load(f)
            decisions[pkg_id] = {"status": status, "updated_at": int(time.time())}
            with open(decisions_path, "w", encoding="utf-8") as f:
                json.dump(decisions, f, ensure_ascii=False, indent=2)

            _api_request(token, "answerCallbackQuery", {"callback_query_id": cb["id"], "text": status_text})
            _api_request(
                token,
                "editMessageReplyMarkup",
                {
                    "chat_id": cb["message"]["chat"]["id"],
                    "message_id": cb["message"]["message_id"],
                    "reply_markup": {"inline_keyboard": []},
                },
            )

            if status == "rejected":
                _api_request(token, "sendMessage", {"chat_id": chat_id, "text": f"Paket {pkg_id} reddedildi, islem durduruldu."})
                return

            _api_request(token, "sendMessage", {"chat_id": chat_id, "text": f"Onaylandi! Video uretiliyor: {pkg_id}"})
            video_path = render_video(package)
            upload_info = upload_video(video_path, package)
            _api_request(
                token,
                "sendMessage",
                {
                    "chat_id": chat_id,
                    "text": f"Tamamlandi!\nDosya: {video_path}\nDurum: {upload_info.get('mode')}",
                },
            )
            print("Akis tamamlandi:", json.dumps(upload_info, ensure_ascii=False))
            return


if __name__ == "__main__":
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", DEFAULT_TOKEN).strip() or DEFAULT_TOKEN
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", DEFAULT_CHAT_ID).strip() or DEFAULT_CHAT_ID

    cfg = load_config()
    pkg = build_package("short", "Otomatik Shorts Akis Testi", cfg)
    send_approval_package(bot_token, chat_id, pkg)
    wait_and_process(bot_token, chat_id, pkg)
          
