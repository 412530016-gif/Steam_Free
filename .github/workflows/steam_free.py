import json
import os
import requests

WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL", "").strip()
SENT_FILE = "sent_games.json"

def load_sent_games():
    if os.path.exists(SENT_FILE):
        with open(SENT_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return set()

def save_sent_games(sent_ids):
    with open(SENT_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(list(sent_ids)), f, indent=2)

def fetch_free_steam_games():
    """從 Steam 商店搜尋目前 100% 折扣（限時免費）的遊戲"""
    # 使用 Steam 公開商店搜尋 API（繁體中文、台灣區、特價中且免費）
    url = "https://store.steampowered.com/api/featuredcategories/?l=tchinese&cc=tw"
    resp = requests.get(url, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    specials = data.get("specials", {}).get("items", [])
    free_games = []

    for item in specials:
        # discount_percent == 100 代表限時免費（100% off）
        if item.get("discount_percent") >= 50 and item.get("final_price") == 0:
            game_id = str(item["id"])
            original_price = item.get("original_price", 0) / 100  # Steam 價格單位為分
            free_games.append({
                "id": game_id,
                "name": item.get("name", "未知遊戲"),
                "original_price": f"NT$ {int(original_price)}" if original_price else "未知",
                "image": item.get("header_image", ""),
                "url": f"https://store.steampowered.com/app/{game_id}/",
            })

    return free_games[:2]

def send_discord_webhook(game):
    embed = {
        "title": f"🎁 Steam 限時免費：{game['name']}",
        "url": game["url"],
        "description": f"原價：~~{game['original_price']}~~ → **免費領取！**\n快點擊標題前往商店頁領取，領完永久保留！",
        "color": 0x1B2838,  # Steam 深藍色
        "image": {"url": game["image"]} if game["image"] else {},
    }
    payload = {
        "content": "🚨 **發現新的 Steam 限時免費遊戲！**",
        "embeds": [embed],
    }
    r = requests.post(WEBHOOK_URL, json=payload, timeout=15)
    r.raise_for_status()

def main():
    if not WEBHOOK_URL:
        raise ValueError("缺少環境變數 DISCORD_WEBHOOK_URL")

    sent_ids = load_sent_games()
    free_games = fetch_free_steam_games()

    new_count = 0
    for game in free_games:
        if game["id"] not in sent_ids:
            send_discord_webhook(game)
            sent_ids.add(game["id"])
            new_count += 1
            print(f"[SENT] {game['name']} ({game['id']})")

    if new_count > 0:
        save_sent_games(sent_ids)
        print(f"共發送 {new_count} 款新的限時免費遊戲通知。")
    else:
        print("目前沒有新的限時免費遊戲。")

if __name__ == "__main__":
    main()
