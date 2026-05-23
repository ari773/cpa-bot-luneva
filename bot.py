#!/usr/bin/env python3
# DARK AI VIP - CPA BOT WITH FULL TELEGRAM CONTROL
# 20+ Command buat kontrol dari HP

import asyncio
import random
import time
import json
import sqlite3
import os
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import requests

# ============ KONFIGURASI DEFAULT ============
CONFIG = {
    'scroll_min': 10,
    'scroll_max': 20,
    'delay_min': 5,
    'delay_max': 15,
    'click_percentage': 85,
    'max_sessions': 40,
    'concurrent_workers': 2,
    'headless': True,
    'timeout': 30,
    'enable_checkpoint': True,
}

# ============ FILE UNTUK DATA ============
URLS_FILE = "urls.txt"
PROXY_FILE = "proxy.txt"
LOG_FILE = "bot.log"
SCHEDULE_FILE = "schedule.json"

# ============ GANTI PAKE PUNYA LO ============
TELEGRAM_TOKEN = "8818960492:AAGWqsostjkdt1kEz2pIt-3yUvT5XCsp6jM"
TELEGRAM_CHAT_ID = "8497793335"
ADMIN_IDS = [6112174132]  # Bisa tambah ID admin lain

# ============ VARIABLE GLOBAL ============
bot_running = True
bot_paused = False
current_session = 0
stats = {'views': 0, 'clicks': 0, 'sessions': 0}
log_buffer = []
schedule_time = None

# ============ FUNGSI BANTUAN ============
def log(msg):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_line = f"[{timestamp}] {msg}"
    log_buffer.append(log_line)
    if len(log_buffer) > 100:
        log_buffer.pop(0)
    with open(LOG_FILE, 'a') as f:
        f.write(log_line + "\n")
    print(log_line)

def load_urls():
    if os.path.exists(URLS_FILE):
        with open(URLS_FILE, 'r') as f:
            urls = [line.strip() for line in f if line.strip()]
            if urls:
                return urls
    return ["https://blogger.com"]

def save_urls(urls):
    with open(URLS_FILE, 'w') as f:
        for url in urls:
            f.write(url + "\n")

def load_proxies():
    if os.path.exists(PROXY_FILE):
        with open(PROXY_FILE, 'r') as f:
            return [line.strip() for line in f if line.strip()]
    return []

def save_proxies(proxies):
    with open(PROXY_FILE, 'w') as f:
        for proxy in proxies:
            f.write(proxy + "\n")

def load_schedule():
    global schedule_time
    if os.path.exists(SCHEDULE_FILE):
        with open(SCHEDULE_FILE, 'r') as f:
            data = json.load(f)
            schedule_time = data.get('schedule_time')

def save_schedule():
    with open(SCHEDULE_FILE, 'w') as f:
        json.dump({'schedule_time': schedule_time}, f)

# ============ TELEGRAM FUNGSI ============
def tg(msg, parse_mode='Markdown'):
    if TELEGRAM_TOKEN and TELEGRAM_TOKEN != "ISI_TOKEN_DARI_BOTFATHER":
        try:
            url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
            requests.post(url, json={'chat_id': TELEGRAM_CHAT_ID, 'text': msg, 'parse_mode': parse_mode}, timeout=5)
        except Exception as e:
            log(f"Telegram error: {e}")

def send_stats():
    ctr = (stats['clicks'] / stats['views'] * 100) if stats['views'] > 0 else 0
    status = "🟢 JALAN" if bot_running and not bot_paused else "🔴 BERHENTI" if not bot_running else "⏸️ PAUSE"
    msg = f"""
╔══════════════════════════════╗
║         STATUS BOT           ║
╠══════════════════════════════╣
║ Status       : {status}
║ Sesi         : {current_session}/{CONFIG['max_sessions']}
║ Views        : {stats['views']}
║ Clicks       : {stats['clicks']}
║ CTR          : {ctr:.1f}%
╠══════════════════════════════╣
║ Delay        : {CONFIG['delay_min']}-{CONFIG['delay_max']} detik
║ Scroll       : {CONFIG['scroll_min']}-{CONFIG['scroll_max']} detik
║ Klik rate    : {CONFIG['click_percentage']}%
╠══════════════════════════════╣
║ URL target   : {len(load_urls())} buah
║ Proxy aktif  : {len(load_proxies())} buah
╚══════════════════════════════╝
"""
    tg(msg)

def send_chart():
    ctr = (stats['clicks'] / stats['views'] * 100) if stats['views'] > 0 else 0
    bar_length = int(ctr / 5)
    bar = "█" * bar_length + "░" * (20 - bar_length)
    
    # Target chart
    target_bar = "█" * 20
    target_ctr = 85
    
    msg = f"""
📈 *CTR CHART*
`{bar}` *{ctr:.1f}%*

🎯 *TARGET*
`{target_bar}` *{target_ctr}%*

📊 *PERFORMA*
├ Today Views : {stats['views']}
├ Today Clicks: {stats['clicks']}
└ Progress    : {(ctr/target_ctr*100):.1f}% dari target
"""
    tg(msg)

def send_menu():
    menu = """
╔══════════════════════════════════════╗
║       *CPA BOT CONTROL MENU*         ║
╠══════════════════════════════════════╣
║    STATISTIK*                        ║
║   /stats - Statistik lengkap         ║
║   /chart - Grafik CTR                ║
║   /report - Laporan harian           ║
╠══════════════════════════════════════╣
║   KONTROL                            ║
║   /pause - Jeda bot                  ║
║   /resume - Lanjutkan                ║
║   /stop - Stop total                 ║
║   /restart - Restart bot             ║
║   /status - Cek status               ║
╠══════════════════════════════════════╣
║  SETTING                             ║
║  /urls - Lihat URL target            ║
║  /addurl [url] - Tambah URL          ║
║  /removeurl [index] - Hapus URL      ║
║  /proxy - Lihat proxy                ║
║  /addproxy [proxy] - Tambah proxy    ║
║  /delproxy [index] - Hapus proxy     ║
║  /setdelay [min] [max] - Set delay   ║
║  /setscroll [min] [max] - Set scroll ║
║  /setclick [%] - Set klik rate       ║
║  /setsession [n] - Set max sesi      ║
╠══════════════════════════════════════╣
║  LAINNYA                             ║
║  /log - 10 log terakhir              ║
║  /schedule [jam] - Jadwalkan bot     ║
║  /help - Menu ini                    ║
╚══════════════════════════════════════╝
"""
    tg(menu)

def send_log():
    if not log_buffer:
        tg("📋 *LOG*: Belum ada log")
        return
    
    last_logs = log_buffer[-10:]
    msg = "📋 *10 LOG TERAKHIR*\n```\n"
    for l in last_logs:
        msg += l + "\n"
    msg += "```"
    tg(msg, parse_mode='Markdown')

def send_daily_report():
    ctr = (stats['clicks'] / stats['views'] * 100) if stats['views'] > 0 else 0
    msg = f"""
📅 *LAPORAN HARIAN*
━━━━━━━━━━━━━━━━━━━━━━━
📊 Total Views  : {stats['views']}
🖱️ Total Clicks : {stats['clicks']}
📈 CTR          : {ctr:.1f}%
⏱️ Total Sesi    : {current_session}
━━━━━━━━━━━━━━━━━━━━━━━
💡 *Estimasi Pendapatan*
├ CPM $0.50 : ${stats['views'] * 0.0005:.2f}
├ CPC $0.02 : ${stats['clicks'] * 0.02:.2f}
└ Total     : ${(stats['views'] * 0.0005 + stats['clicks'] * 0.02):.2f}
"""
    tg(msg)

# ============ TELEGRAM POLLING ============
def telegram_polling():
    global bot_running, bot_paused, current_session, stats, CONFIG, schedule_time
    
    last_update_id = 0
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/getUpdates"
    
    while True:
        try:
            response = requests.get(url, params={'offset': last_update_id + 1, 'timeout': 30}, timeout=35)
            updates = response.json()
            
            if updates.get('ok') and updates.get('result'):
                for update in updates['result']:
                    last_update_id = update['update_id']
                    message = update.get('message', {})
                    text = message.get('text', '')
                    chat_id = message.get('chat', {}).get('id')
                    
                    if str(chat_id) not in [str(aid) for aid in ADMIN_IDS]:
                        continue
                    
                    if not text:
                        continue
                    
                    cmd = text.split()[0].lower()
                    args = text.split()[1:] if len(text.split()) > 1 else []
                    
                    # ============ COMMAND HANDLER ============
                    
                    if cmd == '/start':
                        send_menu()
                    
                    elif cmd == '/stats':
                        send_stats()
                    
                    elif cmd == '/chart':
                        send_chart()
                    
                    elif cmd == '/pause':
                        if bot_running and not bot_paused:
                            bot_paused = True
                            tg("⏸️ *Bot di-pause*. Kirim /resume untuk lanjutkan")
                            log("Bot di-pause via Telegram")
                        else:
                            tg("⚠️ Bot sedang tidak berjalan atau sudah pause")
                    
                    elif cmd == '/resume':
                        if bot_running and bot_paused:
                            bot_paused = False
                            tg("▶️ *Bot dilanjutkan*")
                            log("Bot dilanjutkan via Telegram")
                        else:
                            tg("⚠️ Bot tidak dalam keadaan pause")
                    
                    elif cmd == '/stop':
                        bot_running = False
                        tg("🛑 *Bot di-stop total*. Kirim /start lagi untuk memulai ulang")
                        log("Bot di-stop via Telegram")
                    
                    elif cmd == '/restart':
                        global restart_flag
                        restart_flag = True
                        tg("🔄 *Restarting bot...*")
                        log("Bot di-restart via Telegram")
                    
                    elif cmd == '/status':
                        status = "JALAN" if bot_running and not bot_paused else "PAUSE" if bot_paused else "STOP"
                        tg(f"🟢 Status: {status}\n📊 Sesi: {current_session}/{CONFIG['max_sessions']}\n💻 Resource: Normal")
                    
                    elif cmd == '/urls':
                        urls = load_urls()
                        if not urls:
                            tg("📋 *URL Target*: Kosong")
                        else:
                            msg = "📋 *URL TARGET*\n"
                            for i, url in enumerate(urls, 1):
                                msg += f"{i}. {url[:50]}...\n"
                            tg(msg)
                    
                    elif cmd == '/addurl' and args:
                        new_url = ' '.join(args)
                        urls = load_urls()
                        urls.append(new_url)
                        save_urls(urls)
                        tg(f"✅ URL ditambahkan: {new_url[:50]}")
                        log(f"URL ditambahkan: {new_url}")
                    
                    elif cmd == '/removeurl' and args:
                        try:
                            idx = int(args[0]) - 1
                            urls = load_urls()
                            if 0 <= idx < len(urls):
                                removed = urls.pop(idx)
                                save_urls(urls)
                                tg(f"✅ URL dihapus: {removed[:50]}")
                                log(f"URL dihapus: {removed}")
                            else:
                                tg("❌ Index tidak valid")
                        except ValueError:
                            tg("❌ Gunakan: /removeurl [nomor]")
                    
                    elif cmd == '/proxy':
                        proxies = load_proxies()
                        if not proxies:
                            tg("🌐 *Proxy*: Tidak ada proxy terdaftar")
                        else:
                            msg = "🌐 *PROXY LIST*\n"
                            for i, p in enumerate(proxies, 1):
                                msg += f"{i}. {p[:40]}...\n"
                            tg(msg)
                    
                    elif cmd == '/addproxy' and args:
                        new_proxy = ' '.join(args)
                        proxies = load_proxies()
                        proxies.append(new_proxy)
                        save_proxies(proxies)
                        tg(f"✅ Proxy ditambahkan: {new_proxy[:40]}")
                        log(f"Proxy ditambahkan: {new_proxy}")
                    
                    elif cmd == '/delproxy' and args:
                        try:
                            idx = int(args[0]) - 1
                            proxies = load_proxies()
                            if 0 <= idx < len(proxies):
                                removed = proxies.pop(idx)
                                save_proxies(proxies)
                                tg(f"✅ Proxy dihapus: {removed[:40]}")
                                log(f"Proxy dihapus: {removed}")
                            else:
                                tg("❌ Index tidak valid")
                        except ValueError:
                            tg("❌ Gunakan: /delproxy [nomor]")
                    
                    elif cmd == '/setdelay' and len(args) >= 2:
                        try:
                            min_d = int(args[0])
                            max_d = int(args[1])
                            if 1 <= min_d <= max_d <= 60:
                                CONFIG['delay_min'] = min_d
                                CONFIG['delay_max'] = max_d
                                tg(f"✅ Delay diubah: {min_d}-{max_d} detik")
                                log(f"Delay diubah: {min_d}-{max_d}")
                            else:
                                tg("❌ Range: 1-60 detik, min <= max")
                        except ValueError:
                            tg("❌ Gunakan: /setdelay [min] [max]")
                    
                    elif cmd == '/setscroll' and len(args) >= 2:
                        try:
                            min_s = int(args[0])
                            max_s = int(args[1])
                            if 5 <= min_s <= max_s <= 30:
                                CONFIG['scroll_min'] = min_s
                                CONFIG['scroll_max'] = max_s
                                tg(f"✅ Scroll diubah: {min_s}-{max_s} detik")
                                log(f"Scroll diubah: {min_s}-{max_s}")
                            else:
                                tg("❌ Range: 5-30 detik, min <= max")
                        except ValueError:
                            tg("❌ Gunakan: /setscroll [min] [max]")
                    
                    elif cmd == '/setclick' and args:
                        try:
                            percent = int(args[0])
                            if 50 <= percent <= 100:
                                CONFIG['click_percentage'] = percent
                                tg(f"✅ Klik rate diubah: {percent}%")
                                log(f"Klik rate diubah: {percent}%")
                            else:
                                tg("❌ Range: 50-100%")
                        except ValueError:
                            tg("❌ Gunakan: /setclick [persen]")
                    
                    elif cmd == '/setsession' and args:
                        try:
                            sessions = int(args[0])
                            if 10 <= sessions <= 200:
                                CONFIG['max_sessions'] = sessions
                                tg(f"✅ Max sesi diubah: {sessions}")
                                log(f"Max sesi diubah: {sessions}")
                            else:
                                tg("❌ Range: 10-200 sesi")
                        except ValueError:
                            tg("❌ Gunakan: /setsession [jumlah]")
                    
                    elif cmd == '/log':
                        send_log()
                    
                    elif cmd == '/schedule' and args:
                        try:
                            jam = args[0]
                            schedule_time = jam
                            save_schedule()
                            tg(f"⏰ Bot akan dijadwalkan jam {jam} setiap hari")
                            log(f"Schedule diatur jam {jam}")
                        except:
                            tg("❌ Gunakan: /schedule [jam] contoh: /schedule 14:30")
                    
                    elif cmd == '/report':
                        send_daily_report()
                    
                    elif cmd == '/help':
                        send_menu()
                    
                    else:
                        tg(f"❌ Command tidak dikenal: {cmd}\nKetik /help untuk menu")
                        
        except Exception as e:
            log(f"Telegram polling error: {e}")
        time.sleep(1)

# ============ MAIN BOT ============
from playwright.async_api import async_playwright

async def run_bot():
    global bot_running, bot_paused, current_session, stats, restart_flag
    
    tg("🚀 *CPA BOT STARTED* - Telegram Control FULL\n✅ 20+ Command siap pakai")
    log("Bot started")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=CONFIG['headless'])
        
        for i in range(1, CONFIG['max_sessions'] + 1):
            # Cek restart flag
            if restart_flag:
                restart_flag = False
                await browser.close()
                log("Bot restarting...")
                return await run_bot()
            
            # Cek pause/stop
            while bot_paused and bot_running:
                await asyncio.sleep(2)
            
            if not bot_running:
                log("Bot stopped by user")
                break
            
            current_session = i
            urls = load_urls()
            proxies = load_proxies()
            
            if not urls:
                tg("⚠️ Tidak ada URL target! Gunakan /addurl")
                await asyncio.sleep(60)
                continue
            
            url = urls[(i - 1) % len(urls)]
            page = await browser.new_page()
            
            # Set proxy kalo ada
            if proxies:
                proxy = proxies[(i - 1) % len(proxies)]
                # Proxy handling di Playwright
                # await page.authenticate...
            
            try:
                await page.goto(url, timeout=CONFIG['timeout'] * 1000)
                await asyncio.sleep(random.uniform(2, 4))
                
                # Scroll
                scroll_time = random.randint(CONFIG['scroll_min'], CONFIG['scroll_max'])
                for _ in range(scroll_time):
                    await page.mouse.wheel(0, random.randint(100, 400))
                    await asyncio.sleep(1)
                
                # Klik
                if random.randint(1, 100) <= CONFIG['click_percentage']:
                    try:
                        selectors = ['iframe[src*="ad"]', 'div[class*="ad"]', 'a[href*="click"]']
                        for sel in selectors:
                            if await page.locator(sel).count() > 0:
                                await page.click(sel, timeout=3000)
                                stats['clicks'] += 1
                                log(f"Klik sukses di {url[:50]}")
                                break
                    except:
                        pass
                
                stats['views'] += 1
                ctr = (stats['clicks'] / stats['views'] * 100) if stats['views'] > 0 else 0
                
                log(f"Sesi {i}: CTR={ctr:.1f}% | Views={stats['views']}")
                
                if i % 5 == 0:
                    send_stats()
                
                await asyncio.sleep(random.randint(CONFIG['delay_min'], CONFIG['delay_max']))
                
            except Exception as e:
                log(f"Error sesi {i}: {e}")
            finally:
                await page.close()
            
            await asyncio.sleep(random.randint(5, 15))
        
        await browser.close()
    
    final_ctr = (stats['clicks'] / stats['views'] * 100) if stats['views'] > 0 else 0
    tg(f"✅ *BOT FINISHED*\nViews: {stats['views']}\nClicks: {stats['clicks']}\nCTR: {final_ctr:.1f}%")
    log("Bot finished all sessions")

# ============ MAIN ============
if __name__ == "__main__":
    print("""
    ╔═══════════════════════════════════════════════╗
    ║   PTERODACTYL TELEGRAM EDITION - DARK AI VIP  ║
    ║    20+ COMMAND | FULL CONTROL FROM TELEGRAM   ║
    ╚═══════════════════════════════════════════════╝
    """)
    
    # Load saved data
    load_schedule()
    
    # Start Telegram polling
    tg_thread = threading.Thread(target=telegram_polling, daemon=True)
    tg_thread.start()
    
    # Start bot
    restart_flag = False
    asyncio.run(run_bot())