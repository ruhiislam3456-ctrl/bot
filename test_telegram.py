import requests

BOT_TOKEN = "7828978717:AAFYSO2XDDI3aAGW1ly7zdL81H-vaCoPr8g"
CHAT_ID =  "8304166462"

url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
r = requests.post(url, data={
    "chat_id": CHAT_ID,
    "text": "✅ TEST MESSAGE"
})

print(r.text)
